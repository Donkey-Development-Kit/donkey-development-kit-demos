import asyncio
import logging

import litellm
from donkey_kit import Donkey, DonkeyConfig, DonkeyError, PIIDetected, typed_refusals
from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner

# Needs donkey-kit[adk]. No credentials, no network: simulate() injects the captured PII
# refusal into the governed transport, and a real ADK Runner runs the model call.
# ADK's Runner drops LiteLLM's cause chain, so on_model_error_callback types the refusal
# where the call failed. donkey.adk.model() tags the error LiteLLM raised with the refusal
# the transport recorded, and typed_refusals().resolve() reads that tag (SDK 0.5.0, #2155).
#
# python "demos/human-made/adk/05 - typed-refusal-simulated.py"

litellm.suppress_debug_info = True
logging.getLogger("google_adk").setLevel(logging.CRITICAL)
logging.getLogger("LiteLLM").setLevel(logging.CRITICAL)

CONFIG = DonkeyConfig(
    llm_proxy_url="https://model.example.invalid/",
    llm_proxy_client_id="demo-client-id-not-a-real-credential",
    llm_proxy_client_secret="demo-client-secret-not-a-real-credential",
    max_retries=0,
    telemetry=False,
)


def typed_refusal(callback_context, llm_request, error):
    typed = typed_refusals().resolve(error)  # reads the tag; an ordinary error passes through
    if typed is not None:
        raise typed from error


async def run(on_model_error_callback):
    async with Donkey(CONFIG) as donkey:
        agent = Agent(
            name="support",
            model=donkey.adk.model("gpt-4o"),
            instruction="Answer in one short sentence.",
            on_model_error_callback=on_model_error_callback,
        )
        with donkey.simulate(PIIDetected):
            await InMemoryRunner(agent=agent).run_debug("john.doe@example.com", quiet=True)


try:
    asyncio.run(run(typed_refusal))
    raise SystemExit("NO REFUSAL: simulate() should have refused the call")
except PIIDetected as err:
    print("with the callback    ", type(err).__name__, "(typed from the tag)")
    assert isinstance(err, DonkeyError)

try:
    asyncio.run(run(None))
    raise SystemExit("NO REFUSAL: simulate() should have refused the call")
except DonkeyError:
    raise SystemExit("typed without the callback: ADK's Runner now keeps the typed error") from None
except Exception as err:
    print("without the callback ", type(err).__name__, "(untyped: the Runner dropped the typing)")
