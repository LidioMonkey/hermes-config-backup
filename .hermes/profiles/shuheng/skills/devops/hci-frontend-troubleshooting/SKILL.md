---
name: "hci-frontend-troubleshooting"
title: "HCI Frontend Troubleshooting"
description: "Systematic approach to diagnosing and fixing HCI web interface issues — login failures, white screens, network errors, Service Worker cache, nginx path rewrites, and data not loading."
category: "devops"
---

# HCI Frontend Troubleshooting

Use this skill when the user reports HCI web interface (hyh36.xyz/centre/) issues like:
- "Session expired — please log in again"
- "Network error — check connection"
- White screen / blank page
- i18n not loading (Chinese text missing)
- Usage page shows no data
- Login succeeds but pages don't load properly

## Step 1: Check Backend Health

First confirm the backend service is actually running:

- Check `systemctl status hci@prod`
- Curl the backend directly on port 10272 — should return 200

## Step 2: Check nginx Configuration

The nginx config at `/etc/nginx/sites-enabled/hyh36.xyz` handles the `/centre/` prefix.

### KEY RULE — Unified Rewrite at Server Level

Use a **single rewrite rule** at the `server` block level, NOT in nested locations:

```nginx
rewrite ^/centre(/.*)$ $1 break;
```

Then a single `location /` with `proxy_pass http://127.0.0.1:10272$uri$is_args$args;`

### CRITICAL PITFALLS

⚠️ **DO NOT use nested locations for file types.** Nested locations (e.g., `location ~* \.(js|css|png)$` inside `location /centre/`) do NOT inherit the parent's `rewrite` directive. This causes 404s for static assets.

⚠️ **DO NOT add per-location rewrite rules.** A single rewrite at server level is sufficient. Adding rules inside nested locations won't work when those locations don't match.

⚠️ **The rewrite must apply to ALL paths under /centre/** — API (`/centre/api/*`), static assets (`/centre/assets/*`), i18n (`/centre/i18n/*`), and root (`/centre/` → `/`).

## Step 3: Diagnose Login Failures

### 3A. Session Persistence (Login → Back to Login Page After Service Restart)

**Symptom**: User logs in, everything works, but after `systemctl restart hci@prod` they're bounced back to the login page. The browser still has the auth cookie, but the server doesn't recognize it.

**Root cause**: HCI stores auth tokens in an in-memory `tokenToUser` Map (~line 1858 of `server.js`). When the Node.js process restarts, this Map is wiped. The browser cookie still exists, but the server has no record of the token.

**Fix**: Add SQLite-backed persistent session storage under `~/.hermes/control-interface/sessions.db`. Server.js already has `better-sqlite3` as a dependency. Implementation:

1. **Add session DB initialization** after the auth imports (~line 1845):
```javascript
const SESSION_DB_PATH = path.join(CONTROL_STATE_DIR, 'sessions.db');
let sessionDb;

function initSessionDb() {
  try {
    if (!fs.existsSync(CONTROL_STATE_DIR)) {
      fs.mkdirSync(CONTROL_STATE_DIR, { recursive: true });
    }
    sessionDb = new Database(SESSION_DB_PATH, { readonly: false });
    sessionDb.pragma('journal_mode = WAL');
    sessionDb.exec(`CREATE TABLE IF NOT EXISTS auth_sessions (
      token TEXT PRIMARY KEY,
      username TEXT NOT NULL,
      role TEXT NOT NULL DEFAULT 'viewer',
      permissions TEXT,
      created_at INTEGER NOT NULL,
      expires_at INTEGER NOT NULL
    )`);
    sessionDb.prepare('DELETE FROM auth_sessions WHERE expires_at < ?').run(Date.now());
    console.log('[Auth] Session DB ready', sessionDb.prepare('SELECT COUNT(*) as cnt FROM auth_sessions').get().cnt, 'active sessions');
  } catch (e) {
    console.error('[Auth] Failed to init session DB, falling back to memory-only:', e.message);
    sessionDb = null;
  }
}
initSessionDb();
```

2. **Persist on login** — in `createAuthToken()`, add `persistToken(token, username, role, permissions);`

3. **Restore on restart** — in `getCurrentUser()`, if `tokenToUser.get(token)` returns null, query SQLite as fallback:
```javascript
if (!user && sessionDb) {
  const row = sessionDb.prepare('SELECT * FROM auth_sessions WHERE token = ? AND expires_at > ?').get(token, Date.now());
  if (row) {
    user = { username: row.username, role: row.role };
    tokenToUser.set(token, user); // re-populate memory cache
  }
}
```

4. **Delete on logout** — in the logout endpoint, call `deletePersistedToken(token)` alongside `tokenToUser.delete(token)`

5. **Load on startup** — call `loadPersistedSessions()` after `initSessionDb()` to restore all valid sessions from disk into memory

**Verify** — After restart, check journalctl for:
```
[Auth] Session DB ready at /root/.hermes/control-interface/sessions.db — 1 active sessions
[Auth] Loaded 1 persistent sessions from disk
```

### 3B. Cookie / Session Check
   ```javascript
   fetch('/centre/api/auth/check', {credentials: 'include'}).then(r => r.text()).then(console.log)
   ```

2. **Reset password** with `hermes passwd star` → enter `20050426.hyh`

3. **Check rate limiting** — 5 failed attempts = 15-min lockout (in-memory). Restart service to reset: `systemctl restart hci@prod`

4. **Test rewrite paths** with curl to confirm 200 status on:
   - `/centre/api/auth/check`
   - `/centre/i18n/zh.json`
   - `/centre/assets/index-*.js`

## Step 4: Service Worker Cache Cleansing

This is the #1 cause of persistent "Session expired" / "Network error" AFTER fixing the backend.

### On Server Side
The SW at `/root/.hermes/profiles/shuheng/hci/dist/sw.js` caches old responses.

**Option A: Bump SW version** in sw.js (`CACHE_VERSION`)
**Option B: Block SW registration** — serve minimal sw.js that unregisters itself

**CRITICAL: SW persists across rebuilds.** If you rebuild the frontend with `npm run build`, the build process overwrites `dist/sw.js` with the original (non-destructive) version. After rebuilding, you MUST re-apply the self-destruct sw.js:
1. Replace `dist/sw.js` with the self-destruct version
2. Restart hci@prod service

### On Client Side
Tell the user to:
- **Chrome Desktop:** F12 → Application → Service Workers → Unregister → Empty Cache & Hard Reload
- **Chrome Mobile:** Settings → Site settings → Storage → Clear website data for hyh36.xyz
- **Safari iPhone:** Settings → Safari → Advanced → Website Data → delete hyh36 records
- **WeChat:** Long press refresh → refresh without cache; or open in Safari/Chrome instead

## Step 5: White Screen / i18n Not Loading

The HCI frontend constructs i18n URLs as `/centre/i18n/zh.json` (using `base path + '/i18n/...'`). The backend serves static files from `/`, so `/centre/i18n/zh.json` 404s without nginx rewrite. Fix: ensure the server-level rewrite rule is in place.

## Step 6: Usage Page Shows No Data

1. Check data exists: query state.db or curl the stats API directly
2. **Frontend requires clicking APPLY** — auto-load doesn't happen on page entry
3. Per-agent breakdown needs gateways; top-level stats work without them

## Common Error Patterns

| Error | Likely Cause | Fix |
|-------|-------------|-----|
| "Session expired" | SW caching old auth | Unregister SW + clear cache |
| "Network error" | SW serving cached errors | Same as above |
| White screen | i18n 404 | Fix nginx rewrite |
| Login ok, pages blank | Rewrite not covering all paths | Use unified server-level rewrite |
| **Login → back to login after restart** | In-memory session lost | Add SQLite persistent session storage |
| **Login form loads but submit has no effect** | Wrong Vite base path — JS never executes | Rebuild with `HCI_BASE_PATH=/centre/` |
| **"Unexpected token '<'" JSON error** | nginx serving HTML instead of JS | Check asset paths have `/centre/` prefix |
| WS errors (persistent reconnection) | nginx missing /ws location with upgrade headers | Add `location /ws { proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; }` |
| **Chat sidebar stuck on \"Loading...\"** | Frontend has **hardcoded** `fetch(\"/api/...\")` calls (13+ across chat/core.js, agents.js, office-kanban.js). When nginx doesn't have a matching `location /api/`, the request falls through to `location /` (root landing) which returns HTML. `res.json()` fails silently in `catch {}` | **Two options**: (A) Fix nginx — add `location /api/ { proxy_pass http://127.0.0.1:10272; }` with **NO rewrite** (rewrite strips `/api/` prefix, Express needs it). (B) Refactor frontend to use the `api()` helper which auto-prepends base path |
| "Loading..." on chat but WS connected fine | `fetch("/api/all-sessions")` returns HTML (root landing page), `res.json()` fails silently in `catch {}` | Check what the API URL actually resolves to via browser console |
| WS errors | No WS backend | Harmless — ignore |
| Usage empty | Need to click APPLY | User clicks APPLY button |

## Step 7: HCI Build Path Configuration (CRITICAL)

The HCI frontend uses Vite with `base: process.env.HCI_BASE_PATH || '/'` in `vite.config.js`.

### The Problem
When you run `npm run build` from a **terminal shell**, the `HCI_BASE_PATH` environment variable is NOT inherited from systemd service config. The service file (`/etc/systemd/system/hci@.service.d/override.conf`) sets it, but that only applies to the running service — not to build commands.
### The Fix

**Option A (recommended — permanent fix)**: Hardcode `HCI_BASE_PATH` in `package.json` build script so it's always applied regardless of shell environment:

```json
"scripts": {
  "build": "HCI_BASE_PATH=/centre/ vite build",
  ...
}
```

**Option B** (ad-hoc): Set the env var manually each build:

```bash
export HCI_BASE_PATH=/centre/
cd /opt/hermes-control-interface && npm run build
```

### How to Verify
Check the built HTML for correct asset paths:

```bash
curl -s https://hyh36.xyz/centre/ | grep -oP 'src="[^"]*"'
```

Expected output — paths should start with `/centre/`:
```
src="/centre/assets/index-XXXX.js"
```

If paths start with `/` only (no `/centre/` prefix), the build used the wrong base path.

### Impact
Wrong base path causes:
- Assets load from `https://hyh36.xyz/assets/...` instead of `https://hyh36.xyz/centre/assets/...`
- nginx serves the root landing page HTML instead of JS bundles
- Login form loads but submit has no effect (JS never executes)
- "Unexpected token '<'" JSON parse errors from API responses being HTML

## Step 8: Hardcoded `fetch()` Calls Bypassing `api()` Helper

### The Bug Pattern
Some HCI pages use `fetch('/api/setup/check')` directly instead of going through the `api()` helper function (`src/js/core/api.js`). The `api()` function automatically prepends the base path via `withBasePath(url)`, but raw `fetch()` calls don't.

### How to Find
Search for hardcoded `fetch('/api/` calls in the HCI source:

```bash
grep -rn "fetch('/api/" /opt/hermes-control-interface/src/js/
```

### How to Fix
Replace raw `fetch()` with `api()`:
```javascript
// BEFORE (broken — misses base path):
const res = await fetch('/api/setup/check');
const data = await res.json();

// AFTER (correct — includes /centre/ prefix):
const data = await api('/api/setup/check');
```

**Critical**: `api()` returns the parsed JSON object directly, NOT a Response object. So don't call `.json()` on it:
```javascript
// CORRECT:
const data = await api('/api/setup/check');
if (data.ok) { /* use data directly */ }

// WRONG:
const res = await api('/api/setup/check');
const data = await res.json();  // ERROR: res is already an object
```
