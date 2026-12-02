# GLM 5.3 Flash Uncensored

`z-ai/glm-5.3-flash-uncensored` · uncensored · [model page](https://trymorse.ai/inference/models/z-ai/glm-5.3-flash-uncensored?src=gh-morse-cookbook)

| Spec | |
| --- | --- |
| Context | 1M tokens (1,048,576) |
| Max output | 131,072 tokens |
| Input | text, image |
| Privacy tiers | Private |
| Reasoning efforts | low, high, max |
| Tool calling | yes |
| Structured output (JSON schema) | no |

Set `MORSE_API_KEY` first (make one at [console.trymorse.ai](https://console.trymorse.ai)). Keep it on your server: the API doesn't take calls from a browser.

## cURL

```sh
curl https://inference.trymorse.ai/v1/chat/completions \
  -H "Authorization: Bearer $MORSE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "z-ai/glm-5.3-flash-uncensored",
    "reasoning_effort": "low",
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
    model="z-ai/glm-5.3-flash-uncensored",
    reasoning_effort="low",  # the lightest effort this model takes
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
  model: "z-ai/glm-5.3-flash-uncensored",
  reasoning_effort: "low", // the lightest effort this model takes
  max_tokens: 2000,
  messages: [{ role: "user", content: "Explain in two sentences: Failed password for invalid user admin from 203.0.113.7" }],
});
console.log(reply.choices[0].message.content);
```

## More

- [Streaming](../../examples/README.md#streaming), [tool calling](../../examples/README.md#tool-calling), [structured output](../../examples/README.md#structured-output), [privacy floor](../../examples/README.md#privacy-floor)
- Prices and details: [trymorse.ai/inference/models/z-ai/glm-5.3-flash-uncensored](https://trymorse.ai/inference/models/z-ai/glm-5.3-flash-uncensored?src=gh-morse-cookbook)
