// Get the answer as JSON that follows your schema.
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

const schema = {
  type: "object",
  properties: {
    severity: { type: "string", enum: ["info", "low", "medium", "high", "critical"] },
    category: { type: "string" },
    summary: { type: "string" },
    next_step: { type: "string" },
  },
  required: ["severity", "category", "summary", "next_step"],
  additionalProperties: false,
};

const model = await pickModel(["structured_outputs"]);
const reply = await client.chat.completions.create({
  model,
  reasoning_effort: "low",
  max_tokens: 1000,
  messages: [
    {
      role: "user",
      content:
        "Triage this log line: sudo: www-data : user NOT in sudoers ; TTY=pts/0 ; PWD=/var/www ; COMMAND=/bin/bash",
    },
  ],
  response_format: { type: "json_schema", json_schema: { name: "triage", strict: true, schema } },
} as any);

console.log(`[${model}]`);
console.log(JSON.stringify(JSON.parse(reply.choices[0].message.content ?? "{}"), null, 2));
