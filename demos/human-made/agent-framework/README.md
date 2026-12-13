# Human-made — `agent-framework/`

Microsoft Agent Framework. `donkey.agent_framework.chat_client("…")` builds an
`OpenAIChatCompletionClient` (the kwarg is `model=`) that calls `/chat/completions`
through the SDK's own transport (`api="responses"` opts into `OpenAIChatClient`
and `/responses`): **the run id goes on the wire and `last_call` is
observed** in the context that made the call.

Agent Framework is a conformance-tested adapter from SDK 0.5.0 (#2139). Its refusal
path is `donkey.agent_framework.policy_middleware()`: it ends the run as the typed
refusal and keeps the framework's `ChatClientException` on `.framework_error` (04).
Script 02 is the older live form that calls `classify(err.__cause__.response)`.

## Install

```bash
source .venv/bin/activate
python -m pip install -e "../donkey-development-kit/python[llm,local,agent_framework]"
```

## Environment

```bash
set -a; source .env.local; set +a       # DONKEY_LLM_PROXY_URL / _CLIENT_ID / _CLIENT_SECRET
```

Change `"gpt-4o"` to a model your proxy routes (the provisioned DDK proxies
route `gpt-5.4-mini`).

## Scripts

| # | Script | Gateway | Extra needs |
|---|---|---|---|
| 01 | `basic-gw.py` | live | — |
| 02 | `typed-refusals-live.py` | live | PII policy for the first case |
| 03 | `start-gateway.py` | local simulator | `[local]` |
| 04 | `policy-middleware-simulated.py` | none (in-process) | `[agent_framework]`; no proxy variables |

### 01 — basic-gw

```bash
python "demos/human-made/agent-framework/01 - basic-gw.py"
```

**You should see:** the reply, `total tokens` from Agent Framework's
`usage_details`, and `last_call observed …`. The script reads it inside its
`async def main()`: `asyncio.run()` gives the call its own context, so a read
after it returns would see `unobserved`.

### 02 — typed-refusals-live

```bash
python "demos/human-made/agent-framework/02 - typed-refusals-live.py"
```

Three cases: `PIIDetected` (needs `llm-pii-detection-policy` with `Email`,
action `Reject`), `UpstreamRequestError`, `AuthError`. Agent Framework wraps
the openai error in `ChatClientException`; the response rides on `__cause__`,
so the script calls `classify(err.__cause__.response)`. **You should see:**
`<case> -> <Type> <entities>` or `<case> NO REFUSAL`.

### 03 — start-gateway

```bash
python "demos/human-made/agent-framework/03 - start-gateway.py"
```

No gateway: `start_gateway()` with `pii_block:every=2` over two tickets.
**You should see:** `ok …`, then `refused PIIDetected ['Email']`, then
`requests 2`.

### 04 — policy-middleware-simulated

```bash
python "demos/human-made/agent-framework/04 - policy-middleware-simulated.py"
```

The offline form of the refusal path. A real `Agent` with
`middleware=[donkey.agent_framework.policy_middleware()]` runs under
`donkey.simulate(PIIDetected)`. No credentials or live calls; the script carries its own
placeholder config. **You should see:** `PIIDetected agent-framework-simulated
ChatClientException`: the typed refusal, the run's correlation id, and the framework's
own error on `.framework_error`.

## If something goes wrong

- `TypeError … model_id` — an older Agent Framework; the scripts target the
  1.19.0 `model=` kwarg.
- `last_call unobserved` — read in a different context from the call; see 01.
