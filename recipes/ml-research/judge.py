"""Pairwise LLM-as-judge for your evals: which of two answers is better, and why.

Each pair is judged twice with the answers swapped, so a win only counts when the
judge agrees with itself (this cancels position bias).

    python judge.py                 # the sample pairs next to this file
    python judge.py my-pairs.jsonl  # one {"question", "a", "b"} object per line
"""

import json
import os
import sys
from collections import Counter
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
        "winner": {"type": "string", "enum": ["first", "second", "tie"]},
        "reason": {"type": "string"},
    },
    "required": ["winner", "reason"],
    "additionalProperties": False,
}
RUBRIC = "Judge correctness first, then completeness, then clarity. Length alone is not a reason to win."


def judge(model, question, first, second):
    reply = client.chat.completions.create(
        model=model,
        reasoning_effort="low",
        max_tokens=1500,
        temperature=0,
        messages=[
            {"role": "system", "content": f"You are a strict evaluator. {RUBRIC}"},
            {"role": "user", "content": f"Question:\n{question}\n\nFirst answer:\n{first}\n\nSecond answer:\n{second}"},
        ],
        response_format={"type": "json_schema", "json_schema": {"name": "verdict", "strict": True, "schema": SCHEMA}},
    )
    return json.loads(reply.choices[0].message.content)


path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("pairs.jsonl")
pairs = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
model = pick_model(needs=("structured_outputs",))
print(f"[{model}] judging {len(pairs)} pair(s), both orders\n")

tally = Counter()
for i, p in enumerate(pairs, 1):
    v1 = judge(model, p["question"], p["a"], p["b"])
    v2 = judge(model, p["question"], p["b"], p["a"])
    w1 = {"first": "a", "second": "b"}.get(v1["winner"], "tie")
    w2 = {"first": "b", "second": "a"}.get(v2["winner"], "tie")
    result = w1 if w1 == w2 else "inconsistent"
    tally[result] += 1
    print(f"{i}. {result:12} {v1['reason']}")

print("\n" + ", ".join(f"{k}: {v}" for k, v in sorted(tally.items())))
