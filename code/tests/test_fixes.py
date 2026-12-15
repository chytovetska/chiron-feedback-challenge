"""Tests for (a) task-label normalization in the Router and (b) empty feedback handling.
Run from code/:  python -m unittest discover tests
No API calls: model calls are replaced by stubs that fail the test if reached."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import src.agents.router as router
import src.pipeline as pipeline
import src.store as store
from src.schemas import RouterOut
from src.text import find_label, is_verbatim, norm_label

STRUCT = {"title": "T", "question": "Q"}
TASK_MD = "# ChironTest9-A05 · Demo\n\nChironTest9 · Course\n\n**The question.** Q?\n"


class LabelNormalization(unittest.TestCase):
    def test_norm_label_variants(self):
        for s in ["A02", "A2", "a02", "А02", "а02", "A 02", "А 2", " a  002 "]:
            self.assertEqual(norm_label(s), "A2", s)
        self.assertNotEqual(norm_label("A12"), norm_label("A2"))
        self.assertNotEqual(norm_label("B2"), norm_label("A2"))

    def test_find_label_cyrillic_and_spacing(self):
        fb = "Спершу загальне.\n\nА01. Ні.\n\nА02. Перевірила.\n\nA 04: ок"
        self.assertEqual(find_label(fb, "ChironTest6-A02"), "А02")    # Cyrillic А kept as in the file
        self.assertEqual(find_label(fb, "ChironTest6-A04"), "A 04")
        self.assertIsNone(find_label(fb, "ChironTest6-A05"))

    def test_find_label_ignores_conjunction(self):
        self.assertIsNone(find_label("Здача за тиждень, а 2 тижні на захист.", "ChironTest6-A02"))
        self.assertIsNone(find_label("A021 is another task", "ChironTest6-A02"))

    def test_verbatim_check_folds_homoglyphs(self):
        # model writes Latin A where the file has Cyrillic А: still verbatim
        self.assertTrue(is_verbatim("A02. Перевірила", "А02. Перевірила на своєму районі."))

    def test_router_passes_label_found_by_code(self):
        fb = "Загальне: все в браузері.\n\nА02. Додайте рядок у звіт.\n\nА04. Ні."
        seen = {}

        def fake_call(agent, system, user, schema, check):
            seen["user"] = user
            out = RouterOut(teacher_stance="requests_changes",
                            fragments=["А02. Додайте рядок у звіт."], teacher_quote="Додайте рядок у звіт.")
            self.assertIsNone(check(out))
            return out

        with mock.patch.object(router, "call_llm", fake_call):
            org = router.run_router(fb, STRUCT, "ChironTest6-A02", cut=True)
        self.assertIn("<task_label_in_feedback>А02</task_label_in_feedback>", seen["user"])
        self.assertEqual(org.feedback, "А02. Додайте рядок у звіт.")

        with mock.patch.object(router, "call_llm", fake_call):
            router.run_router(fb, STRUCT, "ChironTest6-A07", cut=True)
        self.assertIn("<task_label_in_feedback>not found</task_label_in_feedback>", seen["user"])


class EmptyFeedback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(store, "out_root", lambda: Path(self.tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

        def no_llm(*a, **k):
            raise AssertionError("a model must not be called for empty feedback")
        for name in ("run_router", "run_pillar", "run_jury", "run_writer", "referee_direct",
                     "referee_item", "run_extractor"):
            p = mock.patch.object(pipeline, name, no_llm)
            p.start()
            self.addCleanup(p.stop)

    def check(self, feedback: str):
        org = pipeline.process("ChironTest9-A05", TASK_MD, feedback, "direct", cut=True)
        self.assertEqual(org.teacher_stance, "requests_changes")
        self.assertEqual(len(org.items), 1)
        it = org.items[0]
        self.assertEqual((it.n, it.decision, it.addressee), (1, "clarify", "teacher"))
        self.assertIsNone(org.to_chiron)
        self.assertTrue(org.to_teacher.strip())
        res = Path(self.tmp.name) / "results" / "direct" / "ChironTest9-A05.json"
        self.assertTrue(res.exists())

    def test_empty(self):
        self.check("")

    def test_whitespace_only(self):
        self.check(" \n\t\n  ")


if __name__ == "__main__":
    unittest.main()
