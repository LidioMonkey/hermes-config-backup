---
name: llm-api-proxy-testing
description: Systematically test third-party LLM API proxy endpoints to discover available models, test chat completions, and build optimal model routing for multi-agent systems.
tags:
  - api-testing
  - llm-provider
  - model-routing
  - proxy-endpoint
---

# LLM API Proxy Endpoint Testing

Systematic approach to testing third-party LLM proxy/aggregator endpoints to discover available models, verify connectivity, and build optimal model-to-agent routing.

## When to Use

- User provides API keys + base URLs for multiple LLM providers
- Need to determine which models are actually available (keys may have limited access)
- Setting up multi-agent system with model/provider routing
- Providers with confusing path formats (e.g., 火山引擎's dual-protocol endpoints)

## Testing Methodology

### 1. List Models Endpoint

Always try `/v1/models` first to get the full catalog:

```bash
curl -s -m 15 "https://<base-url>/v1/models" \
  -H "Authorization: Bearer <key>"
```

**Pitfall**: Some providers don't support `/v1/models` and return 404. This is expected — proceed to test chat completions directly.

### 2. Test Chat Completions (smoke test)

Use a minimal payload to verify actual availability:

```bash
curl -s -m 15 "https://<base-url>/v1/chat/completions" \
  -H "Authorization: Bearer <key>" \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hello"}],"max_tokens":10}'
```

Parse with Python for cleaner output:
```bash
... | python3 -c "import sys,json; d=json.load(sys.stdin); print('OK:', d['choices'][0]['message']['content'] if 'choices' in d else d)"
```

### 3. Path Format Variations to Try

Some providers use non-standard paths. Try these in order:

| Variation | Example |
|---|---|
| Standard | `https://api.example.com/v1/chat/completions` |
| Base with version | `https://example.com/api/v1/chat/completions` |
| Nested API path | `https://example.com/api/coding/v3/chat/completions` (CodePlan) |
| Version in base only | `https://example.com/api/v3/chat/completions` (standard) |

**Common pitfalls:**
- Provider docs may show `api/coding/v3` as base path (CodePlan interface — only supports specific models)
- Same provider may have a separate `api/v3` path that supports ALL models
- Always test both if the provider mentions two protocols (OpenAI-compatible + Anthropic-compatible)

### 4. 火山引擎 Special Case

火山引擎 (Volcengine/Ark) has two different API paths with different model availability:

**Standard OpenAI-compatible** (use this for full model access):
```
Base URL: https://ark.cn-beijing.volces.com/api/v3
Key format: ark-xxxxxxxxxxxxxx
```

**CodePlan interface** (limited model support — code-only):
```
Base URL: https://ark.cn-beijing.volces.com/api/coding/v3
Key format: same ark- key
```

The CodePlan interface returns `UnsupportedModel` error for non-code models. Always prefer the standard `/api/v3` path.

### 5. Model Availability Testing

After discovering available models from `/v1/models`, filter by status and test key candidates:

```bash
# Filter for active models (status != Shutdown, != Retiring)
# Then test each promising model with chat completions
for model in "doubao-seed-2-0-pro-260215" "deepseek-v4-pro-260425"; do
  curl -s -m 15 "https://<base>/v1/chat/completions" \
    -H "Authorization: Bearer <key>" \
    -H "Content-Type: application/json" \
    -d "{\"model\":\"$model\",\"messages\":[{\"role\":\"user\",\"content\":\"hello\"}],\"max_tokens\":10}"
done
```

### 6. Classification by Agent Tier

Once available models are identified, classify them into tiers:

| Tier | Purpose | Example Models |
|---|---|---|
| **Heavy/Pro** | Complex reasoning, teaching, code review | deepseek-v4-pro, gpt-5.5, claude-opus-4 |
| **Medium/Lite** | Daily planning, scheduling, data queries | doubao-seed-2-0-lite, gpt-5.4-mini, claude-sonnet |
| **Light/Mini** | Simple routing, data writes, no reasoning | doubao-seed-2-0-mini, deepseek-v4-flash |

### 7. Error Handling Patterns

| Error | Likely Cause | Fix |
|---|---|---|
| `401 Unauthorized` / `AuthError` | Wrong key format or expired key | Try prefix variations (sk-, ark-, apikey-) |
| `404 Not Found` | Wrong path format | Try alternative path patterns (see step 3) |
| `UnsupportedModel` | Model not allowed on this path | Try different endpoint path on same provider |
| `502 Bad Gateway` | Upstream unavailable or model deprecated | Skip this model, try alternatives |
| `get_channel_failed` | Pool proxy out of credits/endpoints for this model | Mark model as unavailable |
| `InvalidEndpointOrModel.NotFound` | Model not provisioned for this key | Only accessible models show up (some listed models may not be accessible) |

## Output Format

After testing, present results as a markdown table with:

| Provider | Base URL | Verified Models | Status |
|---|---|---|---|
| Provider A | url | model1, model2, model3 | ✅ |
| Provider B | url | model1, model2 | ⚠️ partial |

Followed by per-agent recommendations table:

| Agent | Recommended Model | Provider Endpoint | Rationale |
|---|---|---|---|
| AgentA | best-model | URL | reasoning |
| AgentB | lite-model | URL | lightweight |
