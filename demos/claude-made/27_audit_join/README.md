# 27 — Audit join: run id to log, span and gateway header

**Claim:** an auditor asks what happened to one answer. The run id is the join
key. DDK writes it to three places a reviewer can read: your log line, the
`donkey.llm.chat` span, and the `X-Correlation-Id` header the gateway receives.
This demo follows one run through all three.

```bash
make demo N=27
```

**Needs:** `[llm,local,otel]`. Offline — model responses come from a loopback
stub this script runs on a real port. No Omni Gateway, no credentials.

**Four steps.**

1. The application's log line carries the run id and the user.
2. The `donkey.llm.chat` spans carry the same run id and the end user. The
   refused call's span names its policy (`pii_detected`) and its OWASP category
   (`LLM02`).
3. The stub receives `X-Correlation-Id` equal to the run id, and echoes it back
   on the response.
4. Neither the span nor the log line carries the prompt text, even though the
   prompt is sent.

**Point at:** the stub is not the Omni Gateway. Whether a real gateway stores the
run id in its own logs, and where to search for it, is **not** shown here. That
is the step an auditor cannot close from DDK alone. Retention and region belong
to your telemetry backend and your gateway. DDK supplies evidence; it does not
make anyone compliant. The SDK's [audit evidence](../../../../donkey-development-kit/website/content/audit-evidence.mdx)
page works the same join with the same limits.

## How to run

**Offline.** No gateway, no simulator, no credentials. `--target` is ignored.

**1. Set up once** (from the repo root):

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e .
python -m pip install -e "../donkey-development-kit/python[llm,local,otel]"
make doctor                    # what is installed; prints no secrets
```

**2. Run it:**

```bash
make demo N=27
python run.py 27                           # same thing without make
```

**3. What you should see:**

1. `log line replied run=hr-bot-slack-C0123-1732000000.000100 user=user-4821`.
2. `allowed span decision allow` and `refused span type / owasp pii_detected / LLM02`.
3. `stub received X-Correlation-Id hr-bot-slack-C0123-1732000000.000100` and `stub requests received 1`.
4. `prompt marker in spans or log line False`.

**4. If something goes wrong:**

- `a tracer provider is already set` — run it in a fresh process; the script installs its own in-memory exporter.
- `Missing prerequisites` — the demo names the module and the `pip install` line; it exits 0 without running anything.
- `The demo raised` — re-run with `DEMO_TRACEBACK=1` for the full, still-masked traceback.
- Presenting? `DEMO_PAUSE=1` waits for Enter between steps. Leave `DEMO_REDACT` unset (masking on) when recording.

Straight-line companion: [`human-made/openai-agents/06 - audit-join.py`](../../human-made/openai-agents/06%20-%20audit-join.py)
(one Agents SDK turn, the same three-way join).

SDK docs: [Audit evidence](https://docs.donkey-kit.dev/audit-evidence).
See [PRESENTING.md](../../../PRESENTING.md#27--audit-join).
