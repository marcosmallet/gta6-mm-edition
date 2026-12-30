"""Testes da matriz pontuada de alternativas de integração."""

import dataclasses
import unittest

from backend.integration_matrix import (
    GATE_MINIMUMS,
    WEIGHTS,
    Alternative,
    MatrixError,
    assess,
    default_alternatives,
    gap_to_gate,
    rank,
    report,
    to_markdown,
    validate,
)


def by_id(alternatives, alt_id):
    return next(a for a in alternatives if a.id == alt_id)


class IntegrationMatrixTest(unittest.TestCase):
    def setUp(self):
        self.alternatives = default_alternatives()

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(WEIGHTS.values()), 100)
        self.assertEqual(set(GATE_MINIMUMS), set(WEIGHTS))

    def test_default_alternatives_are_valid(self):
        validate(self.alternatives)  # não levanta
        self.assertEqual(len(self.alternatives), 9)

    def test_no_alternative_passes_the_native_gate(self):
        for assessment in rank(self.alternatives):
            self.assertFalse(assessment.gate_passed, assessment.id)
            self.assertTrue(assessment.gate_failures, assessment.id)
        self.assertEqual(report()["native_integration"], "not_implemented")

    def test_lab_scores_highest_but_is_not_native(self):
        ranking = rank(self.alternatives)
        self.assertEqual(ranking[0].id, "standalone-lab")
        self.assertEqual(ranking[0].scope, "local-pc")
        self.assertEqual(ranking[0].evidence, "D")
        self.assertFalse(ranking[0].gate_passed)

    def test_unverified_alternative_scores_zero(self):
        scripthook = by_id(self.alternatives, "scripthook-vi-ps5")
        self.assertEqual(scripthook.evidence, "F")
        self.assertEqual(scripthook.total, 0)

    def test_ui_image_evidence_does_not_score_as_garment(self):
        leonidaid = by_id(self.alternatives, "leonidaid")
        self.assertEqual(leonidaid.evidence, "B")
        self.assertEqual(leonidaid.scores["textura_vestuario"], 0)
        self.assertFalse(assess(leonidaid).gate_passed)

    def test_ranking_is_deterministic(self):
        first = [a.id for a in rank(self.alternatives)]
        second = [a.id for a in rank(list(reversed(self.alternatives)))]
        self.assertEqual(first, second)
        totals = [a.total for a in rank(self.alternatives)]
        self.assertEqual(totals, sorted(totals, reverse=True))

    def test_gap_to_gate_quantifies_missing_evidence(self):
        nsfs = by_id(self.alternatives, "shadowmountplus-nsfs")
        gap = gap_to_gate(nsfs)
        self.assertEqual(gap["preservacao"], 15)
        self.assertEqual(gap["restauracao"], 12)
        self.assertEqual(gap["estabilidade"], 10)
        lab = by_id(self.alternatives, "standalone-lab")
        self.assertEqual(gap_to_gate(lab)["preservacao"], 0)

    def test_score_out_of_bounds_rejected(self):
        bad = dataclasses.replace(
            self.alternatives[0],
            scores={**self.alternatives[0].scores, "alvo_versao": 21},
        )
        with self.assertRaises(MatrixError):
            validate([bad])

    def test_positive_score_without_rationale_rejected(self):
        alt = by_id(self.alternatives, "vi-patch")
        bad = dataclasses.replace(
            alt, rationale={k: v for k, v in alt.rationale.items()
                            if k != "alvo_versao"}
        )
        with self.assertRaises(MatrixError):
            validate([bad])

    def test_evidence_f_cannot_score(self):
        alt = by_id(self.alternatives, "scripthook-vi-ps5")
        scores = {criterion: 0 for criterion in WEIGHTS}
        scores["alvo_versao"] = 1
        bad = dataclasses.replace(
            alt, scores=scores, rationale={"alvo_versao": "sem prova"}
        )
        with self.assertRaises(MatrixError):
            validate([bad])

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(MatrixError):
            validate([self.alternatives[0], self.alternatives[0]])

    def test_hypothetical_full_evidence_would_pass_gate(self):
        # Só uma alternativa hipotética com tudo comprovado passa; isto
        # não eleva nenhuma alternativa real.
        scores = {
            "alvo_versao": 20,
            "textura_vestuario": 25,
            "preservacao": 15,
            "restauracao": 15,
            "estabilidade": 15,
            "documentacao_licenca": 10,
        }
        hypothetical = Alternative(
            id="hipotetica",
            display_name="Hipotética",
            scope="ps5",
            evidence="A",
            scores=scores,
            rationale={criterion: "comprovado" for criterion in scores},
            sources=("fonte-primaria",),
        )
        self.assertTrue(assess(hypothetical).gate_passed)
        self.assertEqual(
            report([hypothetical])["native_integration"], "eligible"
        )

    def test_markdown_keeps_native_state(self):
        text = to_markdown()
        self.assertIn("Integração nativa: not_implemented", text)
        self.assertIn("Laboratório gráfico independente (PC)", text)


if __name__ == "__main__":
    unittest.main()
