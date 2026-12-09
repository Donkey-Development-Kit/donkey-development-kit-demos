"""Demo 26 - OTLP log records of what DDK decided (SDK 0.4.0, #1953).

Spans say what a call did. Some pipelines are built on logs (a SIEM, a log index with
its own retention), so 0.4.0 can also send what DDK decided as OTLP log records. It is
off by default, it carries no prompt or completion text, and a record joins its span.

SDK 0.5.0 also ships a record that has no span (act 5), which broke at the OpenTelemetry
1.24 floor (#2154).

Run this script in a fresh process. No config files or credentials are read. The OTLP
receiver binds a real loopback port; model responses use MockTransport. This verifies
SDK behavior, not a deployed collector, and not that any backend ingests OTLP logs.

    python demos/claude-made/26_otlp_log_records/demo.py
"""

from __future__ import annotations

import asyncio
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version

import httpx
from donkey_kit import ApprovalRequired, Donkey, PIIDetected
from donkey_kit._testing import http_clients, swap_transport
from donkey_kit.core.config import DonkeyConfig

from _harness import narrate as say
from _harness import preflight

_MARKER = "PROMPT-TEXT-MARKER-not-a-real-secret"
_EMAIL = "someone@example.invalid"
_INFO, _WARN = 9, 13  # OTLP SeverityNumber
_OTEL_FLOOR = "1.24"  # the oldest opentelemetry-sdk the [otel] extra allows


def _value(any_value) -> object:
    kind = any_value.WhichOneof("value")
    return getattr(any_value, kind) if kind else None


def _attrs(attributes) -> dict[str, object]:
    return {a.key: _value(a.value) for a in attributes}


async def _main() -> None:
    from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import (
        ExportLogsServiceRequest,
    )
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )

    # Do not inherit collector credentials, endpoints or switches from the caller.
    for name in tuple(os.environ):
        if name.startswith(("OTEL_", "DONKEY_")):
            del os.environ[name]

    spans: list = []
    records: list = []
    log_posts: list[bytes] = []

    class Collector(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            if self.path == "/v1/traces":
                payload = ExportTraceServiceRequest()
                payload.ParseFromString(body)
                spans.extend(
                    s
                    for r in payload.resource_spans
                    for scope in r.scope_spans
                    for s in scope.spans
                )
            elif self.path == "/v1/logs":
                payload = ExportLogsServiceRequest()
                payload.ParseFromString(body)
                log_posts.append(body)
                records.extend(
                    rec
                    for r in payload.resource_logs
                    for scope in r.scope_logs
                    for rec in scope.log_records
                )
            self.send_response(200)
            self.send_header("Content-Type", "application/x-protobuf")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_args):
            pass

    collector = ThreadingHTTPServer(("127.0.0.1", 0), Collector)
    thread = threading.Thread(target=collector.serve_forever, daemon=True)
    thread.start()
    os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = f"http://127.0.0.1:{collector.server_port}"
    os.environ["OTEL_EXPORTER_OTLP_PROTOCOL"] = "http/protobuf"
    os.environ["OTEL_EXPORTER_OTLP_TIMEOUT"] = "1"
    os.environ["OTEL_BSP_SCHEDULE_DELAY"] = "60000"
    os.environ["OTEL_BLRP_SCHEDULE_DELAY"] = "60000"
    os.environ["NO_PROXY"] = "127.0.0.1,localhost"
    say.note(
        "Model responses are mocked. Only the OTLP receiver uses a real loopback port; "
        "no external collector is contacted."
    )

    def config(**kw) -> DonkeyConfig:
        return DonkeyConfig(
            llm_proxy_url="https://model.example.invalid/",
            llm_proxy_client_id="demo-client-not-a-real-credential",
            llm_proxy_client_secret="demo-client-secret-not-a-real-credential",
            **kw,
        )

    async def model(_request):
        await asyncio.sleep(0)
        return httpx.Response(
            200,
            json={
                "model": "served-model",
                "choices": [],
                "usage": {"input_tokens": 12, "output_tokens": 3},
            },
        )

    body = {
        "model": "local-model",
        "messages": [{"role": "user", "content": f"{_MARKER} {_EMAIL}"}],
    }
    url = "https://model.example.invalid/chat/completions"

    try:
        say.step(1, "Off by default: an endpoint alone sends no log records")
        say.code(
            """
            export OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318
            # DONKEY_TELEMETRY_LOGS is not set
            """
        )
        async with Donkey(config()) as donkey:
            for http in http_clients(donkey):
                swap_transport(http, httpx.MockTransport(model))
            await donkey.http_client().post(url, json=body)
            assert await asyncio.to_thread(donkey.flush_telemetry, timeout_s=2.0)
        say.field("spans received", len(spans), raw=True)
        say.field("log requests received", len(log_posts), raw=True)
        assert spans, "spans still export with the logs switch off"
        assert not log_posts and not records
        say.ok("Spans exported; no logs provider was built and nothing posted to /v1/logs")
        say.pause()

        say.step(2, "Switch on: one record per call, allowed or refused")
        say.code(
            """
            export DONKEY_TELEMETRY_LOGS=true      # or telemetry_logs = true
            # DonkeyConfig(telemetry_logs=True, telemetry_capture_content=True)
            """
        )
        spans.clear()
        # Content capture is on for spans on purpose: the records must still carry none.
        async with Donkey(
            config(telemetry_logs=True, telemetry_capture_content=True)
        ) as donkey:
            for http in http_clients(donkey):
                swap_transport(http, httpx.MockTransport(model))
            client = donkey.http_client()
            async with donkey.run(id="log-demo-run"):
                await client.post(url, json=body)
                with donkey.simulate(PIIDetected):
                    refused = await client.post(url, json=body)
                assert refused.status_code == 403
            assert await asyncio.to_thread(donkey.flush_telemetry, timeout_s=3.0)

        assert len(records) == 2, len(records)
        parsed = [(r, _attrs(r.attributes)) for r in records]
        for rec, attrs in parsed:
            say.field(
                f"{attrs['event.name']} sev={rec.severity_number}",
                rec.body.string_value,
                raw=True,
            )
        allowed, refusal = parsed
        assert {a["event.name"] for _, a in parsed} == {"donkey.call"}
        assert allowed[0].severity_number == _INFO
        assert refusal[0].severity_number == _WARN
        assert refusal[0].body.string_value == "model call refused (403)"
        assert allowed[1]["donkey.policy.decision"] == "allow"
        assert refusal[1]["donkey.policy.decision"] == "refuse"
        assert refusal[1]["donkey.policy.type"] == "pii_detected"
        assert refusal[1]["http.response.status_code"] == 403
        assert {a["donkey.correlation_id"] for _, a in parsed} == {"log-demo-run"}
        say.ok("Allowed call is INFO; refused call is WARN, 403, pii_detected")
        say.note(
            "The attributes reuse the span's names, so a query written for spans "
            "works on records. donkey.correlation_id is the run id."
        )
        say.pause()

        say.step(3, "A record joins its span by trace id and span id")
        call_spans = {
            (s.trace_id, s.span_id): _attrs(s.attributes)
            for s in spans
            if s.name == "donkey.llm.chat"
        }
        assert len(call_spans) == 2, len(call_spans)
        for rec, attrs in parsed:
            key = (rec.trace_id, rec.span_id)
            assert key in call_spans, "record has no matching span"
            assert (
                call_spans[key]["donkey.policy.decision"] == attrs["donkey.policy.decision"]
            )
        refused_span = call_spans[(refusal[0].trace_id, refusal[0].span_id)]
        assert refused_span["donkey.policy.owasp"] == "LLM02"
        say.field("span donkey.policy.owasp", refused_span["donkey.policy.owasp"], raw=True)
        say.ok("Both records carry the trace and span id of their own donkey.llm.chat span")
        say.note(
            "The refused call's span carries its OWASP LLM Top 10 category too (demo 02, act 6)."
        )
        say.pause()

        say.step(4, "Records carry no prompt or completion text, even with capture on")
        wire = b"".join(log_posts)
        assert _MARKER.encode() not in wire
        assert _EMAIL.encode() not in wire
        say.field("prompt marker on the wire", _MARKER.encode() in wire, raw=True)
        say.field("email on the wire", _EMAIL.encode() in wire, raw=True)
        say.ok("Neither the prompt text nor the email address reached the log payload")
        say.note(
            "telemetry_capture_content applies to spans only. Every string on a record "
            "is also passed through the SDK's excerpt redaction and cut to 256 characters."
        )

        say.pause()

        say.step(5, "A record with no span still ships (SDK 0.5.0, #2154)")
        say.code(
            """
            @donkey.tool(approval="required", risk="financial")
            def refund(ticket): ...

            donkey.approvals.reject(pending.id, rejected_by="reviewer")  # no span is active
            """
        )
        records.clear()
        async with Donkey(config(telemetry_logs=True)) as donkey:

            @donkey.tool(approval="required", risk="financial")
            def refund(ticket: str) -> str:
                """Never runs: the reviewer rejects it."""
                raise AssertionError("a rejected approval must not run the tool")

            with donkey.run(id="log-demo-approval"):
                try:
                    refund("T-1")
                except ApprovalRequired as exc:
                    pending = exc.approval
                else:
                    raise AssertionError("a gated call must request approval")
            # The decision is taken later, by someone else, outside any call's span.
            donkey.approvals.reject(pending.id, rejected_by="demo.reviewer")
            assert await asyncio.to_thread(donkey.flush_telemetry, timeout_s=3.0)

        rejected = [
            (rec, _attrs(rec.attributes))
            for rec in records
            if _attrs(rec.attributes).get("event.name") == "donkey.approval.rejected"
        ]
        assert len(rejected) == 1, [_attrs(r.attributes).get("event.name") for r in records]
        rec, attrs = rejected[0]
        assert rec.severity_number == _WARN and rec.body.string_value == "tool approval rejected"
        assert not any(rec.trace_id) and not any(rec.span_id), "no span, so no ids to join"
        assert attrs["donkey.correlation_id"] == "log-demo-approval"
        say.field(f"{attrs['event.name']} sev={rec.severity_number}", rec.body.string_value, raw=True)
        say.field("trace id / span id", "all zero (no span)", raw=True)
        say.field("opentelemetry-sdk installed", version("opentelemetry-sdk"), raw=True)
        say.ok("A record with no active span reached the collector, with the run id and no span ids")
        say.note(
            f"SDK 0.5.0 fixes a bug in this exact case at the OpenTelemetry {_OTEL_FLOOR} floor: "
            "the encoder there dropped the whole batch. It only shows on an older SDK, so a run "
            f"on a newer opentelemetry-sdk, like this one if it is above {_OTEL_FLOOR}, passes "
            "with or without the fix."
        )
    finally:
        await asyncio.to_thread(collector.shutdown)
        collector.server_close()
        thread.join(timeout=2)
        assert not thread.is_alive()

    print()
    say.section("What this does not show")
    say.bullet(
        "Whether a given backend ingests OTLP log records. DDK does not check that, and that includes Anypoint Monitoring."
    )
    say.bullet(
        "Every approval outcome and the retry records (donkey.call.retry). Act 5 shows one approval record, a rejection. Demo 19 covers the approval flow."
    )
    say.bullet(
        f"The OpenTelemetry {_OTEL_FLOOR} floor path, unless the installed opentelemetry-sdk printed in act 5 is {_OTEL_FLOOR}."
    )
    say.bullet(
        "A dead collector costing a call nothing. The SDK's own tests hold that; this run uses a live loopback receiver."
    )
    say.bullet("gRPC. Only OTLP over HTTP is supported for records.")


def main() -> None:
    """Run the assertions in an isolated process, with local-only dependencies."""
    asyncio.run(_main())


if __name__ == "__main__":
    preflight.cli(
        main,
        title="Demo 26 - OTLP log records of DDK decisions",
        subtitle="Opt-in, content-free records that join their span.",
        target="offline",
        extras=(
            "opentelemetry.sdk",
            "opentelemetry.exporter.otlp.proto.http.trace_exporter",
        ),
    )
