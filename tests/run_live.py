"""Run the cookbook against the live API, once. Needs MORSE_API_KEY, and spends a little.

    python tests/run_live.py snippets   # every snippet on two model pages, run as written
    python tests/run_live.py examples   # examples/python and examples/typescript
    python tests/run_live.py recipes    # every recipe once, with small inputs

The two models are picked from the live list (never typed here): the cheapest one
served on both Private and TEE, and the cheapest one served on a single tier.
Set MORSE_TEST_MODELS="id1,id2" to choose them yourself.
"""

import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "tests" / ".run"
PY = sys.executable


def live_models():
    req = urllib.request.Request("https://inference.trymorse.ai/v1/models", headers={"User-Agent": "morse-api-cookbook"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return [m for m in json.load(r)["data"] if m.get("uncensored") and not m.get("superseded_by")]


def test_models():
    if os.environ.get("MORSE_TEST_MODELS"):
        return os.environ["MORSE_TEST_MODELS"].split(",")
    models = live_models()
    price = lambda m: min(t["price"]["completion_micros_per_mtok"] for t in m["tiers"])
    tiers = lambda m: {t["tier"] for t in m["tiers"]}
    both = sorted((m for m in models if {"private", "tee"} <= tiers(m)), key=price)
    single = sorted((m for m in models if len(tiers(m)) == 1), key=price)
    return [m["id"] for m in (both[:1] + single[:1])]


def run(cmd, cwd=ROOT):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout, p.stderr


def report(name, code, out, err, check=None):
    ok = code == 0 and out.strip() and (check(out) if check else True)
    first = " ".join(out.split())[:110]
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {first}")
    if not ok:
        print(err[-1500:] or out[-1500:])
    return bool(ok)


def snippets():
    RUN.mkdir(parents=True, exist_ok=True)
    results = []
    for mid in test_models():
        page = (ROOT / "models" / f"{mid}.md").read_text()
        blocks = re.findall(r"```(sh|python|ts)\n(.*?)```", page, re.S)
        for lang, code in blocks:
            if lang == "python" and "client" not in code:
                continue  # a fragment, not a program
            if lang == "sh":
                code_, out, err = run(["bash", "-c", code])

                def check(o):
                    d = json.loads(o)
                    return bool(d["choices"][0]["message"]["content"])

                results.append(report(f"{mid} curl", code_, out, err, check))
            elif lang == "python":
                f = RUN / "snippet.py"
                f.write_text(code)
                results.append(report(f"{mid} python", *run([PY, str(f)])))
            else:
                f = RUN / "snippet.ts"
                f.write_text(code)
                results.append(report(f"{mid} typescript", *run(["node", str(f)])))
    return results


def examples():
    results = []
    for name in ["streaming", "tool_calling", "structured_output", "privacy_floor", "key_balance"]:
        results.append(report(f"python {name}", *run([PY, f"examples/python/{name}.py"])))
        results.append(report(f"typescript {name}", *run(["node", f"examples/typescript/{name}.ts"])))
    return results


def recipes():
    RUN.mkdir(parents=True, exist_ok=True)
    out = str(RUN / "pii-set.jsonl")
    return [
        report("cybersecurity log_triage", *run([PY, "recipes/cybersecurity/log_triage.py"])),
        report("cybersecurity detection_rule", *run([PY, "recipes/cybersecurity/detection_rule.py"])),
        # Exit code 1 only means a case got through; the harness itself ran.
        report("agent-security injection_harness", *(lambda c, o, e: (0 if c in (0, 1) else c, o, e))(
            *run([PY, "recipes/agent-security/injection_harness.py", "--cases", "3"]))),
        report("ml-research judge", *run([PY, "recipes/ml-research/judge.py"])),
        report("training-data synthetic_set", *run([PY, "recipes/training-data/synthetic_set.py", "--n", "4", "--out", out])),
    ]


if __name__ == "__main__":
    if not os.environ.get("MORSE_API_KEY"):
        sys.exit("set MORSE_API_KEY")
    what = sys.argv[1:] or ["snippets"]
    results = []
    for w in what:
        results += {"snippets": snippets, "examples": examples, "recipes": recipes}[w]()
    print(f"\n{sum(results)} of {len(results)} passed")
    sys.exit(0 if all(results) else 1)
