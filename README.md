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
pytest -q                    # 9 tests, a fake model: no Ollama needed
```

## What we saw (macOS, qwen3, 8 real runs of the default question)

- The correct answer is 4300 rupees (2 nights x 800 + 1200 + 3 days x 500).
- In 7 of 8 runs the writer's FIRST draft was wrong (3800 rupees, it added the nightly price and the daily food price once each instead of multiplying); the checker answered `FIX` all 7 times.
- 5 of 8 runs ended with a correct draft and `OK`. 2 of 8 ended without a confirmation: the checker kept answering `FIX` although the draft was right, so the code stopped after 3 rounds and said so.
- 1 of 8 runs: the writer's draft was cut off ("... as follows:") and the checker still said `OK`. A checker can approve a bad draft.
- The same model plays both agents, so the checker shares the writer's weaknesses. Two agents are not a guarantee. Earlier versions of the note (with a `Budget` line, or "3 days" for the hostel nights) made the checker confused: 0 of 5 runs confirmed. We changed the note, not the model.

## Limits

- Only qwen3 was tried. Windows and Linux were not tested.
- The checker is a judgment of a language model, not a proof. For maths, use code.
- `read_note` accepts only a file name inside `notes/` (no folders), but this is not a full sandbox: see the zudyog-sandbox-agent repo for a real path check.

MIT licence.
