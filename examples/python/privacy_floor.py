"""Set a privacy floor on one request: provider.min_privacy = "private" or "tee".

With "tee", the request runs only on a model inside a hardware enclave that
Morse checks before forwarding, or fails with 400 privacy_floor_unmet. The
X-Tier response header says which tier served it.
"""

import os
import sys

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


floor = sys.argv[1] if len(sys.argv) > 1 else "tee"  # "private" or "tee"
model = pick_model(tier=floor)

raw = client.chat.completions.with_raw_response.create(
    model=model,
    reasoning_effort="low",
    max_tokens=600,
    messages=[{"role": "user", "content": "In one sentence: what does a Sigma rule describe?"}],
    extra_body={"provider": {"min_privacy": floor}},
)
reply = raw.parse()
print(f"[{model}] floor={floor}, served on tier={raw.headers.get('x-tier')}")
print(reply.choices[0].message.content)
