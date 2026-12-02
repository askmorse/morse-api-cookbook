// Read your key's status and what it can still spend, from GET /v1/key.
// Free to call, and it never returns the secret.

const res = await fetch("https://inference.trymorse.ai/v1/key", {
  headers: { Authorization: `Bearer ${process.env.MORSE_API_KEY}` },
});
if (!res.ok) throw new Error(`GET /v1/key: ${res.status} ${await res.text()}`);
const key: any = await res.json();

// A key with a spend limit reports what's left of it; otherwise read the account balance.
const [left, what] = key.spend_remaining
  ? [key.spend_remaining.micros, "left on this key's spend limit"]
  : [key.account.balance_micros, "account balance"];

console.log(`status:      ${key.status}`);
console.log(`floor:       ${key.min_privacy}`);
console.log(`${what}: $${(left / 1_000_000).toFixed(2)}`);
