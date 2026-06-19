---
name: hci-troubleshooting
description: Systematic approach to troubleshooting Hermes Control Interface (HCI) — login failures, blank pages, missing data, nginx proxy issues, and multi-source data problems.
version: 2.0
author: shuheng
tags: [hci, nginx, hermes, troubleshooting, caldav]
---

# HCI Troubleshooting Guide

## Common Issues & Diagnostic Flow

### Issue 1: Login fails / "network error" / "rate-limited"

**Root causes (in order of likelihood):**
1. **Wrong username/password** — HCI uses multi-user auth via `~/.hermes/hci-users.json`. Check actual username (may not be `lidio`).
2. **Rate limited** — 5 failed attempts = 15 min lock. Restart `hci@prod.service` to clear in-memory rate limit.
3. **nginx proxy prefix mismatch** — Frontend built with `HCI_BASE_PATH=/centre/`, so JS sends requests to `/centre/api/auth/login`. But nginx doesn't always strip the prefix. **Fix: use `rewrite ^/centre(/.*)$ $1 break;` before `proxy_pass`.**

**Check:**
```bash
# Test backend directly (bypasses nginx)
curl -X POST http://127.0.0.1:10272/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"star","password":"..."}'

# Test through nginx
curl -k -X POST 'https://hyh36.xyz/centre/api/auth/login' \
  -H 'Content-Type: application/json' \
  -d '{"username":"star","password":"..."}'
```

**Password reset:**
```bash
python3 -c "
import bcrypt, json
salt = bcrypt.gensalt(rounds=10)
hash = bcrypt.hashpw(b'newpassword', salt)
data = json.load(open('/root/.hermes/hci-users.json'))
for u in data['users']:
    if u['username'] == 'star':
        u['password_hash'] = hash.decode()
json.dump(data, open('/root/.hermes/hci-users.json','w'), indent=2)
"
```

### Issue 2: Pages show "network" error on login screen

**Check sequence:**
1. First hit backend directly (bypass nginx) — `/api/auth/login`
2. Then hit through nginx — `/centre/api/auth/login`
3. If backend works but nginx doesn't → **proxy prefix stripping issue**

**Nginx prefix stripping:**
The `proxy_pass http://127.0.0.1:10272/;` WITH trailing slash is supposed to strip the location prefix, but it's INCONSISTENT — works for some requests but fails for others (especially POST and static assets). **Always use explicit rewrite:**

```nginx
location /centre/ {
    rewrite ^/centre(/.*)$ $1 break;
    proxy_pass http://127.0.0.1:10272;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    # ... other headers
}
```

**CRITICAL: Use `location ~ ^/centre/assets/` (regex) NOT nested location for asset caching.**
Nested locations inside a `location /centre/` block do NOT inherit the parent's `rewrite` rule. Each sub-location needs its own rewrite. Safer approach: use separate flat locations with regex:

```nginx
# Assets — with rewrite
location ~ ^/centre/assets/ {
    rewrite ^/centre(/.*)$ $1 break;
    proxy_pass http://127.0.0.1:10272;
    add_header Cache-Control "public, immutable, max-age=31536000" always;
}

# i18n — with rewrite  
location ~ ^/centre/i18n/ {
    rewrite ^/centre(/.*)$ $1 break;
    proxy_pass http://127.0.0.1:10272;
    add_header Cache-Control "no-store, no-cache, must-revalidate" always;
}

# API — with rewrite
location ~ ^/centre/api/ {
    rewrite ^/centre(/.*)$ $1 break;
    proxy_pass http://127.0.0.1:10272;
}

# Fallback for everything else under /centre/
location /centre/ {
    rewrite ^/centre(/.*)$ $1 break;
    proxy_pass http://127.0.0.1:10272;
}
```

**IMPORTANT:** Apply this rewrite to ALL proxy locations for HCI. Missing one causes silent failures.

**Never Nest Cache Rules With Rewrite.** You cannot put `add_header` inside a nested location inside a rewrite location — the nested location doesn't inherit the rewrite, so the URL won't reach the backend correctly. Instead, use separate regex locations at the top level of the `server` block.

### Issue 3: Usage page shows zero data

**Data exists but page is blank?**
Check the API response first:
```bash
# Login to get cookie
COOKIE=$(curl -s -k -X POST 'https://hyh36.xyz/centre/api/auth/login' \
  -H 'Content-Type: application/json' \
  -d '{"username":"star","password":"..."}' \
  -c - | grep hermes_ui_auth | awk '{print $NF}')

# Check usage API
curl -s -k -b "hermes_ui_auth=$COOKIE" \
  'https://hyh36.xyz/centre/api/usage/7'
```

**If API has data but frontend shows zeros →** frontend needs the APPLY button clicked, or there's a JS rendering error. Check browser console.

**If API returns no data →** check which database the API is reading from:

| API Endpoint | Reads from |
|---|---|
| `/api/usage/:days` | `~/.hermes/state.db` (top-level) |
| `/api/usage/daily/:days` | Top-level when "All agents"; profile-specific when filtered |
| `/api/office/kanban` | JSON files (`office-departments.json`) |
| `/api/office/agent-states` | `hermes agents list --json` CLI output |

**Key insight:** Top-level `~/.hermes/state.db` has ALL session data (125+ sessions, 8000+ messages). Profile-specific `~/.hermes/profiles/*/state.db` may be empty if agents are called via `delegate_task` (not independent gateway).

### Issue 4: Agent page "not showing default agent"

**Not usually a bug.** The agents page shows two concepts:
1. `default` — a profile named "default" (may be stopped)
2. **Active default** — marked with "DEFAULT" badge, determined by `~/.hermes/active_profile`

Check current active profile:
```bash
cat ~/.hermes/active_profile
```

The API at `/api/profiles` returns `active: true/false` per profile based on this file, and the frontend uses that to show the DEFAULT badge.

### Issue 5: "network" error showing inside the login page

This is the login error text element (`<div id="login-error">`). The frontend shows "network" when:
- The fetch to `/api/auth/status` fails completely (network error)
- **Or** when the initial page init hits an error before user even tries to login

Check by inspecting the element:
```javascript
document.getElementById('login-error')?.textContent
```

### Issue 6: Login lost on every HCI restart (CRITICAL — most common)

**Root cause:** HCI stores all login sessions in an in-memory `tokenToUser` Map (`server.js`). Every `systemctl restart hci@prod.service` destroys the Map. Browser still has the old cookie, but the server doesn't recognize it → 401 → login page.

**The Fix: Add SQLite-backed persistent session storage.**

The project already has `better-sqlite3` as a dependency. Make these changes in `server.js`:

**Step 1 — Add session DB initialization (after the auth require block, ~line 1848):**

```javascript
// ── Persistent session storage (SQLite) ──
const SESSION_DB_PATH = path.join(CONTROL_STATE_DIR, 'sessions.db');
let sessionDb;

function initSessionDb() {
  try {
    if (!fs.existsSync(CONTROL_STATE_DIR)) {
      fs.mkdirSync(CONTROL_STATE_DIR, { recursive: true });
    }
    sessionDb = new Database(SESSION_DB_PATH, { readonly: false });
    sessionDb.pragma('journal_mode = WAL');
    sessionDb.exec(`
      CREATE TABLE IF NOT EXISTS auth_sessions (
        token TEXT PRIMARY KEY,
        username TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'viewer',
        permissions TEXT,
        created_at INTEGER NOT NULL,
        expires_at INTEGER NOT NULL
      )
    `);
    // Remove expired sessions on startup
    const now = Date.now();
    sessionDb.prepare('DELETE FROM auth_sessions WHERE expires_at < ?').run(now);
    console.log('[Auth] Session DB ready at', SESSION_DB_PATH, '—', 
      sessionDb.prepare('SELECT COUNT(*) as cnt FROM auth_sessions').get().cnt, 'active sessions');
  } catch (e) {
    console.error('[Auth] Failed to init session DB, falling back to memory-only:', e.message);
    sessionDb = null;
  }
}
initSessionDb();
```

**Step 2 — Add persistence helpers after tokenToUser:**

```javascript
function persistToken(token, username, role, permissions) {
  if (!sessionDb) return;
  const expiresAt = Date.now() + 24 * 60 * 60 * 1000;
  sessionDb.prepare(`
    INSERT OR REPLACE INTO auth_sessions (token, username, role, permissions, created_at, expires_at)
    VALUES (?, ?, ?, ?, ?, ?)
  `).run(token, username, role, permissions ? JSON.stringify(permissions) : null, Date.now(), expiresAt);
}

function deletePersistedToken(token) {
  if (!sessionDb) return;
  sessionDb.prepare('DELETE FROM auth_sessions WHERE token = ?').run(token);
}

function loadPersistedSessions() {
  if (!sessionDb) return;
  const rows = sessionDb.prepare('SELECT * FROM auth_sessions WHERE expires_at > ?').all(Date.now());
  for (const row of rows) {
    tokenToUser.set(row.token, {
      username: row.username,
      role: row.role,
      permissions: row.permissions ? JSON.parse(row.permissions) : undefined,
    });
  }
  if (rows.length > 0) {
    console.log(`[Auth] Loaded ${rows.length} persistent sessions from disk`);
  }
}
loadPersistedSessions();
```

**Step 3 — In `createAuthToken`, add `persistToken(...)` after `tokenToUser.set(...)`**

**Step 4 — In `getCurrentUser`, add SQLite fallback after the memory lookup:**
```javascript
let user = tokenToUser.get(token);
if (!user && sessionDb) {
  const row = sessionDb.prepare('SELECT * FROM auth_sessions WHERE token = ? AND expires_at > ?').get(token, Date.now());
  if (row) {
    user = { username: row.username, role: row.role, permissions: row.permissions ? JSON.parse(row.permissions) : undefined };
    tokenToUser.set(token, user);
  }
}
return user || null;
```

**Step 5 — In logout handler, also call `deletePersistedToken(token)`**

**Step 6 — Add DB cleanup to the existing periodic cleanup interval**

**Verification:**
```bash
# Login & verify DB
curl -s -X POST 'https://hyh36.xyz/centre/api/auth/login' \
  -H 'Content-Type: application/json' \
  -d '{"username":"star","password":"..."}' -c /tmp/hci_cookies.txt
sqlite3 ~/.hermes/control-interface/sessions.db "SELECT username, role FROM auth_sessions;"

# Restart & verify session survives
systemctl restart hci@prod.service
curl -s 'https://hyh36.xyz/centre/api/profiles' -b /tmp/hci_cookies.txt
# Should return data, not 401

# Check "Loaded N persistent sessions from disk" in logs
journalctl -u hci@prod.service --no-pager | grep -i "auth\|session"
```

## Service Management

```bash
# Check status
systemctl status hci@prod.service
systemctl status nginx
systemctl status radicale

# Restart (clears rate limits and in-memory tokens)
systemctl restart hci@prod.service

# Reload nginx config
nginx -t && systemctl reload nginx

# Check HCI logs
journalctl -u hci@prod.service --no-pager -n 50
```

## Database Locations

| Database | Path | Contents |
|---|---|---|
| Top-level state | `~/.hermes/state.db` | All sessions, messages, tokens |
| HCI users | `~/.hermes/hci-users.json` | Login accounts (bcrypt) |
| Active profile | `~/.hermes/active_profile` | Currently active profile name |
| HCI sessions (persistent fix) | `~/.hermes/control-interface/sessions.db` | Auth tokens (survives restart) |
| Profile states | `~/.hermes/profiles/*/state.db` | Per-profile session data |

## Pitfalls

1. **Do NOT blindly restart HCI when troubleshooting login** — without the SQLite persistence fix, this invalidates all in-memory auth tokens, forcing users to re-login.
2. **Password hash vs token** — HCI uses bcrypt password hashes in `hci-users.json` AND in-memory `tokenToUser` Map. Restarting clears the Map but passwords remain valid.
3. **HCI login sessions are in-memory only by default!** The `tokenToUser` Map lives entirely in Node.js heap. Every restart invalidates ALL active sessions. **Fix: add SQLite-backed persistent session storage** (see Issue 6 above).
4. **nginx trailing slash behavior** — `proxy_pass http://backend/;` with trailing slash is supposed to strip the location prefix, but it's inconsistent for POST/WebSocket. Always use explicit `rewrite ^/centre(/.*)$ $1 break;` + proxy_pass WITHOUT trailing slash for reliable prefix stripping.
5. **HCI login rate limit is IN-MEMORY** — restarting the service clears it, but also drops all active sessions.
6. **"network" error text in login screen** is the frontend's generic error display, not necessarily a real network failure — could be 401/404/rate-limit or any fetch rejection.
7. **CRITICAL: Subagents changing user passwords is dangerous.** Always (a) get user confirmation before changing passwords in shared systems, (b) if changed for testing, reset back to the original password immediately after, (c) verify with curl afterward.
8. **nginx prefix stripping affects ALL HCI proxy locations** — must ALL have the rewrite rule. Missing one causes silent failures.
9. **Browser automated testing limitation:** The browser tool has its own session/cookies separate from curl. Even if curl login works through nginx, the browser may show stale state.
10. **Service Worker cache can cause stale behavior after nginx config changes.** The old SW may continue serving cached 404 responses. Fix: clear browser cache or use incognito window for final verification.
11. **delegate_task vs gateway: different data paths.** When agents are called via `delegate_task` (subagent), all token/session data is recorded under the parent profile (e.g. shuheng). Per-profile `state.db` files remain empty.
12. **Always verify nginx proxy fixes with BOTH curl AND browser.**
13. **The SIMPLEST and most reliable nginx approach is a SINGLE server-level rewrite:** `rewrite ^/centre(/.*)$ $1 break;` at the `server` block level, then a single `location /` with `proxy_pass http://127.0.0.1:10272$uri$is_args$args;`. This avoids all nesting/rewrite-inheritance pitfalls.
14. **DO NOT nest locations inside the rewrite location.** Nested locations do NOT inherit the parent's `rewrite` directive.
15. **HCI WS errors are harmless.** The console shows `[WS] error` and `[WS] disconnected` repeatedly with exponential backoff reconnection. These errors DO NOT affect any functionality.
16. **After adding SQLite session persistence, verify with `journalctl` that "Loaded N persistent sessions from disk" appears after restart.**
