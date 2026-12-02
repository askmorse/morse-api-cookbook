# Gemma 4 26B A4B Uncensored

`google/gemma-4-26b-a4b-uncensored` · uncensored · [model page](https://trymorse.ai/inference/models/google/gemma-4-26b-a4b-uncensored?src=gh-morse-cookbook)

| Spec | |
| --- | --- |
| Context | 256K tokens (262,144) |
| Max output | 262,144 tokens |
| Input | text, image |
| Privacy tiers | TEE |
| Reasoning efforts | high |
| Tool calling | yes |
| Structured output (JSON schema) | yes |

Set `MORSE_API_KEY` first (make one at [console.trymorse.ai](https://console.trymorse.ai)). Keep it on your server: the API doesn't take calls from a browser.

## cURL

```sh
curl https://inference.trymorse.ai/v1/chat/completions \
  -H "Authorization: Bearer $MORSE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "google/gemma-4-26b-a4b-uncensored",
    "reasoning_effort": "high",
    "max_tokens": 2000,
    "messages": [{"role": "user", "content": "Explain in two sentences: Failed password for invalid user admin from 203.0.113.7"}]
  }'
```

## Python (openai SDK)

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url="https://inference.trymorse.ai/v1",
    api_key=os.environ["MORSE_API_KEY"],
)

reply = client.chat.completions.create(
    model="google/gemma-4-26b-a4b-uncensored",
    reasoning_effort="high",  # the lightest effort this model takes
    max_tokens=2000,
    messages=[{"role": "user", "content": "Explain in two sentences: Failed password for invalid user admin from 203.0.113.7"}],
)
print(reply.choices[0].message.content)
```

## TypeScript (openai SDK)

```ts
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://inference.trymorse.ai/v1",
  apiKey: process.env.MORSE_API_KEY,
});

const reply = await client.chat.completions.create({
  model: "google/gemma-4-26b-a4b-uncensored",
  reasoning_effort: "high", // the lightest effort this model takes
  max_tokens: 2000,
  messages: [{ role: "user", content: "Explain in two sentences: Failed password for invalid user admin from 203.0.113.7" }],
});
console.log(reply.choices[0].message.content);
```

## More

- [Streaming](../../examples/README.md#streaming), [tool calling](../../examples/README.md#tool-calling), [structured output](../../examples/README.md#structured-output), [privacy floor](../../examples/README.md#privacy-floor)
- Prices and details: [trymorse.ai/inference/models/google/gemma-4-26b-a4b-uncensored](https://trymorse.ai/inference/models/google/gemma-4-26b-a4b-uncensored?src=gh-morse-cookbook)
