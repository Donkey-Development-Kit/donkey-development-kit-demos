# Human-made — `llamaindex/`

LlamaIndex `donkey.llamaindex.llm("…")` (an `OpenAILike`). The
adapter sets `is_chat_model=True` (the default `False` hits `/completions`), so
calls go to the proxy's **`/chat/completions`** route through the SDK's own
transport: **the run id goes on the wire and `last_call` is observed**.

LlamaIndex is a conformance-tested adapter from SDK 0.5.0 (#2141). Its refusal path is
`typed_refusals()` from `donkey_kit.integrations.llamaindex`: wrap the call and the
gateway's refusal leaves the block as the typed error (03). Script 02 is the older live
form that calls `classify()` on the openai error.

## Install

```bash
source .venv/bin/activate
python -m pip install -e "../donkey-development-kit/python[llm,llamaindex]"
```

## Environment

```bash
set -a; source .env.local; set +a       # DONKEY_LLM_PROXY_URL / _CLIENT_ID / _CLIENT_SECRET
```

Change `"gpt-4o"` to a model your proxy routes.

## Scripts

| # | Script | Gateway | Extra needs |
|---|---|---|---|
| 01 | `basic-gw.py` | live | — |
| 02 | `typed-refusals-live.py` | live | PII policy for the first case |
| 03 | `typed-refusals-simulated.py` | none (in-process) | `[llamaindex]`; no proxy variables |

### 01 — basic-gw

```bash
python "demos/human-made/llamaindex/01 - basic-gw.py"
```

`complete(...)` then `chat(...)`. **You should see:** two greetings, `total
tokens`, and `last_call observed …`.

### 02 — typed-refusals-live

```bash
python "demos/human-made/llamaindex/02 - typed-refusals-live.py"
```

Three cases: `PIIDetected` (needs `llm-pii-detection-policy` with `Email`,
action `Reject`), `UpstreamRequestError`, `AuthError`. `OpenAILike` re-raises
the openai error unchanged, so `classify()` types it. **You should see:**
`<case> -> <Type> <entities>` or `<case> NO REFUSAL`.

### 03 — typed-refusals-simulated

```bash
python "demos/human-made/llamaindex/03 - typed-refusals-simulated.py"
```

The offline form of the refusal path. `donkey.simulate(PIIDetected)` injects the captured
refusal, and `with typed_refusals(): await llm.acomplete(...)` raises it typed. No
credentials or live calls; the script carries its own placeholder config.
**You should see:** `PIIDetected llamaindex-simulated`.

## If something goes wrong

- `404 … /completions` — `is_chat_model` was overridden to `False`.
- `404 … /chat/completions` — the proxy's upstream has no chat route.
