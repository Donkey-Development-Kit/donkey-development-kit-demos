# 08 — native framework objects

**Claim:** no adapter returns a wrapper. `donkey.langgraph.chat_model(...)` hands
back a real `langchain_openai.ChatOpenAI`.

```bash
make demo N=08
```

**Needs:** nothing at all. It constructs objects and makes no network calls, so
it supplies obviously-fake config rather than reading credentials or booting a
simulator it would never send a request to. Frameworks that are not installed are
reported with their exact `pip install` line.

**The roster is deliberately uneven.** LangGraph, the OpenAI Agents SDK, Google ADK, Strands,
Microsoft Agent Framework, the Anthropic SDK and LlamaIndex are the deep, conformance-gated
adapters. CrewAI is the one supported at `connection_kwargs()` — the SDK gives you base URL,
headers and client configuration, and you pass them to the framework's own constructor. Name that first; it is much easier to defend
as a decision than to explain as a gap. The decision has a reason: CrewAI was evaluated for promotion in SDK 0.5.0 and not promoted (SDK #2138, recorded in #2142): at `crewai==1.15.50` no supported path carries the SDK's transport for CrewAI's native OpenAI sends, so CrewAI's own provider owns the wire. The blocker is upstream (SDK #2143), and the SDK's framework-support table marks CrewAI known-incompatible (#2152). It is not a gap a demo can close.

**Point at:** `connection_kwargs()` is the *entire supported surface* for CrewAI,
which keeps it a load-bearing method here, not a lesser one. LangGraph, the Agents SDK, ADK, Strands, Agent Framework, the Anthropic SDK and
LlamaIndex are the adapters held to the conformance bar; LangGraph keeps
`ChatOpenAI` on `/chat/completions` (`use_responses_api=False`), the one route
every upstream behind an OpenAI-format proxy serves. The Agents SDK shows why `connection_kwargs()` is shaped per framework: it takes a
pre-built `AsyncOpenAI`, so `donkey.openai_agents.connection_kwargs()` is one
key — `openai_client` — not "no connection_kwargs()". Agent Framework's
`chat_client()` builds an `OpenAIChatCompletionClient` (`api="responses"` opts
into `OpenAIChatClient`), and both take `model=`. Act 4
builds a real `Agent(client=…, middleware=[donkey.agent_framework.policy_middleware()])`
and runs it under `donkey.simulate(PIIDetected)`: `agent.run()` ends as the typed
`PIIDetected`, with the framework's `ChatClientException` on `.framework_error`.
The middleware protocol is confirmed offline against 1.19.0. Act 4 needs
`pip install "donkey-kit[agent_framework]"` and says so when it is missing. And
`donkey.openai()` is still the raw client factory; `donkey.openai_agents` is
this adapter.

**What is verified, and how** (the SDK's `docs/verified-apis.md` §8): the raw
client, LangGraph, the OpenAI Agents SDK, Google ADK, Strands, Agent Framework, the Anthropic SDK
and LlamaIndex are conformance-tested against the simulator. CrewAI
is signature-confirmed offline by the SDK's
`python scripts/verify_frameworks.py`, which is how Agent Framework's `model=`
kwarg is confirmed against 1.19.0. ADK's `gemini()` is live-verified through a
`Format=Gemini` proxy. The proxy contract itself is live-verified. An adapter
raises "blocked on verification" only when the installed framework version
lacks the class or field it depends on.

## How to run

**Offline.** No gateway, no simulator, no credentials. `--target` is ignored.

**1. Set up once** (from the repo root):

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e .
python -m pip install -e "../donkey-development-kit/python[llm]"   # or: python -m pip install -e ".[sdk]"
make doctor                    # what is installed; prints no secrets
```

Optional: Each framework row needs that framework installed (e.g. `[langgraph]`, `[openai-agents]`, `[anthropic]`); missing ones are reported, not failed.

**2. Run it:**

```bash
make demo N=08
python run.py 08                           # same thing without make
```

**3. What you should see:**

1. One row per framework: the native object the adapter builds and the governed kwargs it received.
2. `What is and is not verified here` — conformance-tested (raw client, LangGraph, Agents SDK, ADK, Strands, Agent Framework, Anthropic, LlamaIndex), signature-confirmed offline (CrewAI), live-verified (ADK `gemini()`).

**4. If something goes wrong:**

- `Missing prerequisites` — the demo names the module and the `pip install` line; it exits 0 without running anything.
- `The demo raised` — re-run with `DEMO_TRACEBACK=1` for the full, still-masked traceback.
- Presenting? `DEMO_PAUSE=1` waits for Enter between acts. Leave `DEMO_REDACT` unset (masking on) when recording.

Build guide: `BG §1.8`. See [PRESENTING.md](../../../PRESENTING.md#08--framework-objects).
