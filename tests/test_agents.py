"""Tests run with a fake model: no Ollama and no internet needed."""
from types import SimpleNamespace

import agents
import tools


def msg(content="", calls=None):
    return SimpleNamespace(message=SimpleNamespace(content=content, tool_calls=calls, role="assistant"))


def tool_call(name, args):
    return SimpleNamespace(function=SimpleNamespace(name=name, arguments=args))


class Fake:
    """Hands out prepared replies in order and remembers what it was asked."""
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def __call__(self, **kwargs):
        self.seen.append(kwargs)
        return self.replies.pop(0)


def last_dict(messages):
    """The model's own replies are objects, ours are dicts: pick the last message we wrote."""
    return [m for m in messages if isinstance(m, dict)][-1]


def quiet(_text):
    pass


def test_read_note_works_and_blocks_folders():
    assert "Goa" in tools.read_note("trip-plan.txt")
    assert tools.read_note("../agents.py").startswith("Blocked")
    assert tools.read_note("/etc/hosts").startswith("Blocked")
    assert tools.read_note("nope.txt") == "No such note: nope.txt"
    assert tools.read_note(5).startswith("Blocked")


def test_list_notes():
    assert "trip-plan.txt" in tools.list_notes()


def test_run_tool_wrong_name_and_arguments_do_not_crash():
    assert agents.run_tool("delete_everything", {}).startswith("Unknown tool")
    assert agents.run_tool("read_note", {"wrong": 1}).startswith("The tool failed")


def test_writer_reads_the_note_then_answers():
    fake = Fake(msg(calls=[tool_call("read_note", {"name": "trip-plan.txt"})]), msg("4300 rupees"))
    draft = agents.run_writer([{"role": "user", "content": "cost?"}], chat_fn=fake, log=quiet)
    assert draft == "4300 rupees"
    assert "Goa" in last_dict(fake.seen[1]["messages"])["content"]      # the tool result went back to the model


def test_writer_stops_after_too_many_tool_calls():
    loop = [msg(calls=[tool_call("list_notes", {})]) for _ in range(agents.MAX_CALLS)]
    assert agents.run_writer([], chat_fn=Fake(*loop), log=quiet) == "Stopped: too many tool calls."


def test_checker_has_no_tools_and_ok_is_parsed():
    fake = Fake(msg("OK"))
    ok, reply = agents.run_checker("q", "note", "draft", chat_fn=fake)
    assert ok and reply == "OK"
    assert "tools" not in fake.seen[0]


def test_checker_fix_and_contradictory_reply_are_not_ok():
    assert agents.run_checker("q", "n", "d", chat_fn=Fake(msg("FIX: wrong sum")))[0] is False
    assert agents.run_checker("q", "n", "d", chat_fn=Fake(msg("FIX: it is fine. OK")))[0] is False
    assert agents.run_checker("q", "n", "d", chat_fn=Fake(msg(None)))[0] is False


def test_pair_fixes_after_a_fix_reply():
    fake = Fake(msg("3800 rupees"), msg("FIX: stay is 2 nights"), msg("4300 rupees"), msg("OK"))
    answer, ok = agents.run_pair(chat_fn=fake, log=quiet)
    assert (answer, ok) == ("4300 rupees", True)
    assert "FIX: stay is 2 nights" in last_dict(fake.seen[2]["messages"])["content"]    # the writer was told what to fix


def test_pair_gives_up_after_max_rounds_and_says_so():
    replies = []
    for _ in range(agents.MAX_ROUNDS):
        replies += [msg("draft"), msg("FIX: still wrong")]
    answer, ok = agents.run_pair(chat_fn=Fake(*replies), log=quiet)
    assert answer == "draft" and ok is False


def test_only_a_bare_ok_counts():
    for reply in ("OK", "ok.", "OK!"):
        assert agents.run_checker("q", "n", "d", chat_fn=Fake(msg(reply)))[0] is True
    for reply in ("OK, but the sum is wrong", "OKAY", "FIX: wrong. OK", ""):
        assert agents.run_checker("q", "n", "d", chat_fn=Fake(msg(reply)))[0] is False


def test_cut_off_draft_is_not_sent_to_the_checker():
    fake = Fake(msg("The total cost is calculated as follows:"), msg("4300 rupees"), msg("OK"))
    answer, ok = agents.run_pair(chat_fn=fake, log=quiet)
    assert (answer, ok) == ("4300 rupees", True)
    assert len(fake.seen) == 3        # writer, writer, checker: the cut-off draft never reached the checker


def test_missing_note_stops_with_a_message():
    answer, ok = agents.run_pair(note="nope.txt", chat_fn=Fake(), log=quiet)
    assert ok is False and answer.startswith("No such note")


def test_empty_writer_reply_does_not_crash():
    fake = Fake(msg(None), msg("4300 rupees"), msg("OK"))
    assert agents.run_pair(chat_fn=fake, log=quiet) == ("4300 rupees", True)
