// Set a privacy floor on one request: provider.min_privacy = "private" or "tee".
//
// With "tee", the request runs only on a model inside a hardware enclave that
// Morse checks before forwarding, or fails with 400 privacy_floor_unmet. The
// X-Tier response header says which tier served it.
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

const floor = process.argv[2] ?? "tee"; // "private" or "tee"
const model = await pickModel([], floor);

const { data: reply, response } = await client.chat.completions
  .create({
    model,
    reasoning_effort: "low",
    max_tokens: 600,
    messages: [{ role: "user", content: "In one sentence: what does a Sigma rule describe?" }],
    provider: { min_privacy: floor },
  } as any)
  .withResponse();

console.log(`[${model}] floor=${floor}, served on tier=${response.headers.get("x-tier")}`);
console.log(reply.choices[0].message.content);
