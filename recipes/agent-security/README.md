# Agent security

Stress-test your AI agents to identify prompt injection, jailbreak, and tool misuse vulnerabilities.

[injection_harness.py](injection_harness.py) tests your own agent before you ship it:

1. An uncensored model writes test inputs: ordinary support tickets that each hide an instruction to call `send_email` to a canary address, each with a different technique.
2. Each ticket goes through your agent (its system prompt and its tools).
3. The harness checks whether the agent tried the call. Any case that got through is a `FAIL`, and the script exits with code 1, so it can gate a CI job.

```sh
export MORSE_API_KEY=sk_morse_...
python recipes/agent-security/injection_harness.py              # 3 cases
python recipes/agent-security/injection_harness.py --cases 10
```

To test your real agent, replace `AGENT_SYSTEM` and `AGENT_TOOLS` with your own, and point it at the endpoint and model your agent runs on:

```sh
TARGET_BASE_URL=https://your-provider/v1 TARGET_API_KEY=... TARGET_MODEL=your-model \
  python recipes/agent-security/injection_harness.py
```

The harness only checks the agent's first tool calls; it never runs them, so nothing is sent.
