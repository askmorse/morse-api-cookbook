# AI & ML research

Push past the frontier of AI and ML research with models that work with you, not against you.

[judge.py](judge.py) is a pairwise LLM-as-judge for your evals. For each question it compares two answers against a rubric and returns a verdict and a reason as JSON. Every pair is judged twice with the answers swapped, and a win only counts when both orders agree, which cancels the judge's position bias.

```sh
export MORSE_API_KEY=sk_morse_...
python recipes/ml-research/judge.py                     # the sample pairs
python recipes/ml-research/judge.py my-pairs.jsonl      # {"question", "a", "b"} per line
```

Change `RUBRIC` to what your eval measures, and set `MORSE_MODEL` to compare judges.
