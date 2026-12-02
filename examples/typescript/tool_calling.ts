// Let the model call your own function, then answer from its result.
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://inference.trymorse.ai/v1",
  apiKey: process.env.MORSE_API_KEY,
});

// An uncensored model from the live list (MORSE_MODEL overrides it).
async function pickModel(needs: string[] = [], tier?: string): Promise<string> {
  if (process.env.MORSE_MODEL) return process.env.MORSE_MODEL;
  const models: any[] = [];
  for await (const m of client.models.list()) models.push(m);
  const tiersOf = (m: any) => new Set<string>(m.tiers.map((t: any) => t.tier));
  const price = (m: any) => Math.min(...m.tiers.map((t: any) => t.price.completion_micros_per_mtok));
  const ok = models.filter(
    (m) =>
      m.uncensored &&
      !m.superseded_by &&
      needs.every((n) => (m.supported_parameters ?? []).includes(n)) &&
      (!tier || tiersOf(m).has(tier)),
  );
  // Prefer models on both Private and TEE, then the lowest price.
  const both = (m: any) => (tiersOf(m).has("private") && tiersOf(m).has("tee") ? 0 : 1);
  ok.sort((a, b) => both(a) - both(b) || price(a) - price(b) || a.id.localeCompare(b.id));
  return ok[0].id;
}

// Your function: here it counts failed SSH logins per address in a local log.
const AUTH_LOG = [
  "Failed password for invalid user admin from 203.0.113.7 port 52144 ssh2",
  "Failed password for invalid user test from 203.0.113.7 port 52150 ssh2",
  "Failed password for root from 203.0.113.7 port 52162 ssh2",
  "Failed password for deploy from 198.51.100.23 port 40022 ssh2",
  "Accepted publickey for deploy from 198.51.100.23 port 40031 ssh2",
];

function countFailedLogins({ ip }: { ip: string }) {
  return { ip, failed: AUTH_LOG.filter((l) => l.includes("Failed") && l.includes(`from ${ip} `)).length };
}

const tools = [
  {
    type: "function" as const,
    function: {
      name: "count_failed_logins",
      description: "Count failed SSH logins from one IP address in the server's auth log",
      parameters: { type: "object", properties: { ip: { type: "string" } }, required: ["ip"] },
    },
  },
];

const model = await pickModel(["tools"]);
const messages: any[] = [
  { role: "user", content: "Check 203.0.113.7 and 198.51.100.23. Which one should I block? One sentence." },
];
const ask = () =>
  client.chat.completions.create({ model, messages, tools, reasoning_effort: "low", max_tokens: 1000 } as any);

let reply = await ask();
const message: any = reply.choices[0].message;
if (message.tool_calls?.length) {
  // send the model's message back as it came, reasoning included
  messages.push({
    role: "assistant",
    content: message.content,
    tool_calls: message.tool_calls,
    ...(message.reasoning_content ? { reasoning_content: message.reasoning_content } : {}),
  });
  for (const call of message.tool_calls) {
    const result = countFailedLogins(JSON.parse(call.function.arguments));
    console.log(`tool call: ${call.function.name}(${call.function.arguments}) -> ${JSON.stringify(result)}`);
    messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(result) });
  }
  reply = await ask();
}

console.log(`\n[${model}] ${reply.choices[0].message.content}`);
