"""Output-length limits enforced by code (no API calls)."""
import unittest
from types import SimpleNamespace as N
from unittest import mock

import src.agents.writer as writer
import src.llm as llm
from src.agents.referee import _item_errors
from src.schemas import Evidence, Item, OrgFeedback, WriterOut

FB = "Прошу додати приклад."
TASK = "**The question.** Q?"


def item(request="Додати приклад", reason="Це уточнює критерій.", decision="revise"):
    return Item(n=1, request=request, decision=decision, reason=reason, addressee="chiron",
                evidence=Evidence(teacher_quote="додати приклад", proposal_quote=""))


class RefereeLimits(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(_item_errors(item(), FB, TASK), [])

    def test_request_over_15_words(self):
        errs = _item_errors(item(request=" ".join(["слово"] * 16)), FB, TASK)
        self.assertTrue(any("at most 15" in e for e in errs))

    def test_reason_two_sentences(self):
        errs = _item_errors(item(reason="Перше речення. Друге речення."), FB, TASK)
        self.assertTrue(any("exactly one" in e for e in errs))


class WriterLimits(unittest.TestCase):
    def run_check(self, out: WriterOut):
        got = {}

        def fake(agent, system, user, schema, check):
            got["err"] = check(out)
            return out
        with mock.patch.object(writer, "call_llm", fake):
            writer.run_writer(OrgFeedback(id="x", teacher_stance="requests_changes", feedback=FB), [item()], [])
        return got["err"]

    def test_ok(self):
        self.assertIsNone(self.run_check(WriterOut(to_chiron="- a\n- b", to_teacher="Прийнято.")))

    def test_to_chiron_over_5_lines(self):
        err = self.run_check(WriterOut(to_chiron="\n".join(f"- {i}" for i in range(6)), to_teacher="Прийнято."))
        self.assertIn("at most 5 bullets", err)

    def test_to_teacher_over_3_sentences(self):
        err = self.run_check(WriterOut(to_chiron="- a", to_teacher="Один. Два. Три. Чотири."))
        self.assertIn("at most 3", err)


class MaxTokens(unittest.TestCase):
    def test_max_tokens_passed_per_agent(self):
        sent = []

        def fake_completion(**kw):
            sent.append(kw.get("max_tokens"))
            return N(choices=[N(message=N(content='{"to_chiron": null, "to_teacher": "Ок."}'))], usage=None)
        cfg = {**llm.load_config(), "provider": "anthropic", "max_tokens": {"writer": 1500, "referee": 3500}}
        with mock.patch.object(llm, "load_config", lambda: cfg), \
             mock.patch("litellm.completion", fake_completion):
            llm.call_llm("writer", "s", "u", WriterOut)
            llm.call_llm("router", "s", "u", WriterOut)
        self.assertEqual(sent, [1500, None])


if __name__ == "__main__":
    unittest.main()
