import asyncio

from donkey_kit import Donkey, DonkeyError, typed_refusals
from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner

# Needs donkey-kit[adk] and DONKEY_LLM_PROXY_* with llm-pii-detection-policy (Email, Reject).
# LiteLLM re-raises the 403 as its own APIError and ADK's Runner drops its cause chain, so the
# typing happens in on_model_error_callback, where the model call failed. donkey.adk.model()
# tags the error LiteLLM raised with the refusal the transport recorded, and
# typed_refusals().resolve() reads that tag (SDK 0.5.0, #2155). It does not walk the cause
# chain, so it does not depend on how a LiteLLM release builds its exception.
#
# python "demos/human-made/adk/02 - refusal-live.py"

PII_PROMPT = "Summarise this contact record in one line: John Doe, john.doe@example.com, +1 415 555 0132."


def typed_refusal(callback_context, llm_request, error):
    typed = typed_refusals().resolve(error)
    if typed is not None:
        raise typed from error


donkey = Donkey.from_env()
agent = Agent(
    name="support",
    model=donkey.adk.model("gpt-4o"),
    instruction="Answer in one short sentence.",
    on_model_error_callback=typed_refusal,
)

try:
    asyncio.run(InMemoryRunner(agent=agent).run_debug(PII_PROMPT, quiet=True))
    print("NO REFUSAL")
except DonkeyError as err:
    print(type(err).__name__, getattr(err, "entities", None))

donkey.close()
