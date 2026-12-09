import asyncio

from agent_framework import Agent
from donkey_kit import Donkey, DonkeyConfig, PIIDetected

# Needs donkey-kit[agent_framework]. No credentials, no network: simulate() injects the
# captured PII refusal at the governed transport and a real Agent runs the call.
# Agent Framework wraps every openai error in its own ChatClientException. For this adapter
# the refusal path is policy_middleware(): it ends the run with the typed DDK refusal
# instead, with the run's correlation id, and keeps the framework's error on .framework_error.
# Agent Framework is a conformance-tested adapter from SDK 0.5.0 (#2139).
#
# python "demos/human-made/agent-framework/04 - policy-middleware-simulated.py"

CONFIG = DonkeyConfig(
    llm_proxy_url="https://model.example.invalid/",
    llm_proxy_client_id="demo-client-id-not-a-real-credential",
    llm_proxy_client_secret="demo-client-secret-not-a-real-credential",
    max_retries=0,
    telemetry=False,
)


async def main() -> None:
    async with Donkey(CONFIG) as donkey:
        agent = Agent(
            client=donkey.agent_framework.chat_client("gpt-4o"),
            name="support",
            middleware=[donkey.agent_framework.policy_middleware()],
        )
        try:
            with donkey.run(id="agent-framework-simulated"), donkey.simulate(PIIDetected):
                await agent.run("my email is jane@example.com")
        except PIIDetected as err:
            print("PIIDetected", err.correlation_id, type(err.framework_error).__name__)
            assert err.correlation_id == "agent-framework-simulated"
        else:
            raise SystemExit("NO REFUSAL: simulate() should have refused the call")


asyncio.run(main())
