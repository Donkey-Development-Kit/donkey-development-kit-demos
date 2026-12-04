# 02 — typed refusals

**Claim:** governance outcomes should be something you branch on, not something
you parse. The discriminator is deliberately not the status code — a PII block
is a 403 but is not an auth failure, and an injection block is identified by a
header.

```bash
make demo N=02
```

**Needs:** nothing at all. No gateway, no simulator, no credentials.

**Where the fixtures come from:** the installed SDK
(`donkey_kit.simulator.fixtures`), not copies in this repo. Those are the same
bytes `classify()` is unit-tested against and the same bytes `donkey mock`
serves, so a drifted capture fails this demo and the SDK's tests together. It
also keeps live captures — which carry real Anypoint instance and organisation
identifiers — out of this repository entirely.

**Point at:** `content-safety` classifying as `ContentSafetyBlocked` (Azure,
live-verified) and `regex-prompt-guard` as `PromptInjectionBlocked` with
`policy="regex-prompt-guard"` (also live). Bedrock Guardrails is live too — same
reject-header family as Azure, walked in [demo 15](../15_provider_passthrough/).
Header-based `injection-protection` is the one shape still typed from the
documented wire format, pending a live capture. Then point at
`content-moderation` still classifying as a generic `PolicyViolation`. That
leftover 4xx has never been captured from a real gateway, so it is left unnamed
rather than given a class that implies more certainty than exists.
`ModelSubstituted` is not in the table: it is not a gateway refusal and
`classify()` never produces it — see [demo 10](../10_last_call/).
`GatewayUnavailable` is the other type `classify()` cannot produce: there is
no HTTP response. Act 5 points a governed client at a closed local port so
you see the typed error, not a raw `httpx.ConnectError`. It is deliberately
not a `PolicyViolation` — nothing was refused, because nothing arrived.
`AuthError` names two credential planes: the data-plane default
(`DONKEY_LLM_PROXY_*`) versus `connected_app_remediation` for Anypoint
control-plane token fetch. JWT classify types are not shipped — demo 13.

**OWASP category (SDK 0.4.0).** Act 6 prints `.owasp` for each captured shape:
`injection-protection` and `regex-prompt-guard` are `LLM01`, `pii-detected` is
`LLM02`, `content-safety` is `LLM05` and `token-rate-limit` is `LLM10`. The
unnamed `content-moderation` 4xx and the `AuthError` are `None`, not guessed. A
custom `PolicyViolation` subclass is `None` until it sets its own
`owasp = "LLM02"`. The gateway detects; DDK only types and labels, and a
category means the policy is a control for that risk, not that the risk is
covered. The span carries the same value as `donkey.policy.owasp`, which
[demo 26](../26_otlp_log_records/) asserts.

## How to run

**Offline.** No gateway, no simulator, no credentials. `--target` is ignored.

**1. Set up once** (from the repo root):

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e .
python -m pip install -e "../donkey-development-kit/python[llm]"   # or: python -m pip install -e ".[sdk]"
make doctor                    # what is installed; prints no secrets
```

**2. Run it:**

```bash
make demo N=02
python run.py 02                           # same thing without make
```

**3. What you should see:**

1. `Eleven captured responses through classify()` — one row per fixture: status, discriminator, exception type, key fields. The two `model-*` 400s are `ModelNotRoutable` (SDK 0.2.1 types the missing-model variant too).
2. `Why the hierarchy is shaped this way` and `What that looks like in your agent` — the `except` ladder, run for real: an inner `try` bridges `openai.*` errors to typed ones, each simulated refusal lands in its own handler, and a final `PASS` shows the flat sibling-`except` version lets `PIIDetected` escape. Two checks show that `ModelNotRoutable` is neither a refusal nor an upstream error, and that a PII block keeps the echoed value out of the exception text.
3. `What is typed from docs, and what is still unnamed` — header injection-protection and the unnamed `content-moderation` 4xx.
4. `AuthError names two credential planes` — data-plane vs control-plane remediation.
5. A governed client aimed at a closed port raising `GatewayUnavailable`, not `httpx.ConnectError`.
6. `Each refusal names its OWASP LLM Top 10 category` — `.owasp` per shape, `None` where no category fits, and a custom policy that sets its own.

**4. If something goes wrong:**

- `Missing prerequisites` — the demo names the module and the `pip install` line; it exits 0 without running anything.
- `The demo raised` — re-run with `DEMO_TRACEBACK=1` for the full, still-masked traceback.
- Presenting? `DEMO_PAUSE=1` waits for Enter between acts. Leave `DEMO_REDACT` unset (masking on) when recording.

Build guide: `BG §1.2`. See [PRESENTING.md](../../../PRESENTING.md#02--typed-refusals).
