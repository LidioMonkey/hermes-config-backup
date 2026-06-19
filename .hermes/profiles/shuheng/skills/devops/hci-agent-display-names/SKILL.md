---
name: hci-agent-display-names
description: Customize how agent names are displayed in the HCI web interface — replace system names with Chinese/friendly names across all pages.
---

# HCI Agent Display Names Customization

## When to Use
The user asks to rename agents in the HCI web UI (AGENTS page, HOME gateways, SKILLS install modal), but the underlying agent profile names (`zhiwei`, `lixing`, etc.) should remain unchanged.

## Architecture Overview
Agent names in HCI flow through this pipeline:
1. `hermes profile list` CLI → parsed by server (`server.js` `parseHermesProfileList`)
2. API `/api/profiles` returns `{name, model, gateway, alias, active}`
3. Frontend pages render `p.name` (uppercase system name) in cards/lists

The `p.alias` field currently mirrors the profile name — it's NOT a display alias in the traditional sense. The cleanest approach is a **frontend-only name map**.

## Pages That Display Agent Names

| Page | File | What to modify |
|---|---|---|
| AGENTS card grid | `src/js/pages/agents.js` | Card title `${p.name}` |
| AGENTS detail page | `src/js/pages/agents.js` | Page title `Agent: ${name}` |
| HOME gateways list | `src/js/pages/home.js` | Stat label `${p.name}` |
| SKILLS install modal | `src/js/pages/skills.js` | Profile label (escaped with `escapeHtml()`) |
| CHAT sidebar dropdown | `src/js/chat/core.js` | `<select>` option text `${p.name}` |
| CHAT active agent panel | `src/js/chat/core.js` | Agent current name `selectedProfile.name` |
| CHAT agent list | `src/js/chat/core.js` | Agent list item name `p.name` |

## Implementation Steps

### 1. Add name map at top of each module
```javascript
const AGENT_CN_NAMES = {
  zhiwei: '知微',
  lixing: '砺行',
  shixu: '时叙',
  wenshu: '文枢',
  lijing: '历镜',
  hengshuo: '衡朔',
  shuheng: '枢衡',
};
```

### 2. Replace `p.name` display in templates
Replace `${p.name}` with `${AGENT_CN_NAMES[p.name] || p.name}` in template literals.

**Important for escaped contexts**: When using `escapeHtml()`, wrap the map lookup:
```javascript
${escapeHtml(AGENT_CN[p.name] || p.name)}
```

### 3. Agent detail page (separate location)
The detail page uses `name` variable (not `p.name`), but the map works the same:
```javascript
<div class="page-title">Agent: ${AGENT_CN_NAMES[name] || name}</div>
```

### 4. Chat page (core.js)
The chat page displays agent names in three places within `src/js/chat/core.js`:

**a) Agent selector dropdown** (line ~21-25):
```javascript
const AGENT_CN = { zhiwei:'知微', lixing:'砺行', shixu:'时叙', wenshu:'文枢', lijing:'历镜', hengshuo:'衡朔', shuheng:'枢衡' };
function agentCN(name) { return AGENT_CN[name] || name; }

const profileOptions = profiles.map(p =>
  `<option value="${p.name}">${agentCN(p.name)}${p.active ? ' ★' : ''}</option>`
).join('');
```

**b) Active agent panel** (`updateChatAgentPanel()` function, line ~737):
```javascript
<span class="agent-current-name">${escapeHtml(agentCN(selectedProfile.name))}</span>
```

**c) Agent list items** (same function, line ~748):
```javascript
<span class="agent-list-name">${escapeHtml(agentCN(p.name))}</span>
```

The `agentCN()` helper function should be defined at the top of the module alongside `_chatInfoProfiles`.

### 5. Build and restart
```bash
cd /opt/hermes-control-interface
npm run build
systemctl restart hci@prod.service
```

## Pitfalls
- **Vite tree-shaking**: The map variable must be **referenced** in the template, not just defined. Dead code elimination may strip unused variables.
- **Backend vs frontend**: Don't modify server.js profile parsing or profile config.yaml `name` fields — the system name is used for API routing, CLI commands, and file paths.
- **Alias field is not what you think**: `p.alias` from the API currently mirrors the profile name. It's from the CLI output, not a user-configurable display name.
- **Verify with grep**: After building, confirm the Chinese names made it into the output:
  ```bash
  grep -o "知微\|砺行\|时叙" /opt/hermes-control-interface/dist/assets/index-*.js
  ```
  Each name should appear once per file that references it (3 total if all 3 files are modified).

## Verification
1. Build succeeds with no errors
2. Service restarts cleanly (`systemctl is-active hci@prod.service` → `active`)
3. Login to HCI and check AGENTS page card titles
4. Check HOME page Gateways list
5. Try installing a skill to verify SKILLS modal shows Chinese names
