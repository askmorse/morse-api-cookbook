# Training data

Build training sets, eval suites, and classifiers for sensitive data that other models refuse to write.

[synthetic_set.py](synthetic_set.py) builds a labelled set for a PII redaction model: realistic support messages full of made-up names, emails, phone numbers, addresses, account and card numbers, each with every entity labelled. Before an example is kept, every label is checked against the text and given character offsets, and duplicates are dropped, so the JSONL is ready for span-labelling tools, fine-tuning or an eval suite.

```sh
export MORSE_API_KEY=sk_morse_...
python recipes/training-data/synthetic_set.py                         # 6 examples to pii-set.jsonl
python recipes/training-data/synthetic_set.py --n 200 --out train.jsonl
```

One line of output:

```json
{"text": "...", "entities": [{"type": "EMAIL", "value": "...", "start": 41, "end": 62}]}
```

Change `TYPES` and the prompt for your own classes.
