---
name: hermes-agent-multi-profile-platform
description: Configure and manage multiple Hermes Agent profiles across different messaging platforms, including binding, isolation, and cross-platform coexistence.
---

# Hermes Agent: Multi-Profile Multi-Platform Configuration

## Architecture

- Each Hermes Agent profile (`--profile <name>`) is an independent process with its own:
  - `config.yaml` — model, agent settings, toolsets
  - `.env` — platform credentials scoped to that profile
  - `gateway_state.json` — which platforms are connected, PID, status
  - `channel_directory.json` — known chats/channels per platform
- A single Agent process can connect to **multiple platforms simultaneously**
- Platform isolation between profiles = separate `.env` files with distinct credentials

## Inspection Pattern

### 1. Check which platforms a running agent serves

```bash
cat /root/.hermes/profiles/<name>/gateway_state.json | jq '.platforms'
```

### 2. Check actual env vars inherited by agent process

```bash
cat /proc/<PID>/environ | tr '\0' '\n' | grep -iE "WEIXIN|FEISHU|HERMES_HOME|HERMES_SESSION_KEY"
```

**Important**: Agents inherit env vars from their parent shell. A profile started from another profile's shell may inherit wrong platform credentials.

### 3. Check which channels the agent is serving

```bash
cat /root/.hermes/profiles/<name>/channel_directory.json
```

## Configuration Pattern

### Binding a profile to specific platforms

**Key insight**: platform binding is controlled by the `.env` file in the profile directory, NOT by `config.yaml`. Common platform env vars:

- **Weixin**: `WEIXIN_ACCOUNT_ID`, `WEIXIN_TOKEN`, `WEIXIN_BASE_URL`, `WEIXIN_CDN_BASE_URL`, `WEIXIN_DM_POLICY`, `WEIXIN_ALLOW_ALL_USERS`, `WEIXIN_HOME_CHANNEL`
- **Feishu**: `FEISHU_APP_ID`, `FEISHU_APP_SECRET`, `FEISHU_ALLOW_ALL_USERS`

### Isolating platforms between profiles

Each profile gets its own `~/.hermes/profiles/<name>/.env` with ONLY the platform credentials it needs. Start the gateway:

```bash
cd /opt/hermes-agent && source .venv/bin/activate && \
python -m hermes_cli.main --profile <name> gateway run --replace &
```

## Common Pitfalls

1. **Env var inheritance from parent shell**: Starting profile B from profile A's shell context causes B to inherit A's env vars. Always verify with `/proc/<PID>/environ`. To avoid this, launch from a clean root shell or explicitly manage env vars.

2. **Same Weixin account can't serve two gateways**: Weixin iLink protocol binds one account to one gateway connection. Two profiles cannot share the same `WEIXIN_ACCOUNT_ID`.

3. **Feishu App ID is per-profile**: Each Feishu app can only bind to one gateway. Two profiles need two separate Feishu app credentials.

4. **Profile running on wrong platform**: If a profile is connected to a platform it shouldn't be, check:
   - Its `.env` file for unwanted credentials
   - The parent shell environment at launch time
   - `gateway_state.json` for actual connection status

## Verification

```bash
# List all running Hermes agent profiles
ps aux | grep "hermes_cli.main.*--profile" | grep -v grep

# For each running profile, check gateway platforms
for pid in $(pgrep -f "hermes_cli.main.*gateway run"); do
  echo "=== PID $pid ==="
  cat /proc/$pid/environ | tr '\0' '\n' | grep -E "HERMES_HOME|HERMES_SESSION_KEY"
done

# Check gateway state files for all profiles
for d in /root/.hermes/profiles/*/; do
  echo "--- $(basename $d) ---"
  python3 -c "import json; d=json.load(open('${d}gateway_state.json')); print(json.dumps(d.get('platforms',{}), indent=2))" 2>/dev/null
done
```
