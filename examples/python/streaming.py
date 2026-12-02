"""Stream an answer as the model writes it, then print the token counts and cost."""

import os

from openai import OpenAI

client = OpenAI(base_url="https://inference.trymorse.ai/v1", api_key=os.environ["MORSE_API_KEY"])


def pick_model(needs=(), tier=None):
    """An uncensored model from the live list (MORSE_MODEL overrides it)."""
    if os.environ.get("MORSE_MODEL"):
        return os.environ["MORSE_MODEL"]
    models = [m.to_dict() for m in client.models.list()]
    ok = [
        m for m in models
        if m.get("uncensored") and not m.get("superseded_by")
        and all(n in m.get("supported_parameters", []) for n in needs)
        and (tier is None or tier in {t["tier"] for t in m["tiers"]})
    ]

    def rank(m):  # prefer models on both Private and TEE, then the lowest price
        tiers = {t["tier"] for t in m["tiers"]}
        price = min(t["price"]["completion_micros_per_mtok"] for t in m["tiers"])
        return (not {"private", "tee"} <= tiers, price, m["id"])

    return min(ok, key=rank)["id"]


model = pick_model()
stream = client.chat.completions.create(
    model=model,
    stream=True,
    stream_options={"include_usage": True},
    reasoning_effort="low",
    max_tokens=1200,
    messages=[{"role": "user", "content": "Give me a five-item checklist for hardening SSH on a new Linux server."}],
)

print(f"[{model}]\n")
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
    if chunk.usage:  # the last chunk before [DONE]
        cost = getattr(chunk.usage, "cost", None)
        print(f"\n\n{chunk.usage.prompt_tokens} in, {chunk.usage.completion_tokens} out"
              + (f", ${cost:.6f}" if cost is not None else ""))
