"""Testes de preset/paleta/canais (780E8D12 × 99DDD0B0), fixtures sintéticas."""

import dataclasses

import pytest

from backend import material_preset as mp


def test_only_slot4_editable_and_exclusive():
    assert mp.assess()["editable_slots"] == [4]
    assert mp.SLOTS[4].distinct_keys == 1


def test_shared_slots_never_editable():
    assert all(not s.editable and s.distinct_keys > 1 for s in mp.SLOTS[:4])


def test_validate_rejects_editable_shared_slot():
    slots = (dataclasses.replace(mp.SLOTS[0], editable=True), *mp.SLOTS[1:])
    with pytest.raises(mp.MaterialPresetError):
        mp.validate(slots=slots)


def test_mask_flags_diff_bits():
    diff = mp.diff_variants()
    assert diff["mask_flags"] == ["F2", "C0"]
    assert diff["mask_flags_xor"] == "32"
    assert diff["mask_flags_diff_bits"] == [1, 4, 5]


def test_layer_records_identical_except_id_and_texture():
    diff = mp.diff_variants()
    assert diff["records"] == ["780E8D12", "99DDD0B0"]
    assert diff["layer_records_identical_except"] == ["record_id", "texture_hash"]


def test_control_aux_slots_zeroed_white_present():
    for slot in mp.SLOTS[:4]:
        assert slot.control_texture == slot.control_tint == "0"
        assert slot.white_texture != "0" and slot.white_tint != "0"


def test_slot4_tint_zero_both_variants():
    assert mp.diff_variants()["slot4_tint_zero_both"] is True


def test_garment_preset_unknown_blocks_color_prediction():
    result = mp.assess()
    assert result["diff"]["garment_preset"] == "unknown (F)"
    assert result["color_predictable"] is False
    assert mp.VARIANTS["white"]["garment_preset"] is None


def test_overlay_preset_empty_is_not_garment_preset():
    assert mp.diff_variants()["overlay_preset_empty_both"] is True
    assert mp.VARIANTS["control"]["overlay_preset"] == ""


def test_hypotheses_never_claim_d_and_have_falsification():
    for hyp in mp.HYPOTHESES:
        assert hyp.evidence in ("E", "F")
        assert hyp.basis.strip() and hyp.falsification_test.strip()


def test_validate_rejects_hypothesis_claiming_d():
    hyp = dataclasses.replace(mp.HYPOTHESES[0], evidence="D")
    with pytest.raises(mp.MaterialPresetError):
        mp.validate(hypotheses=(hyp,))


def test_channel_facts_aux_red_only():
    assert mp.CHANNEL_FACTS["aux_red_only_slots"] == (0, 1, 3)
    assert mp.CHANNEL_FACTS["print_rgb_full_range"] is True


def test_markdown_mentions_records_and_unknown_preset():
    text = mp.to_markdown()
    assert "780E8D12" in text and "99DDD0B0" in text
    assert "GarmentPreset" in text and "não" in text
