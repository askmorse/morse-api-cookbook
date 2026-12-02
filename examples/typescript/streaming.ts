// Stream an answer as the model writes it, then print the token counts and cost.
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

const model = await pickModel();
const stream = await client.chat.completions.create({
  model,
  stream: true,
  stream_options: { include_usage: true },
  reasoning_effort: "low",
  max_tokens: 1200,
  messages: [{ role: "user", content: "Give me a five-item checklist for hardening SSH on a new Linux server." }],
} as any);

console.log(`[${model}]\n`);
for await (const chunk of stream as any) {
  const text = chunk.choices?.[0]?.delta?.content;
  if (text) process.stdout.write(text);
  if (chunk.usage) {
    // the last chunk before [DONE]
    const cost = chunk.usage.cost !== undefined ? `, $${chunk.usage.cost.toFixed(6)}` : "";
    console.log(`\n\n${chunk.usage.prompt_tokens} in, ${chunk.usage.completion_tokens} out${cost}`);
  }
}
