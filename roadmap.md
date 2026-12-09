# Demo roadmap

This is the **demos** backlog, not the SDK's. The SDK roadmap (phases, HITL,
A2A, tool access) lives in the
[DDK docs](https://docs.donkey-kit.dev/roadmap).
This page answers: *which shipped SDK surfaces already have a demo, in which
suite, and what still needs writing.*

Two suites, two jobs — see [README.md](README.md) for how they differ.

| Suites | Path | Add a demo here when… |
|---|---|---|
| **Claude-made** | `demos/claude-made/NN_name/` | The room needs a story, acts, redaction, and `make demo N=…` |
| **Human-made** | `demos/human-made/<framework>/NN - name.py` | Someone should be able to run or paste a straight-line script |

Do not duplicate a narrative demo as a second story. If claude-made already
covers it, human-made only needs a short OpenAI (or other-framework) script.
If human-made already covers it, claude-made only needs a narrative when the
room must see it.

---

## Shipped

### Claude-made (`01`-`27`)

Governed client (async and `sync=True`) and raw-vs-governed 403; typed refusals
including live regex-prompt-guard, Azure content-safety and Bedrock Guardrails,
`GatewayUnavailable` and the two `AuthError` remediations;
budget / `pace` / `wait_for_reset()` **only when `reset_at` is known**;
`simulate()` plus `--scenario` parsing and **`start_gateway()`**; conformance
plugin and `donkey test` as the CLI front-end; GenAI spans, cost tags,
routing/usage attributes, and **zero-config OTLP**; model handles; framework
objects including Agents SDK `connection_kwargs() → {openai_client}` and Agent
Framework `policy_middleware()`; LangGraph live loop; `last_call` and opt-in
`ModelSubstituted`; `@donkey.governed` / `@donkey.tool` (in 01 and 09);
**`donkey init`**; **`donkey scaffold`** and its readiness report (25); **OTLP log records** of DDK decisions (26); **audit join** run id → log → span → gateway header (27); **`ToolSet.filter`**; **JWT / model-wallet auth**
(`llm_proxy_auth="jwt"`); **`donkey doctor` against the local simulator**;
**provider passthrough** — per-provider `request_id`, Gemini's list error
envelope, and the Anthropic/Gemini ingress Formats.

Browser showcase (`demos/showcase`, 55 cards): 13 live chat cards, including the
simulator-backed kill-handling, CIBA pending/denied, regex-prompt-guard,
request-rate-limit and refusal-reactions cards, plus descriptive-only
`shipped` cards. Groups are Model / MCP / A2A / Identity & Approvals /
Observability / Developer tooling. Three runnable `live`/`story` cards use
`POST /api/story` for MCP refusals, lockfile drift and outbound A2A. The route,
frontend step/span rendering and recorder are implemented; `stories.json`
contains their responses, validated by `make check-showcase` alongside catalog
parity and existing recordings. Model recordings are unchanged. Narrative
companions are demos 17-24; their broader coverage is not showcase evidence.

| Runnable showcase story | Executed and recorded evidence | Boundary |
|---|---|---|
| `mcp-refusals` | Request and response `PIIDetected`, each followed by the `times=1` baseline; `global-access` denial as `ToolNotInProfile`; schema/poisoning generic | Global Access only, not ABAC in this story. Native LangGraph binding and method-wide replay with rewritten RPC IDs; no live framework/policy certification. |
| `tool-lockfile` | Unchanged catalog binds; changed descriptor, removed tool and missing server raise drift; added unpinned tool is excluded | Offline listing, provisional; detects drift, not authorization. Missing/invalid lock behavior is described by the SDK and narrative 23, not an executed showcase step. |
| `a2a-outbound` | v1 synthetic baseline send/stream; `azure-block-send` as `ContentSafetyBlocked`, `rate-stream` as `TokenBudgetExceeded`, `pii-send` as privacy-safe generic `ToolInvocationError`; safe spans | v1 only. Narrative 24 has v0.3 and more refusal cases. Provisional/offline-verified; no successful gateway send/SSE, OAuth completion or quality-evaluation evidence. |

Coverage added for #47-59:

| Story | Executable evidence | Boundary |
|---|---|---|
| 03 budget extensions | Gateway token/request windows, separate provider quotas, reset parsing and route/partial observation | Offline-only synthetic headers; provider quota is observe-only |
| 05 conformance | Same naive/fixed/exemption verdicts in in-process and server modes | Server mode is real loopback HTTP, not live gateway evidence |
| 06 telemetry extensions | Cross-hop correlation, concurrent attribution, usage details, local OTLP and flush ownership | Offline-only; business-group header is an unverified placeholder |
| 15 guardrail vendors | Vendor fields and span attributes; Model Armor and CrowdStrike; fail-closed outage | Model Armor live capture; CrowdStrike/503 policy-source-derived, not simulator selectors |
| 16 existing CI publish story | Non-executing scan, deterministic dry-run, digest changes, invalid declarations | Registration only; connected-app auth unverified live, agent publication skipped |
| 17 refusal reactions | Bounded wait/resend/fallback, local escalation, classifier scope/cleanup | Only a new governed request can succeed; synthetic reset/custom shape |
| 18 kill handling | Kill wakes waiter, latches pacing/reset waits, blocks recovery handlers | Consumes a simulated decision; no kill administration or network firewall |
| 19 approvals | Base registry decisions/expiry, native LangGraph checkpoints and approval spans | Advisory; registry is process-global memory, native pauses have no DDK expiry |
| 20 descriptors | Framework-owned schema, `auto:check` drift, official MCP `tools/list` in memory | Auto imports execute; local protocol fidelity is not discovery/binding |
| 21 A2A | Official SDK app/card/tasks, refusal recovery, task/model traces and cleanup | Narrative uses ASGI lifespan; human-made companion verifies blocking launcher over local TCP; no streaming or gateway exposure tested |
| 22 MCP refusals | `simulate_mcp()` through a LangGraph binding: `PIIDetected` (both phases), `ToolNotInProfile`, baseline after `times=1`, schema/poisoning not typed | Replayed packaged captures, not live; selector is method-wide; ADK/CrewAI refused |
| 23 tool lockfile | Deterministic `lock()`, `changed`/`tool_missing`/`server_missing` drift, `unpinned` exclusion, version-agnostic keys, missing-lock `ConfigError` | Declared servers via `simulate_mcp()`, not a live listing; detects drift, does not control access; Provisional |
| 24 outbound A2A | `send()`/`stream()` SDK types, v1 Azure send/stream and v1/v0.3 token-rate/PII captures, PII generic with no echo, tracing-gate `ConfigError`, error-only `donkey.a2a.call` spans | Broader narrative evidence, not the showcase's v1 subset. Replayed captures; successful gateway send/SSE not live; Provisional; `GatewayAuthRequired` and quality attributes described, not replayed |
| 25 donkey scaffold | Real CLI on a temporary project: scan names the gap, `scaffold --dry-run` writes nothing, `--set` writes values and refuses secrets and credential URLs, a rerun adds nothing, a rejected value is `invalid` not `undeclared` and is never echoed | Static and offline. Readiness reads the committed file only and never claims live verification (doctor, preflight and `expose --dry-run` do) |

### Human-made `openai/` (`01`-`19`)

Stock client; governed call + `last_call`; `simulate()`; live refusals
(blocking), including regex-prompt-guard and Azure content-safety; budget;
host-owned OTel exporter vs zero-config OTLP; last_call + `ModelSubstituted`;
`@donkey.governed` / `@donkey.tool`; dead-origin `GatewayUnavailable`;
**streaming** (`last_call` usage on the terminal SSE event); **JWT / model-wallet**
(async-only); **`start_gateway()`**; **Bedrock Guardrails** live.
17 adds local escalation/custom classification with cleanup and no manufactured
success. 18 asserts dynamic provider-key placement beside consumer authentication,
credential stripping at an unchecked origin and omission in JWT wallet mode.
Its header name is customer-configured, not a universal gateway contract.

### Human-made per framework

**`langgraph/`** (`01`-`12`): stock vs governed `ChatOpenAI`, `simulate()` and
live refusals through a `create_agent` graph with `typed_refusals()`, run id
inside a tool, OTel, streaming, dead origin, `start_gateway()` and native approval
checkpoint resume/rejection in 10, `simulate_mcp()` typed MCP tool refusals in 11,
and the `donkey.lock` / `ToolLockDrift` round-trip in 12.
**`openai-agents/`** (`01`-`06`) adds serialized native `RunState` approval,
customer conformance plus task-dependent `on_llm_end` observations, and the 0.4.0
audit join (one run id in the log, the header and the span) in 06.
**`strands/`** (`01`-`05`) adds native interrupt approval/rejection and propagation
of a governed refusal after approval. **`adk/`** (`01`-`04`) adds native
confirmation/replay protection and streamed factory/hand-built callback
observations via `last_call_bridged`. These use real runners with scripted local
models/transports, not live model generation. Strands/ADK optional extras were
locally tested in Python 3.12, not the default Python 3.15 environment.
**`agent-framework/`** (`01`-`03`), **`crewai/`** and **`llamaindex/`**
(`01`-`02` each) retain basic governed call/refusal coverage.
**`anthropic/`** and **`gemini/`** (`01`-`02` each) cover native ingress Formats.
**`conformance/`** supplies a compact agent, ordinary pytest tests, both plugin
modes and an isolated `verify.py`, including server request counting/port cleanup.
**`a2a/`** adds the real blocking `Donkey.serve()` launcher and an isolated
subprocess verifier: card/tasks over loopback TCP, synthetic handler refusal and
recovery, correlation IDs, graceful SIGINT shutdown, facade return and closed
listener. This is locally verified, not live gateway/provider evidence. `02` is the
outbound `donkey.a2a` send/stream under `simulate_a2a()` with typed refusals.

`make coverage` runs the new core companions plus conformance/A2A verifiers;
`scripts/verify_sdk_coverage.py --frameworks` runs only Strands/ADK in a separate
Python 3.12 environment. Neither check changes live verification status.

---

## Still missing — create these

Separate missing demo coverage from missing live evidence. Local execution of
a shipped API does not verify the gateway or a framework's live round-trip.

### Both suites

| Gap | Claude-made | Human-made | Notes |
|---|---|---|---|
| **Streaming** | mentioned as live-verified, no act | **12** | `responses` stream through `donkey.openai()`, and `last_call` usage lands on the terminal SSE event. Mock streaming is truncated SSE — do not claim terminal usage against the simulator. |
| **`donkey mock --scenario` as a long-running CLI** | 04 *parses* specs and boots `start_gateway()` | **15** is the Python twin | Remaining gap is a second-pane `donkey mock --scenario pii_block:every=2` that a stock OpenAI client hits. |
| **Header injection-protection live** | 02/04 type it from docs; regex, Azure and Bedrock (15) **are** live | **13** regex + Azure, **16** Bedrock | Header-based Injection Protection is the last guardrail with no deployed proxy to capture. `simulate(PromptInjectionBlocked)` keeps the documented representative. |
| **Anthropic-native live call** | 15 constructs `donkey.anthropic.client()`; no live `/v1/messages` call | **`anthropic/01`** | Route is live-verified but needs a `Format=Anthropic` proxy — the DDK default proxies are `Format=OpenAI`. On SDK `develop`, `last_call.request_id` reads Anthropic's `request-id`. |
| **Live observation under task-spawning frameworks** | 09 shows LangGraph's task-local gap | `openai-agents/05` and `adk/04` assert local hook/bridge behavior | Agents post-run visibility depends on execution path; ADK caller stays unobserved. Live observation evidence is still missing; observation is not refusal bridging. |
| **Live JWT / model-wallet end-to-end** | 13 is config + headers + guards | **14** is the live async call | Needs an org IdP and a wallet-backed proxy. Do not pretend the mock is that. |

### Claude-made only

| Gap | Why |
|---|---|
| **Live loop for a second framework** | Only LangGraph (09) has a live narrative loop. New native companions run tools with scripted models offline; they do not fill this live-proof gap. |
| **Wire human-made into `make list`?** | Deliberately not. `run.py` only finds `demo.py`. If we ever want `make demo N=08` to be ambiguous, rename human-made scripts into `NN_name/demo.py` groups — that is a product choice, not a missing feature. |

### Human-made only

| Gap | Why |
|---|---|
| **Live runs of the optional framework scripts** | Strands, CrewAI, LlamaIndex, ADK LiteLLM, Agent Framework and Agents scripts have local stub/simulator/scripted-runner evidence, not a verified live script round-trip. ADK's separately live-verified `gemini()` adapter is not these LiteLLM scripts. |
| **Redaction / `--target mock`** | Out of scope for this suite by design. If a script is going on a recording, use claude-made. |
| **Rename files without spaces** | Convenience, not coverage. Keep the current convention until someone decides to break it. |

### SDK issues found while writing the framework folders

| Issue | Evidence | Workaround in the scripts |
|---|---|---|
| `donkey.strands.model()` / `connection_kwargs()` break on the 2nd model call | Strands (1.57) does `async with openai.AsyncOpenAI(**client_args)` per request; closing it closes the shared `http_client` → `RuntimeError: client has been closed` | `OpenAIModel(client=donkey.openai(), model_id=…)` — Strands leaves an injected client open |

### Evidence still missing

| Gap | Exact boundary |
|---|---|
| Connected-app Exchange publication | 16 exercises scan/dry-run only. User-session captures do not verify connected-app authentication, remote digest lookup or `unchanged` outcomes. Agent publication is skipped. |
| Approval durability and service integration | Base pending calls are process-global memory. LangGraph uses `MemorySaver`; no process-restart durability test, authenticated approver service, queue/UI or gateway step-up is demonstrated. Native LangGraph pauses have no DDK expiry. |
| A2A streaming and exposure | 21 covers official app behavior in an ASGI lifespan; human-made `a2a/verify.py` locally verifies the blocking `Donkey.serve()` launcher over TCP and graceful shutdown. Card advertises no streaming; narrative shutdown warnings remain visible. Gateway exposure (`donkey expose`) is not demonstrated; local TCP checks do not verify live gateway enforcement. Outbound (24) is replayed captures only: no successful gateway send/SSE. |
| Attribution ingestion and remote shutdown/export failure | 06 proves isolated local scopes and flush ownership with loopback OTLP. Business-group header is unverified; no gateway authorization/ingestion or remote collector failure benchmark is established. |
| CrowdStrike live verdict/outage | 15 uses policy-source-derived shapes. Model Armor, Azure and Bedrock captures do not establish a CrowdStrike round-trip. |
| Dynamic provider-key live route | OpenAI 18 asserts local origin/auth placement only. Its customer-chosen header must match the route's Dynamic-key expression; no universal header or live route verification is claimed. |
| Kill control plane | 18 consumes the simulated kill decision; no live kill issuance, control-plane operation or arbitrary HTTP blocking is demonstrated. |

### SDK 0.2.1 Coverage

These used to be listed as blocked. The SDK now ships them (SDK `develop`,
Phase 2.1, `MIGRATION.md` §0.2.1). Some now have runnable narratives; others
remain descriptive showcase cards. The status column gives the SDK docs'
verification status, not the demos'.

| SDK surface | SDK status | Demo coverage |
|---|---|---|
| Exchange discovery + governed MCP binding | live | Filter (12) and descriptor fidelity (20) are local; a discover → bind story is still missing |
| `donkey.simulate_mcp()`, typed MCP policy refusals on bindings | offline-verified | **22**: PII both phases and access denial typed; schema/poisoning stay generic. Runnable/recorded showcase `mcp-refusals` executes Global Access only, not narrative 22's additional ABAC case; `simulate-mcp` is descriptive. Whole-server shared bridge is conditional on raised structured errors; never error-text matching. |
| `await donkey.tools.lock()`, `discover(locked=True)`, `ToolLockDrift` | offline-verified, provisional | **23** plus runnable/recorded showcase `tool-lockfile`: unchanged/changed/removed/missing/unpinned catalogs. Missing-lock `ConfigError` is broader narrative coverage. Detects drift, not authorization. |
| Outbound A2A (`donkey.a2a`), `simulate_a2a()`, `GatewayAuthChallenge`, quality annotations | offline-verified, provisional facade/simulation | **24**: official SDK baselines, v1 Azure and v1/v0.3 rate/PII captures, tracing gate and spans. Runnable/recorded showcase `a2a-outbound` executes v1 synthetic send/stream, Azure-send, rate-stream and PII-send only. Simulation, auth challenge and quality cards are descriptive. No successful gateway send/SSE proof. |
| `donkey expose` / `donkey preflight` (path positional, `--service`) | live 2026-10-28 | Showcase card only; 16 is scan/publish, not exposure |
| `donkey dev` replaying A2A-instance refusals | offline | Accurate showcase description: default v1 send/stream PII, Azure and rate captures; legacy PII/rate send only. Legacy injection startup and scenario-enabled streaming are refused locally, not gateway evidence. A runnable CLI act is still missing. |
| `ModelNotRoutable` (missing-model 400) | live (missing-model 400 newly typed, #1547) | **Shipped**: 02 act 1/2 and human-made `openai/19` |
| Native Anthropic/Gemini routes in `donkey mock` | offline | **Shipped**: `anthropic/01` and `gemini/01` documented against `donkey mock` |
| Exchange `llm` asset + `llm-metadata`, `resolve_agent()` on `a2a_v1` | live (`a2a_v1` unit-tested) | **Shipped**: showcase card "Registry: A2A agents & LLM assets" |
| MCP Tool Mapping / Progressive Disclosure / Payload Optimization | live, capture-only | **Shipped**: showcase card "Gateway-visible MCP catalogs" (descriptive; no local story) |


### SDK 0.4.0 Coverage

SDK `v0.4.0` (Phase 4, "Enterprise readiness", tagged 2026-12-03) was the pin
on `main` until the 0.5.0 promotion (see below). The status column gives the SDK
docs' verification status, not the demos'. The 0.4.0 rows below are the epic's
coverage map (#136); rows marked *roadmap only* are descriptive and have no
narrative demo.

| SDK surface | SDK status | Demo coverage |
|---|---|---|
| OTLP log records of DDK decisions (`telemetry_logs`, `donkey.call` records) | offline-verified, opt-in | **26**: off by default, allowed INFO and refused WARN records join their span, no prompt text on the wire. Backend ingestion not verified. |
| Refusal → OWASP LLM Top 10 category (`PolicyViolation.owasp`, `donkey.policy.owasp`) | offline-verified | **02** act 6: LLM01/02/05/10 mapping; `None` where no category fits; custom policies set their own |
| Air-gapped operation, `donkey doctor --offline` | offline-verified | **14** act 4: `doctor --offline` lists every endpoint with its origin and makes no socket call (guarded); the claim is "no network in this process", not "air-gapped deployment" |
| Audit evidence: run id → span → gateway record (`donkey.correlation_id`, `X-Correlation-Id`) | offline-verified | **27**: one run id in the log line, the spans (`donkey.correlation_id`, `donkey.cost.enduser.id`, OWASP) and the received `X-Correlation-Id`; the gateway's own storage of that header is not verified. Human-made `openai-agents/06` is the straight-line companion. The SDK supplies evidence, not compliance |
| Served-agent hardening: `ListTasks` needs a verified caller (-32004); listener 400/403/415/413 | offline-verified | **21** step 2 (-32004, 415 through ASGI); `human-made/a2a/verify.py` over TCP (-32004, 400, 403, 415, 413) |
| Locked `ToolSet` refuses whole-server bindings on adk, strands, openai_agents, agent_framework, crewai (`ConfigError`) | offline-verified | **23** act 4: each installed whole-server binding raises `ConfigError` at bind time; `human-made/langgraph/12` comment |
| Approval resume bound to the requester (`AuthError`, ADR 0038) | offline-verified | **19** step 5 and `human-made/langgraph/10`: a resume under another user's token is `AuthError`, tool not run |
| `deny` matching case, Unicode and lookalikes; `allow` exact | offline-verified | **12** act 4: `deny=["delete_*"]` drops case, Cyrillic and zero-width lookalikes; a private-use name is dropped with a warning; `allow` exact |
| Residency assertion (#1948) | UNSUPPORTED | *Roadmap only.* Descriptive showcase card; not demonstrated |
| mTLS at ingress (#607) | UNVERIFIED | *Roadmap only.* Descriptive showcase card; not demonstrated |
| `donkey status` removed (#1962), `run(id=)` pattern (#2005), header-origin gating (#2021), config and token limits (#2020), bounded MCP reads (#2011), latency budget (#1906), API stability tiers (#1905) | per SDK 0.4.0 notes | *Roadmap only.* Boundary rows, not narrative demos |
| ADK and Strands conformance adapters | conformance-tested | `human-made/adk` 01-04, `human-made/strands` 01-05; demo 08 |

### SDK 0.5.0 Coverage

SDK `v0.5.0` (tagged 2026-12-09) is pinned by `main` (`==0.5.0`, promoted by PR
#144). `develop` tracks SDK `develop` (`@develop`). **0.5.0 has no breaking
changes**: `MIGRATION.md` has no 0.5.0 section, and no existing demo needed a
change to keep running. The epic is #153. The status column gives the SDK docs'
verification status, not the demos'; rows marked *descriptive* have no narrative
demo.

| SDK surface | SDK status | Demo coverage |
|---|---|---|
| Agent Framework promoted to a conformance-tested adapter (#2139); refusal path `policy_middleware()` | conformance-tested | **08** act 4 and `human-made/agent-framework/04` (offline: `simulate(PIIDetected)` through a real `Agent`, typed refusal with `.framework_error`); `01`-`03` live and local |
| Anthropic SDK promoted (#2140); refusal path `classify(err.response)` | conformance-tested | `human-made/anthropic/02` (offline, four refusal types) and `01` live or `donkey mock` |
| LlamaIndex promoted (#2141); refusal path `typed_refusals()` | conformance-tested | `human-made/llamaindex/03` (offline: `simulate(PIIDetected)` around `OpenAILike.acomplete`); `01`-`02` live |
| CrewAI evaluated and not promoted (#2138, recorded in #2142); upstream gap #2143; known-incompatible in the SDK framework table (#2152) | stays at `connection_kwargs()` | **08** act 5 and `human-made/crewai/README.md` state the reason (`crewai==1.15.50`). Not a gap a demo can close |
| Log records outside a span ship at the OTel 1.24 floor (#2154) | offline-verified (the bug is in the 1.24 floor branch only) | **26** act 5: a rejected approval emits one `donkey.approval.rejected` WARN record with no trace or span id and the run's correlation id. Passes on any OTel; it only exercises the fixed path on 1.24. Checked in a throwaway venv with `opentelemetry-sdk==1.24.0`: SDK 0.4.2 ships no record (act 5 fails with an empty record list), SDK 0.5.0 passes |
| ADK types a refusal from the tag via `typed_refusals().resolve(error)` (#2155) | live-verified (02), offline (05) | `human-made/adk/02` (live) and `05` (offline). With the LiteLLM tested here the old cause-chain walk also types the simulated refusal, so 05 shows the callback typing it, not the tag beating the chain |
| Docs, CI and release plumbing (#2145, #2153, #2159, #2163) | per SDK 0.5.0 notes | *Descriptive.* No demo |
| Seven deep adapters, one at `connection_kwargs()` | conformance-tested | Showcase cards for each adapter and the "Conformance tier" card; `README.md` support table |

### Release promotion (after each PyPI release)

Branch rule: `main` pins the released `==X.Y.Z`; `develop` pins SDK `@develop`.
`main` and `develop` of demos and acceptance track SDK `main` and `develop`
respectively. The main-only repos (ai-config, provisioning, metrics) track SDK
`develop`.

1. Cut `release/<ver>` from `develop` in this repo, re-pin `[llm,...]==<ver>`
   in `pyproject.toml`, and rerun `scripts/check_sdk_alignment.py --branch main`.
2. Verify against the PyPI wheel in a separate Python 3.12 venv, not `.venv`
   (Strands and ADK need 3.12): `make offline PY=<venv>/bin/python` and
   `make coverage PY=<venv>/bin/python` with that venv's `bin` first on `PATH`
   (the CLI demos need `donkey` on `PATH`). Add `langchain-mcp-adapters` to
   that venv for `coverage`.
3. Merge to `main`. Demos and acceptance get the same promotion, in that order.

Verified for 0.4.0 on 2026-12-04 against PyPI `donkey-kit==0.4.0`: offline demos
all complete; `coverage` passes. The `Deploy showcase` workflow runs on pushes to
`develop` too, but the `github-pages` environment allows deployments from `main`
only, so the `develop` deploy job is rejected before any step runs (runs
47286147850 and 46923967609). `/next/` is therefore not refreshed from `develop`
until that environment's branch policy also allows `develop`.

Verified for 0.5.0 on 2026-12-09 against PyPI `donkey-kit==0.5.0` in a Python 3.12
venv: `make offline`, `make coverage`, `coverage --frameworks`, `make check-showcase`,
`make check-sdk` and `ruff check .` all exit 0. `main` pins `==0.5.0` (PR #144) and
`develop` was realigned to it (PR #145).

---

## Do not create yet — blocked on the SDK

Do not confuse these remaining blocked/unimplemented surfaces with the shipped
static scan, local approvals or local A2A app now demonstrated above.

| SDK surface | Phase | Demo implication |
|---|---|---|
| `discover(domain=...)` | blocked | Exchange has no domain filter; the SDK raises `NotImplementedError` |
| End-to-end on-behalf-of exchange | evidence gap | `as_user()` header forwarding is shipped/live-verified; no runnable end-to-end OBO token-exchange demo |
| Platform approval service / gateway step-up | not demonstrated | Local `@donkey.tool(approval=..., risk=...)` and native advisory gates are covered; no platform service is implied |
| Policy handshake / in-force policy set | Phase 3 | No "read policies before calling" demo |
| TypeScript port | Phase 5 | This repo is Python |

When any of those ship in the SDK, add **claude-made first** if it needs a
story (taxonomy, honesty, redaction), then a **human-made** straight-line
script in the matching framework folder.

---

## How to add the next demo

**Claude-made.** Copy an existing `NN_name/` directory. Keep the harness
(`preflight.cli`, `narrate`, `redact`). Prefer `--target mock`. Update the
table in README.md, a section in PRESENTING.md, and this file.

**Human-made.** Add `demos/human-made/<framework>/NN - short-name.py`. No
helpers unless the SDK API requires a `def` (decorators). Quote paths with
spaces. Do not add a `make` target unless the suite is being brought under
`run.py` on purpose. Update the table in README.md and this file.

Never vendor live captures (`**/_fixtures/`, `*.headers.txt`, `*.body.json`
are git-ignored). Load fixtures from `donkey_kit.simulator.fixtures`.
