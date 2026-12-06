# zudyog-two-agents

Two AI agents that work together on your own computer, using [Ollama](https://ollama.com) and Python. No API key.

- **Writer** agent: has two tools (`list_notes`, `read_note`). It reads a note and writes an answer.
- **Checker** agent: has **no** tools. Our code hands it the question, the note and the draft. It replies `OK` or `FIX: ...`.
- Our code passes the messages between them and stops after 3 drafts (`MAX_ROUNDS`).

Part of the zUdyog "Agentic AI" build-along series (Hindi/Hinglish videos): https://www.zudyog.com

## Run it

```bash
ollama pull qwen3            # about 5 GB, once. Keep Ollama running.
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python agents.py             # default question about notes/trip-plan.txt
python agents.py qwen3 "What is on the shopping list?"
pytest -q                    # 13 tests, a fake model: no Ollama needed
```

## What we saw (macOS, qwen3, default question, 10 real runs of the final code)

- The correct answer is 4300 rupees (2 nights x 800 + 1200 + 3 days x 500).
- In 9 of 10 runs the writer's FIRST draft was wrong: 3800 rupees (it added 800 + 800 + 1200 + 500 + 500 instead of multiplying the food price by 3 days). The checker answered `FIX` and explained the right sum in all 9. In the 10th run the first draft was a longer, multi-line answer that we did not inspect; the checker answered `FIX` (with a mistaken reason: "food for 2 days").
- 9 of 10 runs ended with a correct draft and `OK`. 1 of 10 ended without a confirmation: the checker kept answering `FIX`, so the code stopped after 3 drafts and said so.
- The same model plays both agents, so the checker shares the writer's weaknesses. Two agents are not a guarantee.
- Earlier versions of the note (with a `Budget` line, or without the number of nights) made the checker confused: it confirmed 0 of 5 runs. We changed the note, not the model. In an earlier round of 8 runs with the note as it is now, 5 ended `OK` and 2 did not; so expect some runs not to be confirmed.
- Not verified: other models, and why the checker sometimes keeps saying `FIX` on a correct draft.

## Limits

- Only qwen3 was tried. Windows and Linux were not tested.
- The checker is a judgment of a language model, not a proof. For maths, use code.
- `read_note` accepts only a file name inside `notes/` (no folders), but this is not a full sandbox: see the zudyog-sandbox-agent repo for a real path check.

MIT licence.
