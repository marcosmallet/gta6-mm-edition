"""Testes do vínculo variante 4215264C → kit/estado → drawable."""

import dataclasses
import unittest

from backend.variant_link import (
    NAVY_RECORD,
    STAGES,
    VariantLinkError,
    assess,
    control_symmetry,
    default_chain,
    to_markdown,
    validate,
)


class VariantLinkTest(unittest.TestCase):
    def setUp(self):
        self.chain = default_chain()

    def test_chain_follows_required_stages(self):
        validate(self.chain)
        self.assertEqual([link.stage for link in self.chain], list(STAGES))

    def test_known_and_unknown_counts(self):
        result = assess(self.chain)
        self.assertEqual(result["counts"], {"confirmed": 4, "candidate": 0, "unknown": 3})
        self.assertFalse(result["native_ready"])
        stages = [b.split(":")[0] for b in result["blockers"]]
        self.assertEqual(stages, ["kit_state", "drawable", "lod_slots_shader_uv"])

    def test_target_and_control_preserved(self):
        result = assess(self.chain)
        self.assertEqual(result["target"]["entry"], 1019)
        self.assertEqual(result["target"]["control_entry"], 674)
        self.assertEqual(result["target"]["item"], "4215264C")

    def test_unknown_link_cannot_have_target(self):
        bad = list(self.chain)
        bad[3] = dataclasses.replace(bad[3], target_node="kit:inventado")
        with self.assertRaises(VariantLinkError):
            validate(bad)

    def test_local_chain_cannot_claim_console_evidence(self):
        for level in ("A", "B", "C"):
            bad = list(self.chain)
            bad[0] = dataclasses.replace(bad[0], evidence=level)
            with self.assertRaises(VariantLinkError):
                validate(bad)

    def test_candidate_requires_justification(self):
        bad = list(self.chain)
        bad[4] = dataclasses.replace(
            bad[4], evidence="E", target_node="drawable:candidato", notes=""
        )
        with self.assertRaises(VariantLinkError):
            validate(bad)
        ok = list(self.chain)
        ok[4] = dataclasses.replace(
            ok[4],
            evidence="E",
            target_node="drawable:candidato",
            notes="Nome de família em outro registro; vínculo não demonstrado.",
        )
        validate(ok)
        self.assertFalse(assess(ok)["native_ready"])

    def test_confirmed_requires_target_and_source(self):
        bad = list(self.chain)
        bad[0] = dataclasses.replace(bad[0], target_node=None)
        with self.assertRaises(VariantLinkError):
            validate(bad)
        bad = list(self.chain)
        bad[0] = dataclasses.replace(bad[0], source=" ")
        with self.assertRaises(VariantLinkError):
            validate(bad)

    def test_stage_order_enforced(self):
        with self.assertRaises(VariantLinkError):
            validate(list(reversed(self.chain)))

    def test_control_symmetry_only_id_and_texture_differ(self):
        result = control_symmetry()
        self.assertTrue(result["symmetric"])
        self.assertEqual(result["diffs"], ["record_id", "texture_hash"])

    def test_control_symmetry_detects_extra_diff(self):
        navy = {**NAVY_RECORD, "uv": 0}
        self.assertFalse(control_symmetry(navy=navy)["symmetric"])
        with self.assertRaises(VariantLinkError):
            control_symmetry(navy={"record_id": "99DDD0B0"})

    def test_all_confirmed_chain_would_be_ready(self):
        chain = [
            dataclasses.replace(
                link,
                evidence="D",
                target_node=link.target_node or f"{link.stage}:confirmado",
            )
            for link in self.chain
        ]
        self.assertTrue(assess(chain)["native_ready"])

    def test_markdown_reports_blockers_without_elevating(self):
        md = to_markdown(self.chain)
        self.assertIn("4215264C", md)
        self.assertIn("Pronto para integração nativa: não", md)
        self.assertIn("kit_state", md)
        self.assertIn("controle 674", md)


if __name__ == "__main__":
    unittest.main()
