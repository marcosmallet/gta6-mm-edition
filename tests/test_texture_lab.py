"""Testes do laboratório de ciclo de vida com DDS sintéticos."""

import unittest

from backend.texture_bridge import BridgeError
from backend.texture_lab import TextureLab, run_lifecycle
from tests.test_texture_bridge import synthetic_dds


def variant(seed):
    raw = bytearray(synthetic_dds())
    raw[148] = seed
    return bytes(raw)


class TextureLabTest(unittest.TestCase):
    def setUp(self):
        self.lab = TextureLab()
        self.lab.load("original-1019", variant(1))
        self.lab.load("custom-1019", variant(2))
        self.lab.load("control-674", variant(3))
        self.lab.bind_slot("garment-white", "original-1019")
        self.lab.bind_slot("garment-navy", "control-674", control=True)

    def test_swap_and_restore(self):
        self.lab.swap("garment-white", "custom-1019")
        self.assertEqual(self.lab.active_texture("garment-white"), "custom-1019")
        self.assertTrue(self.lab.restore("garment-white"))
        self.assertEqual(self.lab.active_texture("garment-white"), "original-1019")

    def test_control_slot_is_immutable(self):
        with self.assertRaises(BridgeError):
            self.lab.swap("garment-navy", "custom-1019")

    def test_all_mips_served(self):
        sizes = [len(self.lab.mip("custom-1019", level)) for level in range(9)]
        self.assertEqual(sizes[0], 1024 * 1024)
        self.assertEqual(sizes[-1], 16)
        with self.assertRaises(BridgeError):
            self.lab.mip("custom-1019", 9)

    def test_repeated_load_is_cache_hit_and_conflict_rejected(self):
        again = self.lab.load("custom-1019", variant(2))
        self.assertEqual(again.loads, 2)
        with self.assertRaises(BridgeError):
            self.lab.load("custom-1019", variant(9))

    def test_invalid_dds_rejected(self):
        with self.assertRaises(BridgeError):
            self.lab.load("broken", b"DDS curto")

    def test_unload_active_rejected_then_allowed_after_restore(self):
        self.lab.swap("garment-white", "custom-1019")
        with self.assertRaises(BridgeError):
            self.lab.unload("custom-1019")
        self.lab.restore("garment-white")
        self.assertTrue(self.lab.unload("custom-1019"))

    def test_cache_budget_evicts_inactive(self):
        lab = TextureLab(cache_budget_bytes=2_000_000)
        lab.load("a", variant(1))
        lab.load("b", variant(2))
        lab.load("c", variant(3))
        self.assertGreaterEqual(lab.evictions, 1)
        self.assertLessEqual(lab.diagnostics()["resident_bytes"], 2_000_000 + 1_398_096)

    def test_lifecycle_cycles_preserve_control(self):
        report = run_lifecycle(variant(1), variant(2), variant(3), cycles=25)
        self.assertTrue(report["control_preserved"])
        self.assertTrue(report["final_state_restored"])
        self.assertEqual(report["swaps"], 25)
        self.assertEqual(report["restores"], 25)
        self.assertEqual(report["evidence"], "D")


if __name__ == "__main__":
    unittest.main()
