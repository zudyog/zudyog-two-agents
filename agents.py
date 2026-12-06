"""Two agents on your own computer, using Ollama (no API key).

The WRITER has tools: it reads a note and writes an answer.
The CHECKER has no tools: it gets the question, the note and the draft, and says OK or FIX.
Our code passes messages between them and stops after MAX_ROUNDS."""
import json
import sys

from ollama import chat

from tools import AVAILABLE, TOOLS, read_note

DEFAULT_MODEL = "qwen3"
DEFAULT_QUESTION = "What is the total cost of the Goa trip (stay, travel and food together)? Show the sum."
DEFAULT_NOTE = "trip-plan.txt"
MAX_CALLS = 6    # tool calls the writer may make in one draft
MAX_ROUNDS = 3   # drafts: the first one plus at most two fixes

WRITER_RULES = "You answer questions using the notes. Read the note with the tools first. Answer in 2-4 short sentences. Use only numbers from the note."
CHECKER_RULES = ("You check a draft answer against the note. Check only the numbers and the arithmetic; ignore style and extra remarks. "
                 "If every number in the draft is right for the question, reply with only the word OK. "
                 "Otherwise reply with one line starting with 'FIX: ' that says what is wrong.")


def run_tool(name, args):
    """Run one tool call. A wrong tool name or wrong arguments come back as text, not as a crash."""
    if name not in AVAILABLE:
        return f"Unknown tool: {name}"
    try:
        return str(AVAILABLE[name](**args))
    except Exception as error:
        return f"The tool failed: {error}"


def run_writer(messages, model=DEFAULT_MODEL, chat_fn=chat, log=print):
    """The writer agent: its own rules, its own tools. Returns the draft text."""
    for _ in range(MAX_CALLS):
        response = chat_fn(model=model, messages=messages, tools=TOOLS, think=False)
        messages.append(response.message)
        if not response.message.tool_calls:
            return (response.message.content or "").strip()
        for call in response.message.tool_calls:
            name, args = call.function.name, call.function.arguments
            result = run_tool(name, args)
            log(f"  writer tool: {name}({json.dumps(args)})")
            messages.append({"role": "tool", "tool_name": name, "content": result})
    return "Stopped: too many tool calls."


def run_checker(question, note_text, draft, model=DEFAULT_MODEL, chat_fn=chat):
    """The checker agent: no tools. Returns (ok, reply). Anything that does not start with OK counts as a problem."""
    prompt = f"Question: {question}\n\nNote:\n{note_text}\n\nDraft answer:\n{draft}"
    response = chat_fn(model=model, messages=[{"role": "system", "content": CHECKER_RULES}, {"role": "user", "content": prompt}], think=False)
    reply = (response.message.content or "").strip()
    return reply.rstrip(".! ").upper() == "OK", reply     # only a bare OK counts: "OK, but ..." or "FIX: ... OK" does not


def looks_cut_off(draft):
    """A draft that is empty or ends with a colon was cut off. We do not even ask the checker: a small model may approve it."""
    return not draft.strip() or draft.rstrip().endswith(":")


def run_pair(question=DEFAULT_QUESTION, note=DEFAULT_NOTE, model=DEFAULT_MODEL, chat_fn=chat, log=print):
    """Writer drafts, checker judges, the writer fixes, up to MAX_ROUNDS drafts. Returns (answer, checked_ok)."""
    note_text = read_note(note)   # our code reads the note for the checker, so the checker never trusts the writer's copy
    if note_text.startswith(("No such note", "Blocked", "Could not read")):
        return note_text, False
    messages = [{"role": "system", "content": WRITER_RULES}, {"role": "user", "content": f"{question} (The note is {note}.)"}]
    draft = ""
    for round_number in range(1, MAX_ROUNDS + 1):
        draft = run_writer(messages, model, chat_fn, log)
        log(f"round {round_number} draft: {draft}")
        if looks_cut_off(draft):
            ok, reply = False, "FIX: the draft is cut off. Write the complete answer with the final number."
        else:
            ok, reply = run_checker(question, note_text, draft, model, chat_fn)
        log(f"round {round_number} checker: {reply}")
        if ok:
            return draft, True
        messages.append({"role": "user", "content": f"The checker says: {reply}\nWrite a corrected answer."})
    return draft, False


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
    question = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_QUESTION
    answer, ok = run_pair(question, model=model)
    print("answer:", answer)
    print("checked: " + ("OK" if ok else "NOT confirmed after the last round"))
