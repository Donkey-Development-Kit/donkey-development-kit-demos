# 26 — OTLP log records of what DDK decided

**Claim:** spans say what a call did; if your pipeline is built on logs (a SIEM,
a log index with its own retention), SDK 0.4.0 can also send what DDK decided
as OTLP log records. It is off by default, it carries no prompt or completion
text, and each record joins the span of its own call.

```bash
make demo N=26
```

**Needs:** `[llm,local,otel]`. Offline — model responses are `MockTransport`; the
OTLP receiver is a real loopback port, so no external collector is contacted.

**Four acts.**

1. An OTLP endpoint alone sends no records: spans export, and nothing is
   posted to `/v1/logs`.
2. With `telemetry_logs` on, an allowed call is one `INFO` `donkey.call` record
   and a refused call is one `WARN` record (`403`, `pii_detected`), both under
   the run id.
3. Each record carries the trace id and span id of its own `donkey.llm.chat`
   span, so a backend that links the two can join them.
4. With `telemetry_capture_content` on, the prompt text and an email address
   still never reach the log payload: that setting applies to spans only.

**Point at:** this is an SDK behavior check against a local receiver. It does not
say any backend ingests OTLP log records, and that includes Anypoint Monitoring.
Approval and retry records exist (`donkey.approval.<outcome>`,
`donkey.call.retry`) but are not exercised here; demo 19 covers the approval flow.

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
make demo N=26
python run.py 26                           # same thing without make
```

**3. What you should see:**

1. `spans received 1`, `log requests received 0`.
2. Two `donkey.call` records: `sev=9 model call allowed (200)` and `sev=13 model call refused (403)`.
3. A PASS line saying both records match a span by trace id and span id.
4. `prompt marker on the wire False` and `email on the wire False`.

**4. If something goes wrong:**

- `Missing prerequisites` — the demo names the module and the `pip install` line; it exits 0 without running anything.
- Run it in a fresh process. The log provider is built once per process, so a script that has already built one with logs on will not show act 1.
- `The demo raised` — re-run with `DEMO_TRACEBACK=1` for the full, still-masked traceback.
- Presenting? `DEMO_PAUSE=1` waits for Enter between acts. Leave `DEMO_REDACT` unset (masking on) when recording.

SDK docs: [Telemetry, OpenTelemetry log records](https://docs.donkey-kit.dev/telemetry#opentelemetry-log-records).
See [PRESENTING.md](../../../PRESENTING.md#26--otlp-log-records).
