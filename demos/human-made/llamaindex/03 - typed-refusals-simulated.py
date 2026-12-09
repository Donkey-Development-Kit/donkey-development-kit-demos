import asyncio

from donkey_kit import Donkey, DonkeyConfig, PIIDetected
from donkey_kit.integrations.llamaindex import typed_refusals

# Needs donkey-kit[llamaindex]. No credentials, no network: simulate() injects the captured
# PII refusal at the governed transport and a real OpenAILike runs the call.
# For this adapter the refusal path is typed_refusals(): wrap the call and the gateway's
# refusal leaves the block as the typed DDK error, not the OpenAI client's APIStatusError.
# LlamaIndex is a conformance-tested adapter from SDK 0.5.0 (#2141).
#
# python "demos/human-made/llamaindex/03 - typed-refusals-simulated.py"

CONFIG = DonkeyConfig(
    llm_proxy_url="https://model.example.invalid/",
    llm_proxy_client_id="demo-client-id-not-a-real-credential",
    llm_proxy_client_secret="demo-client-secret-not-a-real-credential",
    max_retries=0,
    telemetry=False,
)


async def main() -> None:
    async with Donkey(CONFIG) as donkey:
        llm = donkey.llamaindex.llm("gpt-4o")
        try:
            with donkey.run(id="llamaindex-simulated"), donkey.simulate(PIIDetected):
                with typed_refusals():
                    await llm.acomplete("my email is jane@example.com")
        except PIIDetected as err:
            print("PIIDetected", err.correlation_id)
            assert err.correlation_id == "llamaindex-simulated"
        else:
            raise SystemExit("NO REFUSAL: simulate() should have refused the call")


asyncio.run(main())
