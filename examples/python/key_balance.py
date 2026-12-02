"""Read your key's status and what it can still spend, from GET /v1/key.

Free to call, and it never returns the secret. Standard library only.
"""

import json
import os
import urllib.request

req = urllib.request.Request(
    "https://inference.trymorse.ai/v1/key",
    headers={"Authorization": f"Bearer {os.environ['MORSE_API_KEY']}", "User-Agent": "morse-api-cookbook"},
)
with urllib.request.urlopen(req, timeout=30) as r:
    key = json.load(r)

# A key with a spend limit reports what's left of it; otherwise read the account balance.
if key.get("spend_remaining"):
    left, what = key["spend_remaining"]["micros"], "left on this key's spend limit"
else:
    left, what = key["account"]["balance_micros"], "account balance"

print(f"status:      {key['status']}")
print(f"floor:       {key.get('min_privacy')}")
print(f"{what}: ${left / 1_000_000:.2f}")
