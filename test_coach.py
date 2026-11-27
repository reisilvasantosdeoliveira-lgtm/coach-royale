import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from coach_snapshot import recommend_snapshot
from merge_history import MergeHistory

try:
    import cv2
    import numpy as np
    from merge_tactics_coach import (
        MergeAdvisor, SLOT_X, badge, budget_digit, choose, match, phase_signature, portrait,
    )
except ImportError:
    cv2 = None


class SnapshotTests(unittest.TestCase):
    def test_demo_defends_with_cannon(self):
        path = Path(__file__).with_name("exemplo-1x1.json")
        result = recommend_snapshot(json.loads(path.read_text(encoding="utf-8")))
        self.assertEqual((result["acao"], result["carta"]), ("jogar", "Canhão"))

    def test_unknown_elixir_holds(self):
        self.assertEqual(recommend_snapshot({"elixir": None})["acao"], "segurar")

    def test_history_saves_recognized_offer_and_deduplicates(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "record.jsonl"
            history = MergeHistory(path)
            history.observe(None, "Aguardando", 0)
            self.assertFalse(path.exists())
            state = ("loja", (("Tropa de teste", 2, True),), 3,
                     ("Tropa de teste", 2, True))
            history.observe(state, "Dica de teste", 1)
            history.observe(state, "Dica de teste", 2)
            history.finish("teste")
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([row["evento"] for row in rows],
                             ["inicio_observado", "quadro", "fim_observado"])
            self.assertEqual(rows[1]["escolha"], "Tropa de teste")


@unittest.skipIf(cv2 is None, "OpenCV e NumPy não instalados")
class VisionTests(unittest.TestCase):
    def test_choose_respects_elixir_and_merge(self):
        offers = (("A", 3, True), ("B", 1, False), ("C", 5, True))
        self.assertEqual(choose(offers, 4), offers[0])
        self.assertIsNone(choose(offers, 2))
        self.assertIsNone(choose(offers, None))

    def test_ambiguous_patterns_do_not_match(self):
        pattern = np.array([[15, 90], [170, 210]], dtype=np.uint8)
        self.assertEqual(match(pattern, {"A": pattern}, .84, .09), "A")
        self.assertIsNone(match(pattern, {"A": pattern, "B": pattern}, .84, .09))

    def test_invalid_image_is_rejected(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.npz"
            np.savez(path)
            self.assertIsNone(MergeAdvisor(path).read(b"not an image"))

    def test_synthetic_shop_reads_offer_and_budget(self):
        frame = np.zeros((960, 540, 3), dtype=np.uint8)
        generator = np.random.default_rng(27)
        x = SLOT_X[0]
        frame[133:148:2, 15:108:3] = (95, 145, 215)
        frame[855:900, x + 20:x + 65] = generator.integers(20, 230, (45, 45, 3), dtype=np.uint8)
        frame[836:859, x:x + 22] = generator.integers(20, 230, (23, 22, 3), dtype=np.uint8)
        frame[895:921, 423:449] = generator.integers(20, 230, (26, 26, 3), dtype=np.uint8)
        frame[831:839, x + 67:x + 76] = (20, 225, 20)
        with TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.npz"
            np.savez(path, **{
                "phase:loja": phase_signature(frame),
                "card:Tropa de teste": portrait(frame, x),
                "cost:0:2": badge(frame, x),
                "budget:5": budget_digit(frame),
            })
            ok, png = cv2.imencode(".png", frame)
            self.assertTrue(ok)
            offer = ("Tropa de teste", 2, True)
            self.assertEqual(MergeAdvisor(path).read(png.tobytes()), ("loja", (offer,), 5, offer))
