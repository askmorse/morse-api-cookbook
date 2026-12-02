"""Get the answer as JSON that follows your schema."""

import json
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


schema = {
    "type": "object",
    "properties": {
        "severity": {"type": "string", "enum": ["info", "low", "medium", "high", "critical"]},
        "category": {"type": "string"},
        "summary": {"type": "string"},
        "next_step": {"type": "string"},
    },
    "required": ["severity", "category", "summary", "next_step"],
    "additionalProperties": False,
}

model = pick_model(needs=("structured_outputs",))
reply = client.chat.completions.create(
    model=model,
    reasoning_effort="low",
    max_tokens=1000,
    messages=[{"role": "user", "content": "Triage this log line: sudo: www-data : user NOT in sudoers ; TTY=pts/0 ; PWD=/var/www ; COMMAND=/bin/bash"}],
    response_format={"type": "json_schema", "json_schema": {"name": "triage", "strict": True, "schema": schema}},
)

print(f"[{model}]")
print(json.dumps(json.loads(reply.choices[0].message.content), indent=2))
