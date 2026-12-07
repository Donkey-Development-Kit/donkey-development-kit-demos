"""Join one run id across the wire header, the span and your own log (SDK 0.4.0 audit).

Needs donkey-kit[openai-agents,otel]. Offline: an httpx MockTransport stands in for
the gateway and records the X-Correlation-Id it receives. Whether the real gateway
stores that header is not verified here. DDK supplies evidence; it does not make
anyone compliant. Narrative 27 adds a refused call and the OWASP category.

    python "demos/human-made/openai-agents/06 - audit-join.py"
"""

import asyncio
import os

import httpx
from agents import Agent, RunConfig, Runner
from donkey_kit import Donkey, DonkeyConfig
from donkey_kit._testing import http_clients, swap_transport
from donkey_kit.core.telemetry import current_correlation_id
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

RUN_ID = "hr-bot-slack-C0123-1732000000.000100"  # e.g. the Slack thread you answer
USER = "employee-4711"

for name in tuple(os.environ):  # no inherited collector or proxy settings
    if name.startswith(("OTEL_", "DONKEY_")):
        del os.environ[name]
exporter = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(exporter))
trace.set_tracer_provider(provider)
received: list[str] = []


def gateway(request: httpx.Request) -> httpx.Response:
    received.append(request.headers["x-correlation-id"])
    message = {"role": "assistant", "content": "Your leave balance is 12 days."}
    return httpx.Response(
        200,
        json={
            "id": "completion",
            "object": "chat.completion",
            "created": 0,
            "model": "gpt-4o",
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 7, "total_tokens": 10},
        },
    )


async def main() -> None:
    config = DonkeyConfig(
        llm_proxy_url="https://gateway.example.invalid/",
        llm_proxy_client_id="demo-client-not-a-real-credential",
        llm_proxy_client_secret="demo-client-secret-not-a-real-credential",
        max_retries=0,
    )
    async with Donkey(config) as donkey:
        for client in http_clients(donkey):
            swap_transport(client, httpx.MockTransport(gateway))
        agent = Agent(name="hr-bot", model=donkey.openai_agents.model("gpt-4o"))
        async with donkey.run(id=RUN_ID, enduser_id=USER):
            print("your log line:  run_id =", current_correlation_id())
            await Runner.run(
                agent,
                "How many leave days do I have?",
                run_config=RunConfig(tracing_disabled=True),
            )
    provider.force_flush()
    (span,) = [s for s in exporter.get_finished_spans() if s.name == "donkey.llm.chat"]
    print("wire header:    X-Correlation-Id =", received[0])
    print(
        "span attribute: donkey.correlation_id =", span.attributes["donkey.correlation_id"]
    )
    print(
        "span attribute: donkey.cost.enduser.id =",
        span.attributes["donkey.cost.enduser.id"],
    )
    assert received == [RUN_ID]
    assert span.attributes["donkey.correlation_id"] == RUN_ID
    assert span.attributes["donkey.cost.enduser.id"] == USER
    print("JOINED: one id in your log, on the wire and on the span")
    provider.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
