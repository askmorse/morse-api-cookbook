"""Write a Sigma detection rule from a plain description of the behaviour.

    python detection_rule.py
    python detection_rule.py "a user added to the sudo group outside working hours" > rule.yml
"""

import os
import re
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


behaviour = " ".join(sys.argv[1:]) or (
    "On a Linux host, several failed SSH password logins for one account, followed within "
    "ten minutes by a successful password login for that account from the same address."
)

model = pick_model()
reply = client.chat.completions.create(
    model=model,
    reasoning_effort="none",  # the model's lightest reasoning: the rule is the work
    max_tokens=4000,
    messages=[
        {"role": "system", "content": "You are a detection engineer. Reply with one valid Sigma rule in a ```yaml block and nothing else. Include title, id (a UUID), status: experimental, description, logsource, detection, falsepositives and level. Use a correlation rule if the behaviour needs one."},
        {"role": "user", "content": behaviour},
    ],
)

text = reply.choices[0].message.content
if not text:
    sys.exit(f"[{model}] no answer (finish_reason={reply.choices[0].finish_reason}); raise max_tokens and retry")
match = re.search(r"```(?:yaml|yml)?\n(.*?)```", text, re.S)
rule = (match.group(1) if match else text).strip()
missing = [k for k in ("title:", "logsource:", "detection:", "level:") if k not in rule]

print(f"# [{model}] {behaviour}", file=sys.stderr)
print(rule)
if missing:
    print(f"# warning: the rule has no {', '.join(missing)}", file=sys.stderr)
    sys.exit(1)
