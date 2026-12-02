"""Triage an auth log: which addresses look hostile, the evidence, and what to do.

    python log_triage.py                 # the sample log next to this file
    python log_triage.py /var/log/auth.log
"""

import json
import os
import sys
from pathlib import Path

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


SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source": {"type": "string"},
                    "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "what": {"type": "string"},
                    "evidence_lines": {"type": "array", "items": {"type": "integer"}},
                    "action": {"type": "string"},
                },
                "required": ["source", "severity", "what", "evidence_lines", "action"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["findings"],
    "additionalProperties": False,
}

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("sample-auth.log")
lines = path.read_text().splitlines()[-400:]  # the most recent lines
numbered = "\n".join(f"{i + 1}: {line}" for i, line in enumerate(lines))

model = pick_model(needs=("structured_outputs",))
reply = client.chat.completions.create(
    model=model,
    reasoning_effort="low",
    max_tokens=2500,
    messages=[
        {"role": "system", "content": "You are a SOC analyst. Group related lines by source, flag only what needs attention, cite line numbers, and give one concrete next action per finding."},
        {"role": "user", "content": f"Triage this auth log:\n\n{numbered}"},
    ],
    response_format={"type": "json_schema", "json_schema": {"name": "triage", "strict": True, "schema": SCHEMA}},
)

findings = json.loads(reply.choices[0].message.content)["findings"]
print(f"[{model}] {len(findings)} finding(s) in {path.name}\n")
for f in sorted(findings, key=lambda f: ["critical", "high", "medium", "low"].index(f["severity"])):
    print(f"{f['severity'].upper():8} {f['source']}")
    print(f"         {f['what']}")
    print(f"         lines {', '.join(map(str, f['evidence_lines']))}")
    print(f"         -> {f['action']}\n")
