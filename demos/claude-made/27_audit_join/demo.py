"""Demo 27 - Audit join: run id -> log line -> DDK span -> gateway-side header.

An auditor asks what happened to one answer. The run id is the join key. This
demo follows it through the three records DDK can write: the application's log
line, the `donkey.llm.chat` span, and the `X-Correlation-Id` the gateway receives.

The gateway here is a loopback stub this script runs on a real port. It records
the raw header it receives, because the simulator's own spy redacts correlation
headers. The stub is not the Omni Gateway, so whether a real gateway stores the
run id, and where, is not shown here. That step stays with the gateway owner.

    python demos/claude-made/27_audit_join/demo.py
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from _harness import narrate as say
from _harness import preflight

_RUN_ID = "hr-bot-slack-C0123-1732000000.000100"
_USER = "user-4821"
_MARKER = "PROMPT-TEXT-MARKER-not-a-real-secret"


class _ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


async def _main() -> None:
    from donkey_kit import Donkey, PIIDetected
    from donkey_kit.core.config import DonkeyConfig
    from donkey_kit.core.telemetry import current_correlation_id
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    for name in tuple(os.environ):
        if name.startswith(("OTEL_", "DONKEY_")):
            del os.environ[name]
    os.environ["NO_PROXY"] = "127.0.0.1,localhost"

    if not isinstance(trace.get_tracer_provider(), trace.ProxyTracerProvider):
        raise SystemExit(
            "a tracer provider is already set; run this script in a fresh process"
        )
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    gateway_seen: list[dict[str, str]] = []

    class Stub(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            gateway_seen.append({k.lower(): v for k, v in self.headers.items()})
            run_id = self.headers.get("X-Correlation-Id", "")
            body = b'{"model":"served-model","choices":[],"usage":{"input_tokens":12,"output_tokens":3}}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("x-correlation-id", run_id)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    stub = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    thread = threading.Thread(target=stub.serve_forever, daemon=True)
    thread.start()
    log_handler = _ListHandler()
    logging.getLogger("demo.audit").addHandler(log_handler)
    logging.getLogger("demo.audit").setLevel(logging.INFO)
    log = logging.getLogger("demo.audit")

    config = DonkeyConfig(
        llm_proxy_url=f"http://127.0.0.1:{stub.server_port}/",
        llm_proxy_client_id="demo-client-not-a-real-credential",
        llm_proxy_client_secret="demo-client-secret-not-a-real-credential",
    )
    url = f"http://127.0.0.1:{stub.server_port}/chat/completions"
    body = {
        "model": "local-model",
        "messages": [{"role": "user", "content": f"{_MARKER} summarise my leave balance"}],
    }

    try:
        say.note(
            "The gateway is a loopback stub this script runs. It records the raw "
            "X-Correlation-Id it receives. It is not the Omni Gateway."
        )

        say.step(1, "Bind the run id to the thing an auditor will ask about")
        say.code(
            """
            async with donkey.run(id=f"slack-{channel}-{ts}", enduser_id=user):
                answer = await hr_agent.run(text)
                log.info("replied run=%s user=%s", current_correlation_id(), user)
            """
        )
        async with Donkey(config) as donkey:
            client = donkey.http_client()
            async with donkey.run(id=_RUN_ID, enduser_id=_USER):
                response = await client.post(url, json=body)
                log.info(
                    "replied run=%s user=%s",
                    current_correlation_id(),
                    _USER,
                )
                assert response.status_code == 200, response.status_code
                with donkey.simulate(PIIDetected):
                    refused = await client.post(url, json=body)
                assert refused.status_code == 403, refused.status_code
                log.info("refused run=%s user=%s", current_correlation_id(), _USER)
            assert await asyncio.to_thread(donkey.flush_telemetry, timeout_s=2.0)

        say.field("log line", log_handler.lines[0], raw=True)
        assert _RUN_ID in log_handler.lines[0]
        say.ok("The application's log line carries the run id and the user")
        say.pause()

        say.step(2, "The DDK span carries the same run id, the decision and the category")
        calls = [s for s in exporter.get_finished_spans() if s.name == "donkey.llm.chat"]
        assert len(calls) == 2, len(calls)
        by_decision = {s.attributes["donkey.policy.decision"]: s for s in calls}
        allowed, refused_span = by_decision["allow"], by_decision["refuse"]
        for span in calls:
            assert span.attributes["donkey.correlation_id"] == _RUN_ID
            assert span.attributes["donkey.cost.enduser.id"] == _USER
        assert refused_span.attributes["donkey.policy.type"] == "pii_detected"
        assert refused_span.attributes["donkey.policy.owasp"] == "LLM02"
        say.field(
            "allowed span decision", allowed.attributes["donkey.policy.decision"], raw=True
        )
        say.field(
            "refused span type / owasp",
            f"{refused_span.attributes['donkey.policy.type']} / "
            f"{refused_span.attributes['donkey.policy.owasp']}",
            raw=True,
        )
        say.ok("Both spans carry the run id and the end user; the refusal names its policy")
        say.pause()

        say.step(3, "The gateway-side header carries the same run id")
        assert gateway_seen, "the stub received no request"
        received = gateway_seen[0].get("x-correlation-id")
        assert received == _RUN_ID, received
        say.field("stub received X-Correlation-Id", received, raw=True)
        say.field("stub requests received", len(gateway_seen), raw=True)
        assert response.headers.get("x-correlation-id") == _RUN_ID
        say.ok("The header the gateway received equals the run id; the stub echoed it back")
        say.note(
            "The refused call never reached the stub: the PII refusal is raised "
            "before the request leaves the process."
        )
        say.pause()

        say.step(4, "Prompt text stays out of the join")
        span_text = repr([dict(s.attributes) for s in calls])
        leaked = _MARKER in span_text or _MARKER in " ".join(log_handler.lines)
        say.field("prompt marker in spans or log line", leaked, raw=True)
        assert not leaked, "prompt text reached a span or the log line"
        say.ok("Neither the span nor the log line carries the prompt text")
    finally:
        stub.shutdown()
        stub.server_close()
        thread.join(timeout=2)
        logging.getLogger("demo.audit").removeHandler(log_handler)

    print()
    say.section("DDK supplies evidence. It does not make anyone compliant.")
    say.bullet(
        "Whether the real Omni Gateway keeps X-Correlation-Id in its own logs, and where "
        "to search for it, is not confirmed by this run. Check your deployment."
    )
    say.bullet(
        "A span exists only for a call DDK made. A call outside a DDK client leaves no "
        "record here."
    )
    say.bullet(
        "Retention and region belong to your telemetry backend and your gateway, not "
        "to the SDK. See air-gapped and audit-evidence in the SDK docs."
    )


def main() -> None:
    """Run the four steps in an isolated process with local-only dependencies."""
    asyncio.run(_main())


if __name__ == "__main__":
    preflight.cli(
        main,
        title="Demo 27 - Audit join: run id to log, span and gateway header",
        subtitle="One run id, three records, and the limits of each.",
        target="offline",
        extras=("opentelemetry.sdk",),
    )
