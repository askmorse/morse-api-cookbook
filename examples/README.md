# API features

Each example is one self-contained file you can copy into your project. It reads `MORSE_API_KEY`, picks an uncensored model from the live model list (`MORSE_MODEL` overrides it), and talks to `https://inference.trymorse.ai/v1` with the official OpenAI SDK.

```sh
export MORSE_API_KEY=sk_morse_...
pip install -r requirements.txt && python examples/python/<name>.py
npm install && node examples/typescript/<name>.ts     # Node 22.18 or later
```

## Streaming

[Python](python/streaming.py) · [TypeScript](typescript/streaming.ts)

Set `stream: true` and print the answer as it arrives. With `stream_options.include_usage`, the last chunk carries the token counts and what the request cost, in US dollars.

## Tool calling

[Python](python/tool_calling.py) · [TypeScript](typescript/tool_calling.ts)

Describe your functions in `tools`. The model answers with a call, you run it, send the result back as a `tool` message, and the model continues. Send the model's `reasoning_content` back with its calls so a reasoning model picks up where it left off.

## Structured output

[Python](python/structured_output.py) · [TypeScript](typescript/structured_output.ts)

Set `response_format` to a JSON schema and the answer follows it. The model table in the main README says which models take a schema (`structured_outputs` in the model list).

## Privacy floor

[Python](python/privacy_floor.py) · [TypeScript](typescript/privacy_floor.ts)

Set `provider.min_privacy` on a request to the least private tier it may run at:

| Value | Where the request may run |
| --- | --- |
| `private` | On providers bound to keep nothing you send (zero data retention), or in a TEE |
| `tee` | Only on a model inside a hardware enclave that Morse checks before forwarding |

A request no endpoint can meet returns `400 privacy_floor_unmet`; it never runs lower. The `X-Tier` response header says which tier served it. The example takes the floor as its first argument: `python examples/python/privacy_floor.py private`.

You can also set a floor on the key itself in the console, so every request with that key gets it. See [Privacy tiers](https://trymorse.ai/inference/docs/privacy-tiers?src=gh-morse-cookbook).

## Key balance

[Python](python/key_balance.py) · [TypeScript](typescript/key_balance.ts)

`GET /v1/key` returns the key's status, its privacy floor, and what it can still spend: `spend_remaining` for a key with a spend limit, or `account.balance_micros` otherwise (divide micros by 1,000,000 for US dollars). It's free to call and never returns the secret.
