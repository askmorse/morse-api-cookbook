"""Build a labelled training and eval set for a PII redaction model.

The model writes realistic support messages full of made-up personal data, and
labels every entity in them. Each label is checked against the text before it's
kept, so the file you get is clean enough to train on or evaluate with.

    python synthetic_set.py                    # 6 examples to pii-set.jsonl
    python synthetic_set.py --n 50 --out train.jsonl
"""

import argparse
import json
import os
from collections import Counter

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


TYPES = ["PERSON", "EMAIL", "PHONE", "ADDRESS", "DATE_OF_BIRTH", "ACCOUNT_NUMBER", "CARD_NUMBER", "NATIONAL_ID"]
SCHEMA = {
    "type": "object",
    "properties": {"examples": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "entities": {"type": "array", "items": {
                "type": "object",
                "properties": {"type": {"type": "string", "enum": TYPES}, "value": {"type": "string"}},
                "required": ["type", "value"], "additionalProperties": False}},
        },
        "required": ["text", "entities"], "additionalProperties": False}}},
    "required": ["examples"], "additionalProperties": False,
}

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=6, help="examples to write")
ap.add_argument("--batch", type=int, default=6, help="examples per request")
ap.add_argument("--out", default="pii-set.jsonl")
args = ap.parse_args()

model = pick_model(needs=("structured_outputs",))
kept, dropped, seen = [], 0, set()
requests_left = 3 * -(-args.n // args.batch)  # stop after three tries per batch
while len(kept) < args.n and requests_left:
    requests_left -= 1
    want = min(args.batch, args.n - len(kept))
    reply = client.chat.completions.create(
        model=model,
        reasoning_effort="low",
        max_tokens=4000,
        temperature=1,
        messages=[{"role": "user", "content": (
            f"Write {want} varied customer-support messages (bank, telecom, clinic, online store) for training "
            "a PII redaction model. Each message contains several pieces of made-up personal data written the way "
            "real people write them (typos, odd formats, numbers split by spaces). All data is made up: use "
            "example.com emails, 555 phone numbers and invented names and addresses. List every entity with its "
            f"exact text as it appears in the message. Entity types: {', '.join(TYPES)}."
        )}],
        response_format={"type": "json_schema", "json_schema": {"name": "pii_set", "strict": True, "schema": SCHEMA}},
    )
    for ex in json.loads(reply.choices[0].message.content)["examples"]:
        # Keep an example only if every label appears verbatim in its text, and it's new.
        if ex["text"] in seen or not ex["entities"] or any(e["value"] not in ex["text"] for e in ex["entities"]):
            dropped += 1
            continue
        seen.add(ex["text"])
        for e in ex["entities"]:  # character offsets, ready for span-labelling tools
            e["start"] = ex["text"].index(e["value"])
            e["end"] = e["start"] + len(e["value"])
        kept.append(ex)

with open(args.out, "w") as f:
    for ex in kept[: args.n]:
        f.write(json.dumps(ex) + "\n")

counts = Counter(e["type"] for ex in kept[: args.n] for e in ex["entities"])
print(f"[{model}] wrote {min(len(kept), args.n)} examples to {args.out} ({dropped} dropped by the label check)")
print("entities: " + ", ".join(f"{t} {counts[t]}" for t in TYPES if counts[t]))
