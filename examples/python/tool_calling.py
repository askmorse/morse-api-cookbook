"""Let the model call your own function, then answer from its result."""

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


# Your function: here it counts failed SSH logins per address in a local log.
AUTH_LOG = [
    "Failed password for invalid user admin from 203.0.113.7 port 52144 ssh2",
    "Failed password for invalid user test from 203.0.113.7 port 52150 ssh2",
    "Failed password for root from 203.0.113.7 port 52162 ssh2",
    "Failed password for deploy from 198.51.100.23 port 40022 ssh2",
    "Accepted publickey for deploy from 198.51.100.23 port 40031 ssh2",
]


def count_failed_logins(ip):
    return {"ip": ip, "failed": sum(1 for line in AUTH_LOG if "Failed" in line and f"from {ip} " in line)}


tools = [{
    "type": "function",
    "function": {
        "name": "count_failed_logins",
        "description": "Count failed SSH logins from one IP address in the server's auth log",
        "parameters": {
            "type": "object",
            "properties": {"ip": {"type": "string"}},
            "required": ["ip"],
        },
    },
}]

model = pick_model(needs=("tools",))
messages = [{"role": "user", "content": "Check 203.0.113.7 and 198.51.100.23. Which one should I block? One sentence."}]
reply = client.chat.completions.create(model=model, messages=messages, tools=tools, reasoning_effort="low", max_tokens=1000)
message = reply.choices[0].message

if message.tool_calls:
    assistant = {"role": "assistant", "content": message.content,
                 "tool_calls": [call.model_dump() for call in message.tool_calls]}
    reasoning = getattr(message, "reasoning_content", None)
    if reasoning:  # send the model's reasoning back with its calls
        assistant["reasoning_content"] = reasoning
    messages.append(assistant)
    for call in message.tool_calls:
        result = count_failed_logins(**json.loads(call.function.arguments))
        print(f"tool call: {call.function.name}({call.function.arguments}) -> {json.dumps(result)}")
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
    reply = client.chat.completions.create(model=model, messages=messages, tools=tools, reasoning_effort="low", max_tokens=1000)

print(f"\n[{model}] {reply.choices[0].message.content}")
