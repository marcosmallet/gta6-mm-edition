"""Testes MaskFlags × máscaras + marcadores, fixtures sintéticas."""

import pytest

from backend import mask_flags as mf


def synthetic_rows(n=40, mapping=(1, 4, 5, 0)):
    rows = []
    for i in range(n):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate(mapping):
            if present[slot]:
                flags |= 1 << bit
            else:
                flags &= ~(1 << bit)
        textures = [f"AUX{s}" if present[s] else "0" for s in range(4)]
        rows.append(mf.make_row(f"K{i:03d}", flags, [*textures, "PRINT"]))
    return rows


def test_known_rows_white_control():
    white, control = mf.KNOWN_ROWS
    assert (white.mask_flags, white.aux_count) == (0xF2, 4)
    assert (control.mask_flags, control.aux_count) == (0xC0, 0)
    assert white.slot4_present and control.slot4_present


def test_known_rows_insufficient_never_elevates():
    result = mf.assess()
    assert result["correlation"]["verdict"] == "insufficient_data"
    assert result["correlation"]["evidence"] == "E"
    assert result["real_table_in_repo"] is False
    assert result["native_ready"] is False


def test_perfect_mapping_is_only_candidate_for_d():
    corr = mf.correlate(synthetic_rows())
    assert corr["verdict"] == "mapping_consistent_candidate_for_d"
    assert corr["candidate_for_d"] is True
    assert corr["evidence"] == "E"  # revisão humana ainda exigida
    assert corr["best_mapping"]["accuracy"] == 1.0
    assert corr["best_mapping"]["bit_for_slot"] == [1, 4, 5, 0]


def test_rare_slots_do_not_fake_candidate():
    # Slot raro infla a acurácia bruta (23/12/2026): 96% sem
    # auxiliar e flags constantes davam 0,99 e candidate_for_d
    # sem sinal nenhum. Sem suporte das duas classes por slot e
    # sem acurácia balanceada no limiar, não há candidato.
    rows = [mf.make_row(f"K{i:03d}", 0xC0,
                        ["AUX" if i < 4 else "0", "0", "0", "0",
                         "PRINT"])
            for i in range(100)]
    corr = mf.correlate(rows)
    assert corr["best_mapping"]["accuracy"] >= 0.95
    assert corr["best_mapping"]["baseline_accuracy"] >= 0.95
    assert corr["verdict"] == "insufficient_slot_support"
    assert corr["candidate_for_d"] is False
    assert corr["evidence"] == "E"


def test_imbalanced_true_mapping_still_candidate():
    # Desbalanceado mas com suporte: presença rara por slot,
    # mapeamento verdadeiro perfeito segue candidato (só D após
    # revisão humana), com balanceada 1,0 acima do baseline.
    mapping = (1, 4, 5, 0)
    rows = []
    for i in range(200):
        present = [i % (s + 2) == 0 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate(mapping):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        textures = [f"AUX{s}" if present[s] else "0"
                    for s in range(4)]
        rows.append(mf.make_row(f"K{i:03d}", flags,
                                [*textures, "PRINT"]))
    corr = mf.correlate(rows)
    assert corr["verdict"] == "mapping_consistent_candidate_for_d"
    assert corr["best_mapping"]["bit_for_slot"] == [1, 4, 5, 0]
    assert corr["best_mapping"]["balanced_accuracy"] == 1.0
    assert corr["best_mapping"]["baseline_accuracy"] < 1.0
    assert all(s["present"] >= mf.MIN_SLOT_CLASS_ROWS
               and s["absent"] >= mf.MIN_SLOT_CLASS_ROWS
               for s in corr["best_mapping"]["slot_support"])


def test_random_flags_falsify_simple_mapping():
    patterns = [["A", "0", "A", "0", "P"], ["0", "A", "0", "A", "P"],
                ["A", "A", "A", "0", "P"], ["0", "0", "0", "0", "P"]]
    rows = [mf.make_row(f"R{i}", 0xFF if i % 2 else 0x00,
                        patterns[i % 4]) for i in range(60)]
    corr = mf.correlate(rows)
    assert corr["verdict"] == "simple_bit_slot_mapping_falsified"
    assert corr["best_mapping"]["counterexample_count"] > 0
    assert "counterexample_keys" not in corr["best_mapping"]


def test_parse_flags_hex_and_decimal():
    assert mf.parse_flags("F2") == mf.parse_flags("0xF2") == 0xF2
    assert mf.parse_flags("192") == 0xC0
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags("ZZ")
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags(256)


def test_load_rows_json_and_csv():
    rows = mf.load_rows(
        '[{"key":"A","mask_flags":"F2",'
        '"mask_textures":["a","b","c","d","e"]}]')
    assert rows[0].aux_count == 4
    rows = mf.load_rows("key,mask_flags,mask_textures\n"
                        "B,C0,0;0;0;0;PRINT\n")
    assert rows[0].aux_count == 0 and rows[0].slot4_present


def test_hex_column_digit_only_flags_are_hex_not_decimal():
    # Coluna MaskFlags exportada em hex: "F2"/"A0" têm letra,
    # mas "10"/"42" só têm dígitos e eram lidos como decimal,
    # deslocando os bits. Mapeamento perfeito bits 4-7 -> slots
    # 0-3 (48 linhas) saía falsificado (acurácia 0,78).
    import itertools
    import json
    records = []
    for i, combo in enumerate(itertools.product([0, 1], repeat=4)):
        for rep in range(3):
            flags = sum(b << (4 + s) for s, b in enumerate(combo))
            textures = [f"{0xABC000 + s:X}" if b else "0"
                        for s, b in enumerate(combo)]
            records.append({
                "key": f"{0x1000 + 3 * i + rep:X}",
                "mask_flags": f"{flags:02X}",
                "mask_textures": textures + ["670891C1CAFD29E3"]})
    rows = mf.load_rows(json.dumps(records))
    assert {r.mask_flags for r in rows} == {
        sum(b << (4 + s) for s, b in enumerate(combo))
        for combo in itertools.product([0, 1], repeat=4)}
    corr = mf.correlate(rows)
    assert corr["verdict"] == "mapping_consistent_candidate_for_d"
    assert corr["best_mapping"]["bit_for_slot"] == [4, 5, 6, 7]
    # Coluna só decimal continua decimal; valor isolado também.
    rows = mf.load_rows("key,mask_flags,mask_textures\n"
                        "B,192,0;0;0;0;PRINT\n"
                        "C,16,0;0;0;0;PRINT\n")
    assert [r.mask_flags for r in rows] == [192, 16]
    assert mf.parse_flags("192") == 0xC0


def test_row_validation():
    with pytest.raises(mf.MaskFlagsError):
        mf.make_row("X", 0, ["a", "b"])
    with pytest.raises(mf.MaskFlagsError):
        mf.correlate([mf.KNOWN_ROWS[0], mf.KNOWN_ROWS[0]])


def test_popcount_pearson_and_distribution():
    corr = mf.correlate(synthetic_rows())
    assert corr["rows"] == 40
    assert sum(corr["aux_count_distribution"].values()) == 40
    assert corr["popcount_vs_aux_pearson"] is not None
    assert len(corr["per_bit"]) == 8


def test_marker_grid_pure_patches_slot4_only():
    marker = mf.marker_grid(60)
    assert marker["slot"] == 4 and marker["editable_slot_only"] is True
    assert marker["control_entry_untouched"] == 674
    rgba = marker["rgba"]
    assert len(rgba) == 60 * 60 * 4
    assert tuple(rgba[0:4]) == (255, 0, 0, 255)  # red, canto sup. esq.
    assert set(rgba[3::4]) == {255}
    assert mf.marker_grid(60)["sha256"] == marker["sha256"]


def test_marker_rejects_bad_size():
    with pytest.raises(mf.MaskFlagsError):
        mf.marker_grid(7)


def test_markdown_states_limits():
    text = mf.to_markdown()
    assert "11.171" in text and "native_ready=false" in text
    assert "insufficient_data" in text


def test_correlated_bits_are_ambiguous_not_candidate():
    # Flags só 0xF0/0x00: 24 permutações perfeitas empatam e o
    # bit_for_slot escolhido é arbitrário — consistente, mas sem
    # identificabilidade, logo sem candidate_for_d.
    rows = []
    for i in range(50):
        rows.append(mf.make_row(f"A{i}", 0xF0,
                                ["a", "b", "c", "d", "PRINT"]))
        rows.append(mf.make_row(f"B{i}", 0x00,
                                ["0", "0", "0", "0", "PRINT"]))
    corr = mf.correlate(rows)
    assert corr["best_mapping"]["accuracy"] == 1.0
    assert corr["best_mapping"]["equivalent_mappings"] == 24
    assert corr["best_mapping"]["ambiguous_bits_for_slot"] == \
        [[4, 5, 6, 7]] * 4
    assert corr["verdict"] == "mapping_consistent_ambiguous"
    assert corr["candidate_for_d"] is False
    assert corr["evidence"] == "E"


def test_weak_slot_hidden_by_mean_is_not_candidate():
    # Slots 0-2 perfeitos e slot 3 com balanceada 0,80 (erra
    # 20% das duas classes): média e bruta dão 0,95 e o veredito
    # era candidate_for_d escondendo o slot fraco.
    rows = []
    for i in range(200):
        present = [bool((i >> s) & 1) for s in range(3)] + [i < 100]
        bit3 = i < 80 or 100 <= i < 120
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            on = bit3 if slot == 3 else present[slot]
            flags = flags | (1 << bit) if on else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"K{i}", flags,
            [f"A{s}" if present[s] else "0" for s in range(4)]
            + ["PRINT"]))
    corr = mf.correlate(rows)
    assert corr["best_mapping"]["accuracy"] == 0.95
    assert corr["best_mapping"]["balanced_accuracy"] == 0.95
    assert corr["best_mapping"]["slot_balanced_accuracy"] == \
        [1.0, 1.0, 1.0, 0.8]
    assert corr["best_mapping"]["min_slot_balanced_accuracy"] == 0.8
    assert corr["best_mapping"]["counterexample_count"] == 40
    assert corr["verdict"] == "mapping_consistent_weak_slot"
    assert corr["candidate_for_d"] is False
    assert corr["evidence"] == "E"


def test_rival_mapping_passing_gates_is_ambiguous_not_candidate():
    # Bits 1 (slot 0) e 4 (slot 1) discordam em só 4 de 200
    # linhas: o mapeamento verdadeiro é perfeito e único no
    # topo, mas a troca 1<->4 também passa em todos os portões
    # (balanceada 0,99, pior slot 0,98). A identificação
    # repousaria em 4 linhas — ambíguo, sem candidate_for_d.
    rows = []
    for i in range(200):
        p0 = i % 2 == 0
        present = [p0, p0 if i >= 4 else not p0,
                   (i // 2) % 2 == 0, (i // 4) % 2 == 0]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"K{i}", flags,
            [f"A{s}" if present[s] else "0" for s in range(4)]
            + ["PRINT"]))
    corr = mf.correlate(rows)
    assert corr["best_mapping"]["accuracy"] == 1.0
    assert corr["best_mapping"]["equivalent_mappings"] == 1
    assert corr["best_mapping"]["passing_mappings"] == 2
    assert corr["best_mapping"]["ambiguous_bits_for_slot"] == \
        [[1, 4], [1, 4], [5], [0]]
    assert corr["verdict"] == "mapping_consistent_ambiguous"
    assert corr["candidate_for_d"] is False
    assert corr["evidence"] == "E"


def test_zero_hash_sentinel_is_absent_not_present():
    # Campo de hash de 64 bits exportado como 16 dígitos: a
    # ausência sai como "0000000000000000" (ou 0x...0/null), não
    # "0". Contar como presente marcava os 4 slots em toda linha
    # e o veredito caía em insufficient_data mesmo com o
    # mapeamento verdadeiro perfeito nos dados.
    absent_forms = ["0000000000000000", "0x0000000000000000",
                    None, "0", 0]
    rows = []
    for i in range(200):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"K{i}", flags,
            [f"{slot + 1:016X}" if present[slot]
             else absent_forms[i % len(absent_forms)]
             for slot in range(4)] + ["PRINT"]))
    assert mf.make_row("Z", 0, ["0000000000000001"] * 5) \
        .aux_present == (True,) * 4
    corr = mf.correlate(rows)
    assert corr["best_mapping"]["accuracy"] == 1.0
    assert corr["verdict"] == "mapping_consistent_candidate_for_d"
    assert corr["evidence"] == "E"


def test_duplicate_key_different_case_is_not_new_piece():
    # Chave é hash hex: a mesma peça com caixa diferente
    # ("AB00CD" x "ab00cd", merge de exportações) contava como
    # peça nova — 15 peças duplicadas inflavam linhas/suporte e
    # viravam candidate_for_d; sozinhas são insufficient_data.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "0" for s in range(4)]
            + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    duplicated = rows + [mf.make_row(r.key.lower(), r.mask_flags,
                                     list(r.mask_textures))
                         for r in rows]
    with pytest.raises(mf.MaskFlagsError):
        mf.correlate(duplicated)


def test_duplicate_key_0x_prefix_is_not_new_piece():
    # Mesma peça com prefixo 0x / zeros à esquerda na chave
    # ("AB00CD" x "0xAB00CD" x "00ab00cd") também não é peça
    # nova: 15 peças assim duplicadas viravam 30 linhas e
    # candidate_for_d; sozinhas são insufficient_data.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "0" for s in range(4)]
            + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: f"0x{k}", lambda k: f"00{k.lower()}"):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Chave não-hex não colapsa por zeros: "K01" != "K001".
    assert mf._canonical_key("K01") != mf._canonical_key("K001")


def test_grouped_hash_form_is_same_piece_and_zero():
    # Hash agrupado com separadores ("AB00-CD", "0xAB00_CD",
    # "AB00 CD") é a mesma peça: 15 peças duplicadas assim
    # viravam 30 linhas e candidate_for_d; sozinhas são
    # insufficient_data. A sentinela zero agrupada
    # ("0000-0000-...") também contava como presente.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "0000-0000"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: f"{k[:4]}-{k[4:]}",
                 lambda k: f"0x{k[:4]}_{k[4:].lower()}",
                 lambda k: f"{k[:4]} {k[4:]}"):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero agrupado é ausência; hash agrupado não-zero, presença.
    assert mf.make_row("Z", 0, ["0x0000_0000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["0000-0001"] * 5).aux_count == 4
    # Chave não-hex não colapsa por separador: "K-001" != "K001".
    assert mf._canonical_key("K-001") != mf._canonical_key("K001")


def test_guid_wrapped_hash_form_is_same_piece_and_zero():
    # Hash com invólucro GUID ("{AB00-CD00}", "(AB00-CD00)") é a
    # mesma peça: 15 peças duplicadas assim viravam 30 linhas e
    # candidate_for_d; sozinhas são insufficient_data. A
    # sentinela zero GUID ("{00000000-0000-...}") também contava
    # como presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s]
             else "{00000000-0000-0000-0000-000000000000}"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: "{" + k[:4] + "-" + k[4:] + "}",
                 lambda k: "(" + k[:4] + "-" + k[4:].lower() + ")"):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero GUID é ausência; hash GUID não-zero, presença.
    assert mf.make_row(
        "Z", 0, ["(00000000-0000-0000-0000-000000000000)"] * 5
    ).aux_count == 0
    assert mf.make_row("Z", 0, ["{0000-0001}"] * 5).aux_count == 4
    # Chave não-hex não colapsa por invólucro: "{K-001}" != "K001".
    assert mf._canonical_key("{K-001}") != mf._canonical_key("K001")


def test_quoted_hash_form_is_same_piece_and_zero():
    # Hash entre aspas de exportação ('"AB00CD"', "'ab00cd'",
    # '"{AB00-CD}"') é a mesma peça: 15 peças duplicadas assim
    # viravam 30 linhas e candidate_for_d; sozinhas são
    # insufficient_data. A sentinela zero entre aspas também
    # contava como presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else '"00000000"'
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: '"' + k + '"',
                 lambda k: "'" + k.lower() + "'",
                 lambda k: '"{' + k[:4] + "-" + k[4:] + '}"'):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero entre aspas é ausência; hash entre aspas não-zero,
    # presença.
    assert mf.make_row("Z", 0, ["'0000-0000'"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ['"0000-0001"'] * 5).aux_count == 4
    # Chave não-hex não colapsa por aspas: '"K-001"' != "K001".
    assert mf._canonical_key('"K-001"') != mf._canonical_key("K001")

def test_log_wrapped_hash_form_is_same_piece_and_zero():
    # Hash em forma de log/hex-dump ("[AB00CD]", "<ab00cd>",
    # "AB:00:CD", "AB00.CD00", aspas curvas) é a mesma peça:
    # 15 peças duplicadas assim viravam 30 linhas e
    # candidate_for_d; sozinhas são insufficient_data. A
    # sentinela zero nessas formas também contava como
    # presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "[00000000]"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: "[" + k + "]",
                 lambda k: "<" + k.lower() + ">",
                 lambda k: ":".join(
                     k[j:j + 2] for j in range(0, len(k), 2)),
                 lambda k: k[:4] + "." + k[4:],
                 lambda k: "“" + k + "”"):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero em forma de log é ausência; hash não-zero, presença.
    assert mf.make_row("Z", 0, ["00:00:00:00"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["<0000.0001>"] * 5).aux_count == 4
    # Chave não-hex não colapsa: "[K:001]" != "K001".
    assert mf._canonical_key("[K:001]") != mf._canonical_key("K001")


def test_whitespace_fullwidth_hash_form_is_same_piece_and_zero():
    # Hash copiado de planilha/documento com tabulação, espaço
    # não separável ou dígitos fullwidth ("AB\t00CD",
    # "AB\u00a000cd", "ＡＢ００ＣＤ") é a mesma peça: 15 peças
    # duplicadas assim viravam 30 linhas e candidate_for_d;
    # sozinhas são insufficient_data. A sentinela zero com
    # tabulação também contava como presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "0000\t0000"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    fullwidth = str.maketrans(
        "ABCDEF0123456789", "ＡＢＣＤＥＦ０１２３４５６７８９")
    for form in (lambda k: k[:2] + "\t" + k[2:],
                 lambda k: k[:2] + "\u00a0" + k[2:].lower(),
                 lambda k: k.translate(fullwidth)):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero com tabulação/fullwidth é ausência; hash não-zero,
    # presença.
    assert mf.make_row("Z", 0, ["0000\t0000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["０００００００１"] * 5).aux_count == 4
    # Chave não-hex não colapsa: "K\t001" != "K001".
    assert mf._canonical_key("K\t001") != mf._canonical_key("K001")


def test_invisible_char_hash_form_is_same_piece_and_zero():
    # Hash copiado com caracteres invisíveis (BOM, zero-width,
    # hífen suave) é a mesma peça: 15 peças duplicadas assim
    # viravam 30 linhas e candidate_for_d; sozinhas são
    # insufficient_data. A sentinela zero invisível também
    # contava como presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "0000\u200b0000"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: "\ufeff" + k,
                 lambda k: k[:2] + "\u200b" + k[2:].lower(),
                 lambda k: k[:3] + "\u00ad" + k[3:]):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero invisível é ausência; hash não-zero, presença.
    assert mf.make_row("Z", 0, ["\ufeff00000000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["0000\u20600001"] * 5).aux_count == 4
    # Chave não-hex não colapsa: "K\u200b001" != "K001".
    assert mf._canonical_key("K\u200b001") != mf._canonical_key("K001")


def test_excel_windows_export_forms_load_same_table():
    # A tabela real virá de uma exportação local: Excel pt-BR
    # salva CSV com delimitador ";" (texturas com "|" ou ","),
    # arquivo do Windows traz BOM e ferramenta de dump usa
    # cabeçalhos MaskFlags/MaskTextures. Antes, BOM/Excel/
    # cabeçalho morriam com KeyError e JSON com BOM devolvia
    # zero linhas em silêncio — o motor nem rodava sobre a
    # exportação do titular.
    import json as _json

    source = synthetic_rows()
    def textures(row, sep):
        return sep.join(row.mask_textures)
    forms = [
        # CSV canônico com BOM
        "\ufeffkey,mask_flags,mask_textures\n" + "\n".join(
            f"{r.key},{r.mask_flags:02X},{textures(r, ';')}"
            for r in source),
        # Excel pt-BR: ";" delimita colunas, "|" as texturas
        "key;mask_flags;mask_textures\n" + "\n".join(
            f"{r.key};{r.mask_flags:02X};{textures(r, '|')}"
            for r in source),
        # Cabeçalhos da ferramenta + texturas entre aspas com ","
        "Key,MaskFlags,MaskTextures\n" + "\n".join(
            f'{r.key},{r.mask_flags:02X},"{textures(r, ",")}"'
            for r in source),
        # JSON com BOM e chaves da ferramenta
        "\ufeff" + _json.dumps(
            [{"Key": r.key, "MaskFlags": f"{r.mask_flags:02X}",
              "MaskTextures": list(r.mask_textures)}
             for r in source]),
    ]
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    # Coluna ausente é erro nomeado, nunca KeyError nem vazio.
    for bad in ("key,mask_flags\nK001,F2\n",
                '[{"key": "K001"}]', "[]", '{"rows": []}'):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_real_table_scale_correlates_in_seconds():
    # A tabela real tem 11.171 peças: varrer as linhas dentro
    # das 1.680 permutações passava de 120 s (medido), então o
    # motor não rodaria a exportação do titular em tempo útil.
    # Com a tabela de contingência bit×slot, o mesmo veredito
    # sai em segundos — sem afrouxar nenhum portão.
    import time

    rows = []
    for i in range(11171):
        flags = i % 256
        textures = [f"AUX{s}" if (flags >> (4 + s)) & 1 else "0"
                    for s in range(4)]
        rows.append(mf.make_row(f"{i:08X}", flags,
                                [*textures, "PRINT"]))
    start = time.monotonic()
    corr = mf.correlate(rows)
    assert time.monotonic() - start < 10
    assert corr["rows"] == 11171
    assert corr["verdict"] == "mapping_consistent_candidate_for_d"
    assert corr["best_mapping"]["bit_for_slot"] == [4, 5, 6, 7]
    assert corr["best_mapping"]["counterexample_count"] == 0


def test_slot_columns_and_binary_float_flags_load_same_table():
    # Tabela com uma coluna por slot, flags em binário (0b…) ou
    # float de planilha (242.0) é a mesma exportação: antes as
    # colunas por slot morriam como "mask_textures ausente", o
    # binário caía no caminho hex (tem "b") e virava número
    # gigante, e o float era recusado.
    import json as _json

    source = synthetic_rows()
    header = ("Key,MaskFlags,MaskTexture0,MaskTexture1,"
              "MaskTexture2,MaskTexture3,MaskTexture4")
    csv_form = header + "\n" + "\n".join(
        f"{r.key},0b{r.mask_flags:08b}," + ",".join(r.mask_textures)
        for r in source)
    json_form = _json.dumps(
        [{"key": r.key, "mask_flags": float(r.mask_flags),
          "mask_textures": {str(s): r.mask_textures[s]
                            for s in range(5)}}
         for r in source])
    for form in (csv_form, json_form):
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    # Slot faltando ou as duas formas juntas: erro nomeado.
    for bad in ("key,mask_flags,texture_0,texture_1\nK001,F2,A,B\n",
                ("key,mask_flags,mask_textures,texture_0\n"
                 "K001,F2,0;0;0;0;P,A\n"),
                ('[{"key": "K001", "mask_flags": 242.5,'
                 ' "mask_textures": ["0", "0", "0", "0", "P"]}]')):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_ndjson_keyed_and_ptbr_decimal_load_same_table():
    # Dump em streaming sai NDJSON (um objeto por linha), dump
    # indexado sai {"CHAVE": {...}} e o Excel pt-BR grava o
    # float das flags com vírgula decimal ("242,0") no CSV ";".
    # Antes: NDJSON morria com JSONDecodeError cru, o indexado
    # era recusado e "242,0" era flag inválida.
    import json as _json

    source = synthetic_rows()
    def as_dict(row, flags=None):
        return {"key": row.key,
                "mask_flags": row.mask_flags if flags is None
                else flags,
                "mask_textures": list(row.mask_textures)}
    forms = [
        "\n".join(_json.dumps(as_dict(r)) for r in source) + "\n",
        _json.dumps({r.key: {"mask_flags": r.mask_flags,
                             "mask_textures":
                             list(r.mask_textures)}
                     for r in source}),
        "key;mask_flags;mask_textures\n" + "\n".join(
            f"{r.key};{r.mask_flags},0;"
            + "|".join(r.mask_textures) for r in source),
    ]
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    # Objeto único também carrega; divergência índice×interno,
    # NDJSON quebrado e vírgula não-inteira recusam nomeados.
    assert len(mf.load_rows(_json.dumps(as_dict(source[0])))) == 1
    for bad in (
            _json.dumps({"K001": {"key": "K002",
                                  "mask_flags": 242,
                                  "mask_textures": ["0"] * 5}}),
            _json.dumps(as_dict(source[0])) + "\n{quebrado\n",
            "key;mask_flags;mask_textures\nK001;242,5;0|0|0|0|P\n"):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_encoding_aliases_and_spaced_textures_load_same_table():
    # Excel pt-BR salva UTF-16 ("texto Unicode") ou cp1252 com
    # cabeçalho acentuado ("Peça;MaskFlagsHex;Máscaras"), célula
    # de texturas separada por espaço/" e JSON embrulhado em
    # {"records": [...]} com slots "slot0"…"slot4". Antes:
    # UnicodeDecodeError cru, colunas ausentes e 1 textura só.
    import json as _json

    source = synthetic_rows()
    csv_form = "Peça;MaskFlagsHex;Máscaras\n" + "\n".join(
        f"{r.key};{r.mask_flags:02X};"
        + " ".join(r.mask_textures) for r in source)
    json_form = _json.dumps({"records": [
        {"hash": r.key, "flags_hex": f"{r.mask_flags:02X}",
         "texturas": {f"slot{s}": r.mask_textures[s]
                      for s in range(5)}}
        for r in source]})
    slash_form = _json.dumps([
        {"chave": r.key, "flags": r.mask_flags,
         "mask_texture": "/".join(r.mask_textures)}
        for r in source])
    forms = [csv_form.encode("utf-16"),
             csv_form.encode("cp1252"), json_form, slash_form]
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    # Slot duplicado/desconhecido e célula espaçada sem 5
    # hashes recusam nomeados, sem afrouxar portões.
    for bad in (
            ('[{"key": "K001", "mask_flags": 242,'
             ' "mask_textures": {"slot0": "0", "0": "0",'
             ' "slot1": "0", "slot2": "0", "slot3": "0",'
             ' "slot4": "P"}}]'),
            ('[{"key": "K001", "mask_flags": 242,'
             ' "mask_textures": {"slot9": "0"}}]'),
            ('[{"key": "K001", "mask_flags": 242,'
             ' "mask_textures": "A B C"}]')):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_pandas_columns_and_split_load_same_table():
    # pandas to_json orient="columns" (coluna por fora, índice
    # por dentro) era lido como dump indexado pela chave e
    # orient="split" morria no erro genérico. As duas são a
    # mesma tabela; índice divergente, coluna duplicada e
    # linha de largura errada recusam nomeados.
    import json as _json

    source = synthetic_rows()
    dicts = [{"key": r.key, "mask_flags": r.mask_flags,
              "mask_textures": list(r.mask_textures)}
             for r in source]
    columns_form = _json.dumps({
        name: {str(i): d[name] for i, d in enumerate(dicts)}
        for name in dicts[0]})
    slot_columns_form = _json.dumps({
        **{name: {str(i): d[name] for i, d in enumerate(dicts)}
           for name in ("key", "mask_flags")},
        **{f"mask_texture_{s}": {
            str(i): d["mask_textures"][s]
            for i, d in enumerate(dicts)} for s in range(5)}})
    split_form = _json.dumps({
        "columns": list(dicts[0]),
        "index": list(range(len(dicts))),
        "data": [list(d.values()) for d in dicts]})
    for form in (columns_form, slot_columns_form, split_form):
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    for bad in (
            _json.dumps({"key": {"0": "K001"},
                         "mask_flags": {"1": 242},
                         "mask_textures": {"0": ["0"] * 5}}),
            _json.dumps({"columns": ["key", "key"],
                         "index": [0],
                         "data": [["K001", "K001"]]}),
            _json.dumps({"columns": ["key", "mask_flags",
                                     "mask_textures"],
                         "index": [0],
                         "data": [["K001", 242]]})):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_pandas_index_orient_loads_same_table():
    # pandas to_json orient="index": {"0": {key, ...}, ...} —
    # o índice de fora é o número da linha. Era recusado como
    # dump indexado pela chave com divergência. Índice filtrado
    # (não sequencial, fora de ordem) carrega ordenado pela
    # linha; índice não inteiro divergindo do campo interno
    # segue recusado (ambíguo), e sem campo interno o índice
    # inteiro continua sendo a chave injetada.
    import json as _json

    source = synthetic_rows()
    dicts = [{"key": r.key, "mask_flags": r.mask_flags,
              "mask_textures": list(r.mask_textures)}
             for r in source]
    index_form = _json.dumps(
        {str(i): d for i, d in enumerate(dicts)})
    shuffled = _json.dumps(
        {str(10 + 7 * i): d
         for i, d in reversed(list(enumerate(dicts)))})
    for form in (index_form, shuffled):
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows(_json.dumps(
            {"780E8D12": dicts[1]}))  # divergente não inteiro


def test_list_cell_and_pipe_csv_load_same_table():
    # pandas to_csv de coluna-lista grava "['0', ..., 'PRINT']"
    # e JSON aninhado grava '["0", ..., "PRINT"]' na célula:
    # o split por vírgula carregava hashes corrompidos
    # ("[\"0\"", "\"PRINT\"]") em silêncio. CSV delimitado
    # por "|" era recusado como linha de largura errada.
    import json as _json

    source = synthetic_rows()
    json_cell = "key;mask_flags;mask_textures\n" + "\n".join(
        f"{r.key};{r.mask_flags};"
        + _json.dumps(list(r.mask_textures)) for r in source)
    py_cell = "key;mask_flags;mask_textures\n" + "\n".join(
        f"{r.key};{r.mask_flags};{list(r.mask_textures)!r}"
        for r in source)
    pipe_csv = "key|mask_flags|mask_textures\n" + "\n".join(
        f"{r.key}|{r.mask_flags}|" + ";".join(r.mask_textures)
        for r in source)
    for form in (json_cell, py_cell, pipe_csv):
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    for bad in (
            # lista ilegível / sem aspas: erro nomeado, nunca
            # hash corrompido em silêncio
            ("key;mask_flags;mask_textures\n"
             "K001;192;[0, 0, 0, 0, PRINT]"),
            ("key;mask_flags;mask_textures\n"
             "K001;192;['0', '0', 'PRINT']"),
            ("key;mask_flags;mask_textures\n"
             "K001;192;[['0'], '0', '0', '0', 'PRINT']")):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_positional_exports_load_same_table():
    # pandas header=False / orient="values": sem nomes de
    # coluna, ordem documentada key, mask_flags, mask_textures
    # (ou os 5 slots separados = 7 valores). Antes morria como
    # "colunas ausentes" / "lista de objetos esperada".
    import json as _json

    source = synthetic_rows()
    headerless3 = "\n".join(
        f"{r.key},{r.mask_flags}," + ";".join(r.mask_textures)
        for r in source)
    headerless7 = "\n".join(
        ";".join([r.key, str(r.mask_flags), *r.mask_textures])
        for r in source)
    values3 = _json.dumps(
        [[r.key, r.mask_flags, list(r.mask_textures)]
         for r in source])
    values7 = _json.dumps(
        [[r.key, r.mask_flags, *r.mask_textures]
         for r in source])
    for form in (headerless3, headerless7, values3, values7):
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == \
            [(r.key, r.mask_flags, r.mask_textures) for r in source]
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    for bad in (
            # largura ambígua / inconsistente: nunca adivinha
            "K001,192,0,0,PRINT\nK002,192,0,0,PRINT",
            "K001,192,0;0;0;0;PRINT\nK002,192,0,0,0,0,PRINT",
            _json.dumps([["K001", 192, "0;0;0;PRINT"]]),
            _json.dumps([["K001", 192],
                         ["K002", 192, "0;0;0;0;PRINT"]]),
            # flags inválidas na forma posicional
            "K001,ZZ,0;0;0;0;PRINT"):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_missing_value_sentinels_are_absent_not_present():
    # Ausência como valor faltante da ferramenta: pandas
    # to_json grava NaN, Excel grava #N/A, JS grava undefined.
    # Antes contava como presente nos 4 slots (aux_count
    # constante -> insufficient_data num mapeamento perfeito).
    import json as _json

    source = synthetic_rows()
    sentinels = [float("nan"), "NaN", "<NA>", "#N/A"]
    nan_json = _json.dumps([
        {"key": r.key, "mask_flags": r.mask_flags,
         "mask_textures": [
             t if t != "0" else sentinels[s]
             for s, t in enumerate(r.mask_textures)]}
        for r in source])
    rows = mf.load_rows(nan_json)
    assert [r.aux_present for r in rows] == \
        [r.aux_present for r in source]
    assert mf.correlate(rows)["verdict"] == \
        "mapping_consistent_candidate_for_d"
    for sentinel in ("N/A", "NA", "NaT", "nil", "undefined", "-"):
        row = mf.make_row("KX", 0xC0, [sentinel] * 4 + ["PRINT"])
        assert row.aux_count == 0
    # Chave faltante não vira peça fantasma "nan".
    for bad_key in (float("nan"), "NaN", None, ""):
        with pytest.raises(mf.MaskFlagsError):
            mf.make_row(bad_key, 0xC0, ["0"] * 4 + ["PRINT"])


def test_csv_preamble_repeated_header_and_index_column():
    # Exportação de ferramenta/Excel: comentários e "sep=;"
    # antes do cabeçalho, cabeçalho repetido de exportações
    # concatenadas e posicional com coluna de índice do
    # pandas (header=False, index=True). Antes tudo morria
    # como "sem cabeçalho reconhecido" — e o cabeçalho
    # repetido saía como erro enganoso "fora de 0-255: 578",
    # pois "mask_flags" era lido como hex.
    source = synthetic_rows()
    body = "\n".join(
        f"{r.key};{r.mask_flags};" + "|".join(r.mask_textures)
        for r in source)
    header = "key;mask_flags;mask_textures"
    forms = (
        (f"# exportado pela ferramenta\n// 25/12/2026\n"
         f"{header}\n{body}"),
        f"sep=;\n{header}\n{body}",
        # concatenação: cabeçalho de novo no meio
        f"{header}\n{body}\n{header}\n{body.splitlines()[0]}",
        # posicional com índice sequencial 0..n-1 (3 e 7 colunas)
        "\n".join(f"{i},{r.key},{r.mask_flags},"
                  + ";".join(r.mask_textures)
                  for i, r in enumerate(source)),
        "\n".join(";".join([str(i + 1), r.key,
                             str(r.mask_flags),
                             *r.mask_textures])
                  for i, r in enumerate(source)),
    )
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    for form in forms[:2] + forms[3:]:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    rows = mf.load_rows(forms[2])
    assert [(r.key, r.mask_flags, r.mask_textures)
            for r in rows] == expected + expected[:1]
    for bad in (
            # 1ª coluna não sequencial: largura ambígua, recusa
            "9,K001,192,0;0;0;0;PRINT\n7,K002,192,0;0;0;0;PRINT",
            # só preâmbulo, sem tabela
            "# comentário\nsep=;",
            # comentário sem cabeçalho depois não some calado:
            # vira linha posicional inválida e recusa nomeado
            "# nota\nK001,192,0;0;0;0;PRINT"):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def _xlsx_bytes(rows, shared=True):
    """Monta um .xlsx mínimo (sharedStrings ou inlineStr)."""
    import io
    import zipfile
    from xml.sax.saxutils import escape

    strings, index = [], {}
    body = []
    for number, row in enumerate(rows, start=1):
        cells = []
        for column, value in enumerate(row):
            ref = f"{chr(65 + column)}{number}"
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            elif shared:
                if value not in index:
                    index[value] = len(strings)
                    strings.append(value)
                cells.append(
                    f'<c r="{ref}" t="s"><v>{index[value]}</v></c>')
            else:
                cells.append(
                    f'<c r="{ref}" t="inlineStr"><is><t>'
                    f"{escape(str(value))}</t></is></c>")
        body.append(f'<row r="{number}">{"".join(cells)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/' \
        'spreadsheetml/2006/main"'
    parts = {
        "xl/workbook.xml":
            f'<workbook {ns} xmlns:r="http://schemas.'
            'openxmlformats.org/officeDocument/2006/'
            'relationships"><sheets><sheet name="Tabela" '
            'sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels":
            '<Relationships xmlns="http://schemas.'
            'openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Target="worksheets/'
            'sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml":
            f'<worksheet {ns}><sheetData>{"".join(body)}'
            "</sheetData></worksheet>",
    }
    if shared:
        items = "".join(f"<si><t>{escape(s)}</t></si>"
                        for s in strings)
        parts["xl/sharedStrings.xml"] = \
            f"<sst {ns}>{items}</sst>"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def test_xlsx_export_loads_same_table():
    # Exportação nativa do Excel/LibreOffice: o ZIP binário
    # caía no decode cp1252 e morria com erro obscuro. Agora
    # a 1ª planilha (sharedStrings, inlineStr, flags numéricas
    # como célula número) carrega a mesma tabela pelo caminho
    # CSV validado, com cabeçalho ou posicional de 7 colunas.
    source = synthetic_rows()
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    forms = (
        _xlsx_bytes([["key", "mask_flags", "mask_textures"]]
                    + [[r.key, r.mask_flags,
                        ";".join(r.mask_textures)]
                       for r in source]),
        _xlsx_bytes([[r.key, r.mask_flags, *r.mask_textures]
                     for r in source], shared=False),
    )
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    for bad in (b"PK\x03\x04lixo",
                b"\xd0\xcf\x11\xe0" + b"\x00" * 64):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def _ods_bytes(rows, mime="application/vnd.oasis.opendocument"
               ".spreadsheet"):
    """Monta um .ods mínimo (content.xml do LibreOffice Calc)."""
    import io
    import zipfile
    from xml.sax.saxutils import escape

    body = []
    for row in rows:
        cells = []
        for value in row:
            if isinstance(value, (int, float)):
                cells.append(
                    '<table:table-cell office:value-type="float" '
                    f'office:value="{value}"><text:p>'
                    f"{str(value).replace('.', ',')},00</text:p>"
                    "</table:table-cell>")
            else:
                cells.append(
                    '<table:table-cell office:value-type="string">'
                    f"<text:p>{escape(str(value))}</text:p>"
                    "</table:table-cell>")
        # O Calc grava repetições enormes de vazios à direita
        # e linhas vazias repetidas no fim da planilha.
        cells.append('<table:table-cell '
                     'table:number-columns-repeated="16376"/>')
        body.append(f"<table:table-row>{''.join(cells)}"
                    "</table:table-row>")
    body.append('<table:table-row '
                'table:number-rows-repeated="1048500">'
                '<table:table-cell '
                'table:number-columns-repeated="16384"/>'
                "</table:table-row>")
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="urn:oasis:names:'
        'tc:opendocument:xmlns:office:1.0" xmlns:table="urn:'
        'oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:'
        'text:1.0" office:version="1.2"><office:body>'
        '<office:spreadsheet><table:table table:name="Tabela">'
        f"{''.join(body)}</table:table></office:spreadsheet>"
        "</office:body></office:document-content>")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("mimetype", mime)
        archive.writestr("content.xml", content)
    return buffer.getvalue()


def test_ods_export_loads_same_table():
    # Formato nativo do LibreOffice Calc: o ZIP caía no erro
    # "não é um .xlsx". Agora a 1ª tabela com dados carrega a
    # mesma tabela pelo caminho CSV validado (flags como
    # célula float pelo valor canônico, não pelo texto
    # formatado "242,00"; repetições vazias do Calc ignoradas),
    # com cabeçalho ou posicional de 7 colunas.
    source = synthetic_rows()
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    forms = (
        _ods_bytes([["key", "mask_flags", "mask_textures"]]
                   + [[r.key, r.mask_flags,
                       ";".join(r.mask_textures)]
                      for r in source]),
        _ods_bytes([[r.key, r.mask_flags, *r.mask_textures]
                    for r in source]),
    )
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    for bad in (
            # .odt (texto) não é planilha: recusa nomeada
            _ods_bytes([["key"]],
                       mime="application/vnd.oasis.opendocument"
                            ".text"),
            # ZIP que não é .xlsx nem .ods
            b"PK\x03\x04lixo"):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def _with_cover_sheet(raw, cover_rows):
    """Insere aba de capa antes da aba de dados de um .xlsx."""
    import io
    import zipfile
    from xml.sax.saxutils import escape

    zin = zipfile.ZipFile(io.BytesIO(raw))
    parts = {n: zin.read(n) for n in zin.namelist()}
    body = "".join(
        f'<row r="{i}">' + "".join(
            f'<c r="{chr(65 + j)}{i}" t="inlineStr"><is><t>'
            f"{escape(str(v))}</t></is></c>"
            for j, v in enumerate(row)) + "</row>"
        for i, row in enumerate(cover_rows, start=1))
    ns = 'xmlns="http://schemas.openxmlformats.org/' \
        'spreadsheetml/2006/main"'
    parts["xl/worksheets/sheet0.xml"] = \
        f"<worksheet {ns}><sheetData>{body}</sheetData>" \
        "</worksheet>"
    parts["xl/workbook.xml"] = parts["xl/workbook.xml"] \
        .decode().replace(
            '<sheet name="Tabela" sheetId="1" r:id="rId1"/>',
            '<sheet name="Capa" sheetId="1" r:id="rId0"/>'
            '<sheet name="Tabela" sheetId="2" r:id="rId1"/>') \
        .encode()
    parts["xl/_rels/workbook.xml.rels"] = parts[
        "xl/_rels/workbook.xml.rels"].decode().replace(
            '<Relationship Id="rId1"',
            '<Relationship Id="rId0" '
            'Target="worksheets/sheet0.xml"/>'
            '<Relationship Id="rId1"').encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def _with_cover_table(raw):
    """Insere tabela de capa antes da de dados de um .ods."""
    import io
    import zipfile

    zin = zipfile.ZipFile(io.BytesIO(raw))
    parts = {n: zin.read(n) for n in zin.namelist()}
    cover = ('<table:table table:name="Capa"><table:table-row>'
             '<table:table-cell office:value-type="string">'
             "<text:p>Leia-me: dados na aba seguinte</text:p>"
             "</table:table-cell></table:table-row>"
             "</table:table>")
    parts["content.xml"] = parts["content.xml"].decode() \
        .replace('<table:table table:name="Tabela">',
                 cover + '<table:table table:name="Tabela">') \
        .encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def test_spreadsheet_cover_sheet_before_data_loads_same_table():
    # Pasta real tem capa/instruções na 1ª aba e dados na
    # seguinte: ler só a primeira derrubava a exportação
    # inteira (.xlsx e .ods) como "sem cabeçalho reconhecido".
    # Agora a aba/tabela com a tabela MaskFlags é a escolhida
    # (capa vazia ou de texto, dados com cabeçalho ou
    # posicional); duas tabelas válidas diferentes recusam
    # como ambíguas em vez de escolher uma calada.
    source = synthetic_rows()
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    header = [["key", "mask_flags", "mask_textures"]] + [
        [r.key, r.mask_flags, ";".join(r.mask_textures)]
        for r in source]
    positional = [[r.key, r.mask_flags, *r.mask_textures]
                  for r in source]
    forms = (
        _with_cover_sheet(_xlsx_bytes(header),
                          [["Leia-me"], ["dados na aba seguinte"]]),
        _with_cover_sheet(_xlsx_bytes(positional, shared=False),
                          []),
        _with_cover_table(_ods_bytes(header)),
        _with_cover_table(_ods_bytes(positional)),
    )
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    # Capa que também é tabela válida diferente: ambíguo.
    other = [["key", "mask_flags", "mask_textures"],
             ["K999", 192, "0;0;0;0;PRINT"]]
    with pytest.raises(mf.MaskFlagsError, match="ambígua"):
        mf.load_rows(_with_cover_sheet(_xlsx_bytes(header), other))


def _hide_xlsx_sheet(raw, name, state="hidden"):
    import io
    import zipfile

    zin = zipfile.ZipFile(io.BytesIO(raw))
    parts = {n: zin.read(n) for n in zin.namelist()}
    parts["xl/workbook.xml"] = parts["xl/workbook.xml"] \
        .decode().replace(f'<sheet name="{name}"',
                          f'<sheet name="{name}" '
                          f'state="{state}"').encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for part_name, content in parts.items():
            archive.writestr(part_name, content)
    return buffer.getvalue()


def test_spreadsheet_hidden_sheet_does_not_block_visible():
    # Rascunho/auxiliar em aba oculta (hidden/veryHidden no
    # .xlsx, table:display="false" no .ods) com outra tabela
    # válida derrubava a exportação como ambígua, mesmo com
    # os dados na aba visível. Oculta só entra se nenhuma
    # visível carregar; duas visíveis válidas seguem
    # ambíguas (teste da capa).
    import io
    import zipfile

    source = synthetic_rows()
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    header = [["key", "mask_flags", "mask_textures"]] + [
        [r.key, r.mask_flags, ";".join(r.mask_textures)]
        for r in source]
    other = [["key", "mask_flags", "mask_textures"],
             ["K999", 192, "0;0;0;0;PRINT"]]
    ods = _ods_bytes(header)
    zin = zipfile.ZipFile(io.BytesIO(ods))
    parts = {n: zin.read(n) for n in zin.namelist()}
    style = ('<office:automatic-styles '
             'xmlns:style="urn:oasis:names:tc:opendocument:'
             'xmlns:style:1.0"><style:style '
             'style:name="oculta" style:family="table">'
             '<style:table-properties '
             'table:display="false"/></style:style>'
             '</office:automatic-styles>')
    hidden_table = (
        '<table:table table:name="Rascunho" '
        'table:style-name="oculta">'
        '<table:table-row>' + "".join(
            '<table:table-cell office:value-type="string">'
            f"<text:p>{value}</text:p></table:table-cell>"
            for value in other[0]) + "</table:table-row>"
        '<table:table-row>'
        '<table:table-cell office:value-type="string">'
        "<text:p>K999</text:p></table:table-cell>"
        '<table:table-cell office:value-type="float" '
        'office:value="192"><text:p>192</text:p>'
        "</table:table-cell>"
        '<table:table-cell office:value-type="string">'
        "<text:p>0;0;0;0;PRINT</text:p></table:table-cell>"
        "</table:table-row></table:table>")
    parts["content.xml"] = parts["content.xml"].decode() \
        .replace("<office:body>", style + "<office:body>") \
        .replace('<table:table table:name="Tabela">',
                 hidden_table
                 + '<table:table table:name="Tabela">') \
        .encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for part_name, content in parts.items():
            archive.writestr(part_name, content)
    forms = (
        _hide_xlsx_sheet(
            _with_cover_sheet(_xlsx_bytes(header), other),
            "Capa"),
        _hide_xlsx_sheet(
            _with_cover_sheet(_xlsx_bytes(header), other),
            "Capa", state="veryHidden"),
        buffer.getvalue(),
        # Só a oculta carrega (capa visível de texto):
        # ela é usada em vez de recusar a exportação.
        _hide_xlsx_sheet(
            _with_cover_sheet(_xlsx_bytes(header),
                              [["Leia-me"]]),
            "Tabela"),
    )
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"


def test_title_rows_before_header_load_same_table():
    # Título/banner antes do cabeçalho, na mesma aba ou no
    # CSV ("Tabela MaskFlags — exportado em...", linha de
    # fonte, linha em branco) derrubava a exportação inteira:
    # só a 1ª linha era tentada como cabeçalho. Agora o
    # cabeçalho (≥2 colunas reconhecidas, incluindo
    # mask_flags) é localizado após o preâmbulo, nos três
    # formatos, sem afrouxar portões: cabeçalho incompleto
    # após título segue recusando nomeado.
    source = synthetic_rows()
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    header = [["key", "mask_flags", "mask_textures"]] + [
        [r.key, r.mask_flags, ";".join(r.mask_textures)]
        for r in source]
    title = [["Tabela MaskFlags — exportado em 26/12/2026"],
             ["Fonte: dump local (11.171 peças)"], []]
    csv_text = "\n".join(
        ["Exportado por ferramenta X", "MaskFlags", ""]
        + [",".join(str(v) for v in row) for row in header])
    forms = (csv_text, _xlsx_bytes(title + header),
             _ods_bytes(title + header))
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    with pytest.raises(mf.MaskFlagsError,
                       match="Colunas ausentes"):
        mf.load_rows("Tabela MaskFlags\nkey;mask_flags\n"
                     "K001;192\n")
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows("Tabela MaskFlags\nsem tabela aqui\n")


def test_footer_total_and_note_rows_load_same_table():
    # Rodapé após os dados — linha de total da Tabela do
    # Excel ("Total geral" + contagem) e nota/fonte numa
    # célula só — derrubava a exportação inteira. Só o bloco
    # final inequívoco é descartado, nos três formatos;
    # linha igual no meio, hash sozinho no fim e peça
    # chamada "Total" com as 5 texturas seguem como dado/erro.
    source = synthetic_rows()
    expected = [(r.key, r.mask_flags, r.mask_textures)
                for r in source]
    header = [["key", "mask_flags", "mask_textures"]] + [
        [r.key, r.mask_flags, ";".join(r.mask_textures)]
        for r in source]
    footer = [["Total geral", len(source), ""],
              ["Fonte: dump local (11.171 peças)"]]
    csv_text = "\n".join(
        [",".join(str(v) for v in row) for row in header]
        + [f"Total geral,{len(source)},",
           '"Fonte: dump local (11.171 peças)"'])
    forms = (csv_text, _xlsx_bytes(header + footer),
             _ods_bytes(header + footer))
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == expected
        assert mf.correlate(rows)["verdict"] == \
            "mapping_consistent_candidate_for_d"
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows(csv_text.replace(
            "Total geral", "K999", 1))
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "Total,192,0;0;0;0;PRINT\n")
    assert rows[0].key == "Total"


def test_excel_text_marker_hash_form_is_same_piece_and_zero():
    # Hash preservado como texto pelo Excel ("'AB00CD" e
    # '="AB00CD"', formas de segurar zero à esquerda/forma
    # científica no CSV) é a mesma peça: 15 peças duplicadas
    # assim viravam 30 linhas e candidate_for_d; sozinhas são
    # insufficient_data. A sentinela zero nessas formas também
    # contava como presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else '="00000000"'
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: '="' + k + '"',
                 lambda k: "'" + k.lower()):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero com marcador de texto é ausência; hash não-zero,
    # presença.
    assert mf.make_row("Z", 0, ["'00000000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ['="00000001"'] * 5).aux_count == 4
    # Chave não-hex não colapsa: "'K-001" != "K001".
    assert mf._canonical_key("'K-001") != mf._canonical_key("K001")


def test_duplicate_field_same_name_refuses_instead_of_last_wins():
    # Campo duplicado com o mesmo nome: o DictReader colapsava
    # "key,key" ficando com o último valor e o json.loads fazia
    # o mesmo com "key" repetida no objeto — a exportação
    # carregava com identidade/flags/textura trocados em
    # silêncio, enquanto a coluna alias duplicada ("key,chave")
    # já recusava. Forma ambígua recusa nomeada nos dois
    # formatos; coluna desconhecida repetida segue tolerada.
    ambiguous = (
        ("key,key,mask_flags,mask_textures\n"
        "AB00CD,FFFF00,F2,A|B|C|D|E\n"),
        ("key,mask_flags,mask_flags,mask_textures\n"
        "AB00CD,C0,F2,A|B|C|D|E\n"),
        ("key,mask_flags,mask_texture_0,mask_texture_0,"
        "mask_texture_1,mask_texture_2,mask_texture_3,"
        "mask_texture_4\nAB00CD,F2,A,Z,B,C,D,E\n"),
        ('[{"key":"AB00CD","key":"FFFF00","mask_flags":"F2",'
        '"mask_textures":["A","B","C","D","E"]}]'),
        ('{"key":"AB00CD","mask_flags":"C0","mask_flags":"F2",'
        '"mask_textures":["A","B","C","D","E"]}'),
        # NDJSON com a chave repetida na linha.
        ('{"key":"AB00CD","key":"FFFF00","mask_flags":"F2",'
        '"mask_textures":["A","B","C","D","E"]}\n'
        '{"key":"CD00EF","mask_flags":"C0",'
        '"mask_textures":["0","0","0","0","E"]}'),
        # Dump indexado pela peça com a mesma peça duas vezes:
        # a última apagava a primeira em silêncio.
        ('{"AB00CD":{"mask_flags":"C0",'
        '"mask_textures":["0","0","0","0","E"]},'
        '"AB00CD":{"mask_flags":"F2",'
        '"mask_textures":["A","B","C","D","E"]}}'),
    )
    for form in ambiguous:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(form)
    # Coluna desconhecida repetida não é ambiguidade da tabela.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures,obs,obs\n"
        "AB00CD,F2,A|B|C|D|E,um,dois\n")
    assert rows[0].key == "AB00CD"
    assert rows[0].mask_flags == 0xF2


def test_one_based_slot_numbering_loads_same_table():
    # Slots numerados de 1 a 5 (ferramenta/UI que não usa a
    # numeração 0-4 do arquivo): "MaskTexture1"…"MaskTexture5"
    # recusava como incompleto (slots [1, 2, 3, 4]) e o dict
    # {"1": …, "5": …} como chave desconhecida. O conjunto
    # completo 1-5 é inequívoco e carrega a mesma tabela;
    # parcial (1-4) e misto (0-5) seguem recusando, porque aí
    # o número não diz se é 0-based ou 1-based.
    import json

    expected = synthetic_rows()
    header = ",".join(
        ["key", "mask_flags"]
        + [f"MaskTexture{s}" for s in range(1, 6)])
    lines = [header] + [
        ",".join([r.key, f"{r.mask_flags:02X}",
                  *r.mask_textures]) for r in expected]
    forms = [
        "\n".join(lines) + "\n",
        json.dumps([{"key": r.key,
                     "mask_flags": f"{r.mask_flags:02X}",
                     "mask_textures": {
                         str(s + 1): t for s, t in
                         enumerate(r.mask_textures)}}
                    for r in expected]),
        json.dumps([{"key": r.key,
                     "mask_flags": f"{r.mask_flags:02X}",
                     "mask_textures": {
                         f"slot{s + 1}": t for s, t in
                         enumerate(r.mask_textures)}}
                    for r in expected]),
    ]
    for form in forms:
        rows = mf.load_rows(form)
        assert [(r.key, r.mask_flags, r.mask_textures)
                for r in rows] == [
                    (r.key, r.mask_flags, r.mask_textures)
                    for r in expected]
        corr = mf.correlate(rows)
        assert corr["verdict"] == \
            "mapping_consistent_candidate_for_d"
        assert corr["evidence"] == "E"
    ambiguous = (
        # Parcial 1-4: falta um slot nas duas numerações.
        ("key,mask_flags,MaskTexture1,MaskTexture2,"
         "MaskTexture3,MaskTexture4\nAB00CD,F2,A,B,C,D\n"),
        # Misto 0-5: seis colunas, numeração ambígua.
        ("key,mask_flags,MaskTexture0,MaskTexture1,"
         "MaskTexture2,MaskTexture3,MaskTexture4,"
         "MaskTexture5\nAB00CD,F2,Z,A,B,C,D,E\n"),
        ('[{"key":"AB00CD","mask_flags":"F2",'
         '"mask_textures":{"1":"A","2":"B","3":"C","4":"D"}}]'),
        ('[{"key":"AB00CD","mask_flags":"F2",'
         '"mask_textures":{"0":"Z","1":"A","2":"B","3":"C",'
         '"4":"D","5":"E"}}]'),
    )
    for form in ambiguous:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(form)


def test_hash_prefix_form_is_same_piece_and_zero():
    # Hash com prefixo de cor/log ("#AB00CD") é a mesma peça:
    # 15 peças duplicadas assim viravam 30 linhas e
    # candidate_for_d; sozinhas são insufficient_data. A
    # sentinela zero nessa forma também contava como presente
    # nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "#00000000"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: "#" + k,
                 lambda k: '"#' + k.lower() + '"'):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero com prefixo é ausência; hash não-zero, presença.
    assert mf.make_row("Z", 0, ["#00000000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["#00000001"] * 5).aux_count == 4
    # Chave não-hex não colapsa: "#K-001" != "K001".
    assert mf._canonical_key("#K-001") != mf._canonical_key("K001")


def test_markdown_wrapped_hash_is_same_piece_and_zero():
    # Hash copiado de documento/issue em Markdown
    # ("`AB00CD`", "**AB00CD**", "~~AB00CD~~") é a mesma peça:
    # 15 peças duplicadas assim viravam 30 linhas e
    # candidate_for_d; sozinhas são insufficient_data. A
    # sentinela zero nessa forma também contava como presente
    # nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "`00000000`"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: "`" + k + "`",
                 lambda k: "**" + k.lower() + "**",
                 lambda k: "~~" + k + "~~",
                 lambda k: "`**" + k + "**`"):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero com marcação é ausência; hash não-zero, presença.
    assert mf.make_row("Z", 0, ["`00000000`"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["**00000000**"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["`00000001`"] * 5).aux_count == 4
    # Chave não-hex não colapsa: "`K-001`" != "K001".
    assert mf._canonical_key("`K-001`") != mf._canonical_key("K001")


def test_assembly_hex_notation_is_same_piece_and_zero():
    # Notação hex de ferramenta/assembly ("$AB00CD",
    # "&HAB00CD", "AB00CDh") é a mesma peça: 15 peças
    # duplicadas assim viravam 30 linhas e candidate_for_d;
    # sozinhas são insufficient_data. A sentinela zero nessa
    # forma também contava como presente nos 4 slots, e as
    # flags na mesma notação recusavam a exportação.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "$00000000"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: "$" + k,
                 lambda k: "&H" + k.lower(),
                 lambda k: k + "h"):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero na notação é ausência; hash não-zero, presença.
    assert mf.make_row("Z", 0, ["&H00000000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["00000000h"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["$00000001"] * 5).aux_count == 4
    # Flags na mesma notação são hex, sem ambiguidade decimal.
    assert mf.parse_flags("$F2") == 0xF2
    assert mf.parse_flags("&HF2") == 0xF2
    assert mf.parse_flags("F2h") == 0xF2
    assert mf.parse_flags("10h") == 0x10
    # Chave não-hex não colapsa: "$K-001"/"K001h" != "K001".
    assert mf._canonical_key("$K-001") != mf._canonical_key("K001")
    assert mf._canonical_key("K001h") != mf._canonical_key("K001")


def test_radix_notation_flags_and_zero():
    # Octal/binário inequívoco de ferramenta/assembly/VB
    # ("0o362", "&O362", "362o", "362q", "&B11110010",
    # "%11110010") é o mesmo 242 do "0b11110010"/"&HF2" já
    # aceitos: recusava a exportação inteira como inválido, e
    # o "b" de "&B101" ainda marcava a coluna como hex,
    # deslocando a base dos valores só com dígitos. Sufixo
    # "b"/"d" segue hex ("1B" = 0x1B), porque são dígitos hex.
    for form in ("0o362", "0O362", "&O362", "362o", "362q",
                 "&B11110010", "%11110010"):
        assert mf.parse_flags(form) == 242
    assert mf.parse_flags("1B") == 0x1B
    assert mf.parse_flags("9D") == 0x9D
    # Dígito fora da base recusa nomeado, nunca outro número.
    for bad in ("&B102", "%102", "0o389", "389o", "&O389"):
        with pytest.raises(mf.MaskFlagsError):
            mf.parse_flags(bad)
    # Coluna mista: "&B..." não envenena a base dos decimais.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "A,&B11110010,T|0|0|0|P\n"
        "B,10,T|0|0|0|P\n")
    assert [r.mask_flags for r in rows] == [242, 10]
    # Zero na notação é ausência; não-zero, presença.
    assert mf.make_row("Z", 0, ["&B0"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["%0"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["0o0"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["&B1"] * 5).aux_count == 4


def test_typographic_dash_hash_is_same_piece_and_zero():
    # Travessão tipográfico de documento ("AB00–CD",
    # "AB00—CD", "AB00−CD" — o autocorretor troca o hífen de
    # agrupamento) é a mesma peça: 15 peças duplicadas assim
    # viravam 30 linhas e candidate_for_d; sozinhas são
    # insufficient_data. A sentinela zero nessa forma também
    # contava como presente nos 4 slots.
    rows = []
    for i in range(15):
        present = [(i >> s) & 1 == 1 for s in range(4)]
        flags = 0xC0
        for slot, bit in enumerate((1, 4, 5, 0)):
            flags = flags | (1 << bit) if present[slot] \
                else flags & ~(1 << bit)
        rows.append(mf.make_row(
            f"AB{i:02X}CD", flags,
            [f"A{s}" if present[s] else "0000–0000"
             for s in range(4)] + ["PRINT"]))
    assert mf.correlate(rows)["verdict"] == "insufficient_data"
    for form in (lambda k: k[:4] + "–" + k[4:],
                 lambda k: k[:2] + "—" + k[2:].lower(),
                 lambda k: k[:4] + "−" + k[4:],
                 lambda k: k[:4] + "‐" + k[4:]):
        duplicated = rows + [mf.make_row(form(r.key), r.mask_flags,
                                         list(r.mask_textures))
                             for r in rows]
        with pytest.raises(mf.MaskFlagsError):
            mf.correlate(duplicated)
    # Zero com travessão é ausência; hash não-zero, presença.
    assert mf.make_row("Z", 0, ["0000—0000"] * 5).aux_count == 0
    assert mf.make_row("Z", 0, ["0000–0001"] * 5).aux_count == 4
    # Chave não-hex não colapsa: "K–001" != "K001".
    assert mf._canonical_key("K–001") != mf._canonical_key("K001")


def test_markdown_table_export_loads_same_table():
    # Tabela Markdown copiada de documento/issue: a separadora
    # "|---|---|" caía como linha de dados e a exportação
    # inteira morria com "MaskFlags inválido: '---'".
    markdown = (
        "Tabela MaskFlags — exportado do documento\n"
        "\n"
        "| key | mask_flags | mask_textures |\n"
        "|:---|---:|:---:|\n"
        "| AB00CD | F2 | A\\|B\\|C\\|D\\|PRINT |\n"
        "| AB00CE | C0 | 0,0,0,0,PRINT |\n"
        "| key | mask_flags | mask_textures |\n"
        "|---|---|---|\n"
        "| AB00CF | 10 | 0;0;0;0;PRINT |\n")
    rows = mf.load_rows(markdown)
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0),
        ("AB00CF", 0x10, 0)]
    # Sem pipes externos e com colunas por slot também é a
    # mesma tabela.
    per_slot = mf.load_rows(
        "key | mask_flags | mask_texture_0 | mask_texture_1 | "
        "mask_texture_2 | mask_texture_3 | mask_texture_4\n"
        "--- | --- | --- | --- | --- | --- | ---\n"
        "AB00CD | F2 | A | B | C | D | PRINT\n")
    assert per_slot[0].mask_textures == ("A", "B", "C", "D", "PRINT")
    # Separadora com largura diferente do cabeçalho não é
    # tabela Markdown: segue recusando, sem adivinhar.
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows(
            "| key | mask_flags | mask_textures |\n"
            "|---|---|\n"
            "| AB00CD | F2 | 0,0,0,0,PRINT |\n")
    # Linha de dados com largura errada recusa nomeada.
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows(
            "| key | mask_flags | mask_textures |\n"
            "|---|---|---|\n"
            "| AB00CD | F2 |\n")


def test_html_table_export_loads_same_table():
    # Tabela HTML (cópia de ferramenta web, pandas.to_html,
    # Excel "salvar como página"): a marcação caía no caminho
    # CSV e a exportação inteira morria como "sem cabeçalho
    # reconhecido", mesmo com cabeçalho e dados válidos.
    rows = mf.load_rows(
        "<html><body><h1>Exportação</h1><table>"
        "<tr><th>key</th><th>mask_flags</th>"
        "<th>mask_textures</th></tr>"
        "<tr><td><b>AB00CD</b></td><td>F2</td>"
        "<td>A<br>B<br>C<br>D<br>PRINT</td></tr>"
        "<tr><td>AB00CE</td><td>C0</td>"
        "<td>0;0;0;0;PRINT</td></tr>"
        "</table></body></html>")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    assert rows[0].mask_textures == ("A", "B", "C", "D", "PRINT")
    # pandas.to_html: coluna de índice vazia + thead/tbody.
    pandas = mf.load_rows(
        '<table border="1" class="dataframe"><thead><tr>'
        "<th></th><th>key</th><th>mask_flags</th>"
        "<th>mask_textures</th></tr></thead><tbody>"
        "<tr><th>0</th><td>AB00CD</td><td>242</td>"
        "<td>A|B|C|D|PRINT</td></tr></tbody></table>")
    assert pandas[0].key == "AB00CD"
    assert pandas[0].mask_flags == 0xF2
    # Tabela oculta é rascunho: a visível vence, como a aba
    # oculta da planilha.
    hidden = mf.load_rows(
        '<table style="display:none"><tr><th>key</th>'
        "<th>mask_flags</th><th>mask_textures</th></tr>"
        "<tr><td>XXXXXX</td><td>C0</td><td>0;0;0;0;P</td></tr>"
        "</table><table><tr><th>key</th><th>mask_flags</th>"
        "<th>mask_textures</th></tr>"
        "<tr><td>AB00CD</td><td>F2</td><td>A;B;C;D;P</td></tr>"
        "</table>")
    assert [r.key for r in hidden] == ["AB00CD"]
    # Duas visíveis válidas diferentes: ambígua, recusa.
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows(
            "<table><tr><th>key</th><th>mask_flags</th>"
            "<th>mask_textures</th></tr>"
            "<tr><td>AAAAAA</td><td>C0</td><td>0;0;0;0;P</td></tr>"
            "</table><table><tr><th>key</th><th>mask_flags</th>"
            "<th>mask_textures</th></tr>"
            "<tr><td>BBBBBB</td><td>C0</td><td>0;0;0;0;P</td></tr>"
            "</table>")
    # Sem cabeçalho reconhecido: recusa nomeada.
    with pytest.raises(mf.MaskFlagsError):
        mf.load_rows("<table><tr><td>a</td><td>b</td></tr></table>")


def test_xml_export_loads_same_table():
    # Exportação XML (pandas.to_xml, <records><record> de
    # ferramenta, Excel "salvar como XML"): a marcação caía
    # no caminho CSV e a exportação inteira morria como "sem
    # cabeçalho reconhecido", mesmo com dados válidos.
    rows = mf.load_rows(
        '<?xml version="1.0" encoding="utf-8"?>'
        "<data><row><index>0</index><key>AB00CD</key>"
        "<mask_flags>F2</mask_flags>"
        "<mask_textures>A;B;C;D;PRINT</mask_textures></row>"
        "<row><index>1</index><key>AB00CE</key>"
        "<mask_flags>C0</mask_flags>"
        "<mask_textures>0;0;0;0;PRINT</mask_textures></row>"
        "</data>")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Campo como atributo e texturas como lista de itens ou
    # dict de slots: a mesma tabela.
    attrs = mf.load_rows(
        '<records><record key="AB00CD" mask_flags="F2" '
        'mask_textures="A;B;C;D;PRINT"/></records>')
    items = mf.load_rows(
        "<records><record><key>AB00CD</key>"
        "<mask_flags>F2</mask_flags><mask_textures>"
        "<item>A</item><item>B</item><item>C</item>"
        "<item>D</item><item>PRINT</item>"
        "</mask_textures></record></records>")
    slots = mf.load_rows(
        "<records><record><key>AB00CD</key>"
        "<mask_flags>F2</mask_flags><mask_textures>"
        "<slot0>A</slot0><slot1>B</slot1><slot2>C</slot2>"
        "<slot3>D</slot3><slot4>PRINT</slot4>"
        "</mask_textures></record></records>")
    assert attrs == items == slots == rows[:1]
    # SpreadsheetML do Excel, com aba de capa antes dos dados.
    sheet = mf.load_rows(
        '<?xml version="1.0"?>'
        '<Workbook xmlns:ss="urn:schemas-microsoft-com:'
        'office:spreadsheet">'
        '<Worksheet ss:Name="Leia-me"><Table><Row><Cell>'
        '<Data ss:Type="String">Instruções</Data></Cell>'
        "</Row></Table></Worksheet>"
        '<Worksheet ss:Name="Dados"><Table>'
        "<Row><Cell><Data ss:Type=\"String\">key</Data></Cell>"
        "<Cell><Data ss:Type=\"String\">mask_flags</Data>"
        "</Cell><Cell><Data ss:Type=\"String\">"
        "mask_textures</Data></Cell></Row>"
        "<Row><Cell><Data ss:Type=\"String\">AB00CD</Data>"
        "</Cell><Cell><Data ss:Type=\"String\">F2</Data>"
        "</Cell><Cell><Data ss:Type=\"String\">"
        "A;B;C;D;PRINT</Data></Cell></Row>"
        "</Table></Worksheet></Workbook>")
    assert sheet == rows[:1]
    # Hash posicional entre <> segue CSV, nunca vira XML.
    angle = mf.load_rows("<AB00CD>,F2,A;B;C;D;PRINT")
    assert angle[0].aux_count == 4
    # Campo repetido, DOCTYPE com entidade, XML quebrado e
    # XML sem registros: recusas nomeadas, sem último-vence.
    bad_inputs = [
        ("<records><record><key>AB00CD</key>"
         "<key>AB00CE</key><mask_flags>F2</mask_flags>"
         "<mask_textures>A;B;C;D;P</mask_textures>"
         "</record></records>"),
        ('<?xml version="1.0"?><!DOCTYPE data '
         '[<!ENTITY x "y">]><data/>'),
        '<?xml version="1.0"?><data><row><key>AB00CD</key>',
        ('<?xml version="1.0"?><data><row><a>1</a></row>'
         "</data>"),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_yaml_export_loads_same_table():
    # Exportação YAML (dump de ferramenta/config): caía no
    # caminho CSV e a exportação inteira morria como "sem
    # cabeçalho reconhecido", mesmo com dados válidos.
    rows = mf.load_rows(
        "---\n"
        "# exportado da tabela local\n"
        "- key: AB00CD\n"
        "  mask_flags: 0xF2\n"
        "  mask_textures: [A, B, C, D, PRINT]\n"
        "- key: AB00CE\n"
        "  mask_flags: C0\n"
        "  mask_textures:\n"
        "    - '0'\n"
        "    - '0'\n"
        "    - '0'\n"
        "    - '0'\n"
        "    - PRINT\n")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Embrulho records:, dump indexado pela chave, flow
    # mapping, slots por nome e sequência no nível da
    # chave: a mesma tabela.
    wrapped = mf.load_rows(
        "records:\n"
        "  - key: AB00CD\n"
        "    mask_flags: F2\n"
        "    mask_textures: A;B;C;D;PRINT\n")
    indexed = mf.load_rows(
        "AB00CD:\n"
        "  mask_flags: F2\n"
        "  mask_textures: [A, B, C, D, PRINT]\n")
    flow = mf.load_rows(
        "- {key: AB00CD, mask_flags: F2, "
        "mask_textures: [A, B, C, D, PRINT]}\n")
    slots = mf.load_rows(
        "- key: AB00CD\n"
        "  mask_flags: F2\n"
        "  mask_textures:\n"
        "    slot0: A\n"
        "    slot1: B\n"
        "    slot2: C\n"
        "    slot3: D\n"
        "    slot4: PRINT\n")
    same_level = mf.load_rows(
        "- key: AB00CD\n"
        "  mask_flags: F2\n"
        "  mask_textures:\n"
        "  - A\n"
        "  - B\n"
        "  - C\n"
        "  - D\n"
        "  - PRINT\n")
    assert wrapped == indexed == flow == slots == same_level \
        == rows[:1]
    # CSV segue CSV, nunca vira YAML por engano.
    csv_rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "AB00CD,F2,A;B;C;D;PRINT")
    assert csv_rows == rows[:1]
    # Campo duplicado, âncora, tabulação e flow não
    # fechado: recusas nomeadas, sem último-vence.
    bad_inputs = [
        ("- key: AB00CD\n"
         "  key: AB00CE\n"
         "  mask_flags: F2\n"
         "  mask_textures: [A, B, C, D, P]\n"),
        ("- key: &peca AB00CD\n"
         "  mask_flags: F2\n"
         "  mask_textures: [A, B, C, D, P]\n"),
        "- key: AB00CD\n\tmask_flags: F2\n",
        ("- key: AB00CD\n"
         "  mask_flags: F2\n"
         "  mask_textures: [A, B, C, D, P\n"),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_toml_export_loads_same_table():
    # Exportação TOML (dump de ferramenta/config):
    # "[[records]]" caía no caminho JSON e a exportação
    # inteira morria como "JSON/NDJSON inválido na linha 1",
    # mesmo com dados válidos.
    rows = mf.load_rows(
        "# exportado da tabela local\n"
        "[[records]]\n"
        'key = "AB00CD"\n'
        "mask_flags = 0xF2\n"
        'mask_textures = ["A", "B", "C", "D", "PRINT"]\n'
        "[[records]]\n"
        'key = "AB00CE"\n'
        'mask_flags = "C0"\n'
        'mask_textures = ["0", "0", "0", "0", "PRINT"]\n')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Dump indexado pela chave, embrulho com inline tables,
    # [records.chave] com slots por nome e registro único
    # no topo: a mesma tabela.
    indexed = mf.load_rows(
        "[AB00CD]\n"
        'mask_flags = "F2"\n'
        'mask_textures = "A;B;C;D;PRINT"\n')
    wrapped = mf.load_rows(
        'records = [{key = "AB00CD", mask_flags = "F2", '
        'mask_textures = ["A", "B", "C", "D", "PRINT"]}]\n')
    nested = mf.load_rows(
        "[records.AB00CD]\n"
        'mask_flags = "F2"\n'
        'mask_textures = {slot0 = "A", slot1 = "B", '
        'slot2 = "C", slot3 = "D", slot4 = "PRINT"}\n')
    single = mf.load_rows(
        'key = "AB00CD"\n'
        "mask_flags = 242\n"
        'mask_textures = ["A", "B", "C", "D", "PRINT"]\n')
    assert indexed == wrapped == nested == single == rows[:1]
    # CSV e YAML seguem nos seus caminhos, nunca viram TOML.
    csv_rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "AB00CD,F2,A;B;C;D;PRINT")
    yaml_rows = mf.load_rows(
        "- key: AB00CD\n"
        "  mask_flags: F2\n"
        "  mask_textures: [A, B, C, D, PRINT]\n")
    assert csv_rows == yaml_rows == rows[:1]
    # Campo duplicado, array não fechado e valor sem aspas:
    # recusas nomeadas, sem último-vence.
    bad_inputs = [
        ("[[records]]\n"
         'key = "AB00CD"\n'
         'key = "AB00CE"\n'
         'mask_flags = "F2"\n'
         'mask_textures = ["A", "B", "C", "D", "P"]\n'),
        ("[[records]]\n"
         'key = "AB00CD"\n'
         'mask_flags = "F2"\n'
         'mask_textures = ["A", "B"\n'),
        ('key = "AB00CD"\n'
         "mask_flags = F2\n"
         'mask_textures = ["A", "B", "C", "D", "P"]\n'),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)


def test_ini_export_loads_same_table():
    # Exportação INI (dump de ferramenta/config, uma seção
    # por peça): "[AB00CD]" caía no caminho JSON e a
    # exportação inteira morria como "JSON/NDJSON inválido
    # na linha 1", mesmo com dados válidos.
    rows = mf.load_rows(
        "; exportado da tabela local\n"
        "[AB00CD]\n"
        "mask_flags = F2\n"
        "mask_textures = A|B|C|D|PRINT\n"
        "[AB00CE]\n"
        "mask_flags = C0\n"
        "mask_textures = 0|0|0|0|PRINT\n")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Flags numéricas com texturas sem aspas (denuncia TOML
    # pelo dígito, mas é INI), seções numeradas com a chave
    # dentro, slots por nome, registro único embrulhado e
    # valores entre aspas: a mesma tabela.
    numeric = mf.load_rows(
        "[AB00CD]\n"
        "mask_flags = 242\n"
        "mask_textures = A;B;C;D;PRINT\n")
    numbered = mf.load_rows(
        "[record_1]\n"
        "key = AB00CE\n"
        "mask_flags: C0\n"
        "mask_textures: 0;0;0;0;PRINT\n"
        "[record_0]\n"
        "key = AB00CD\n"
        "mask_flags: F2\n"
        "mask_textures: A;B;C;D;PRINT\n")
    slots = mf.load_rows(
        "[AB00CD]\n"
        "mask_flags = F2\n"
        "slot0 = A\nslot1 = B\nslot2 = C\nslot3 = D\n"
        "slot4 = PRINT\n")
    single = mf.load_rows(
        "[record]\n"
        "key = AB00CD\n"
        "mask_flags = F2\n"
        "mask_textures = A;B;C;D;PRINT\n")
    quoted = mf.load_rows(
        "[AB00CD]\n"
        'mask_flags = "F2"\n'
        'mask_textures = "A;B;C;D;PRINT"\n')
    assert numeric == slots == single == quoted == rows[:1]
    assert numbered == rows
    # TOML e CSV seguem nos seus caminhos, nunca viram INI.
    toml_rows = mf.load_rows(
        "[[records]]\n"
        'key = "AB00CD"\n'
        "mask_flags = 0xF2\n"
        'mask_textures = ["A", "B", "C", "D", "PRINT"]\n')
    csv_rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "AB00CD,F2,A;B;C;D;PRINT")
    assert toml_rows == csv_rows == rows[:1]
    # Seção/campo duplicado, DEFAULT vazando campos, chave
    # interna divergente e campo sem valor: recusas
    # nomeadas, sem último-vence e sem vazar a chave.
    bad_inputs = [
        ("[AB00CD]\nmask_flags = F2\n"
         "mask_textures = A;B;C;D;P\n"
         "[AB00CD]\nmask_flags = C0\n"
         "mask_textures = 0;0;0;0;P\n"),
        ("[AB00CD]\nmask_flags = F2\nmask_flags = C0\n"
         "mask_textures = A;B;C;D;P\n"),
        ("[DEFAULT]\nmask_flags = F2\n"
         "[AB00CD]\nmask_textures = A;B;C;D;P\n"),
        ("[AB00CD]\nkey = AB00CE\nmask_flags = F2\n"
         "mask_textures = A;B;C;D;P\n"),
        ("[AB00CD]\nmask_flags\n"
         "mask_textures = A;B;C;D;P\n"),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_sql_export_loads_same_table():
    # Exportação SQL (sqlite .dump/mysqldump/ferramenta):
    # caía no caminho CSV e morria como "Sem linhas na
    # exportação", mesmo com dados válidos.
    rows = mf.load_rows(
        "INSERT INTO mask_flags (key, mask_flags, "
        "mask_textures) VALUES "
        "('AB00CD', 'F2', 'A;B;C;D;PRINT'), "
        "('AB00CE', 'C0', '0;0;0;0;PRINT');")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # .dump sem lista de colunas (ordem do CREATE TABLE,
    # coluna chamada "key" não é constraint), posicional
    # 7 valores, mysqldump com comentários condicionais e
    # LOCK, SET do MySQL e slots por nome: a mesma tabela.
    dump = mf.load_rows(
        "PRAGMA foreign_keys=OFF;\nBEGIN TRANSACTION;\n"
        "CREATE TABLE mask_flags (key TEXT PRIMARY KEY, "
        "mask_flags TEXT, mask_textures TEXT);\n"
        "INSERT INTO mask_flags VALUES"
        "('AB00CD','F2','A;B;C;D;PRINT');\nCOMMIT;")
    positional = mf.load_rows(
        "INSERT INTO t VALUES "
        "('AB00CD', 242, 'A','B','C','D','PRINT');")
    mysql = mf.load_rows(
        "-- dump\n/*!40100 SET @OLD=@@SQL_MODE */;\n"
        "LOCK TABLES `mask_flags` WRITE;\n"
        "INSERT INTO `mask_flags` VALUES "
        "('AB00CD','F2','A;B;C;D;PRINT');\nUNLOCK TABLES;")
    mysql_set = mf.load_rows(
        "INSERT INTO mask_flags SET key='AB00CD', "
        "mask_flags=0xF2, mask_textures='A;B;C;D;PRINT';")
    slots = mf.load_rows(
        "INSERT INTO t (key, mask_flags, slot0, slot1, "
        "slot2, slot3, slot4) VALUES "
        "('AB00CD','F2','A','B','C','D','PRINT') "
        "ON CONFLICT DO NOTHING;")
    assert dump == positional == mysql == mysql_set == slots \
        == rows[:1]
    # CSV segue no seu caminho, nunca vira SQL.
    csv_rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "AB00CD,F2,A;B;C;D;PRINT")
    assert csv_rows == rows[:1]
    # Coluna duplicada, largura errada, INSERT…SELECT,
    # valor não literal, instrução estranha e cláusula que
    # mudaria o valor gravado: recusas nomeadas, sem
    # último-vence e sem vazar a chave.
    bad_inputs = [
        ("INSERT INTO t (key, key, mask_flags, "
         "mask_textures) VALUES "
         "('AB00CD','X','F2','A;B;C;D;P');"),
        ("INSERT INTO t (key, mask_flags) VALUES "
         "('AB00CD','F2','extra');"),
        "INSERT INTO t SELECT * FROM other;",
        ("INSERT INTO t (key, mask_flags, mask_textures) "
         "VALUES ('AB00CD', upper('f2'), 'A;B;C;D;P');"),
        ("DELETE FROM t; INSERT INTO t VALUES "
         "('AB00CD','F2','A;B;C;D;P');"),
        ("INSERT INTO t (key, mask_flags, mask_textures) "
         "VALUES ('AB00CD','F2','A;B;C;D;P') "
         "ON DUPLICATE KEY UPDATE mask_flags='C0';"),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_sqlite_binary_export_loads_same_table():
    # Banco SQLite binário (.db/.sqlite da ferramenta): caía
    # no decode cp1252 e morria com UnicodeDecodeError cru.
    import sqlite3

    def database(*statements):
        connection = sqlite3.connect(":memory:")
        for statement in statements:
            connection.execute(statement)
        raw = connection.serialize()
        connection.close()
        return raw

    rows = mf.load_rows(database(
        "CREATE TABLE mask_flags (key TEXT, mask_flags TEXT, "
        "mask_textures TEXT)",
        "INSERT INTO mask_flags VALUES "
        "('AB00CD','F2','A;B;C;D;PRINT'),"
        "('AB00CE','C0','0;0;0;0;PRINT')"))
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Tabela auxiliar ignorada, posicional 7 colunas, slots
    # por nome e BLOB de texto: a mesma tabela.
    positional = mf.load_rows(database(
        "CREATE TABLE meta (a TEXT)",
        "INSERT INTO meta VALUES ('x')",
        "CREATE TABLE t (a,b,c,d,e,f,g)",
        "INSERT INTO t VALUES "
        "('AB00CD',242,'A','B','C','D','PRINT')"))
    slots = mf.load_rows(database(
        "CREATE TABLE t (key, mask_flags, slot0, slot1, "
        "slot2, slot3, slot4)",
        "INSERT INTO t VALUES "
        "(CAST('AB00CD' AS BLOB),'F2','A','B','C','D','PRINT')"))
    assert positional == slots == rows[:1]
    # Sem tabela MaskFlags, duas válidas diferentes e banco
    # corrompido: recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        database("CREATE TABLE t (a TEXT)",
                 "INSERT INTO t VALUES ('AB00CD')"),
        database(
            "CREATE TABLE a (key,mask_flags,mask_textures)",
            "INSERT INTO a VALUES ('AB00CD','F2','A;B;C;D;P')",
            "CREATE TABLE b (key,mask_flags,mask_textures)",
            "INSERT INTO b VALUES ('AB00CE','C0','0;0;0;0;P')"),
        b"SQLite format 3\x00" + b"\x00" * 100,
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_dbf_binary_export_loads_same_table():
    # Arquivo dBase (.dbf de ferramenta antiga/GIS): caía no
    # decode cp1252 e morria sem carregar a tabela.
    def dbf(fields, records):
        # fields: (nome, tipo, largura); records: lista de
        # tuplas de valores (ou ("*", valores) p/ excluído).
        header_len = 32 + 32 * len(fields) + 1
        record_len = 1 + sum(f[2] for f in fields)
        out = bytearray(32)
        out[0] = 0x03
        out[4:8] = len(records).to_bytes(4, "little")
        out[8:10] = header_len.to_bytes(2, "little")
        out[10:12] = record_len.to_bytes(2, "little")
        for name, kind, width in fields:
            descriptor = bytearray(32)
            descriptor[:len(name)] = name.encode()
            descriptor[11] = ord(kind)
            descriptor[16] = width
            out += descriptor
        out += b"\x0d"
        for record in records:
            deleted = record[0] == "*"
            values = record[1] if deleted else record
            out += b"*" if deleted else b" "
            for (_name, kind, width), value in zip(
                    fields, values):
                if kind == "I":
                    out += int(value).to_bytes(
                        4, "little", signed=True)
                else:
                    out += str(value).encode().ljust(
                        width)[:width]
        return bytes(out) + b"\x1a"

    # MASK_TEXTU: nome truncado em 10 pelo formato.
    rows = mf.load_rows(dbf(
        [("KEY", "C", 8), ("MASK_FLAGS", "C", 4),
         ("MASK_TEXTU", "C", 24)],
        [("AB00CD", "F2", "A;B;C;D;PRINT"),
         ("AB00CE", "C0", "0;0;0;0;PRINT"),
         ("*", ("AB00CF", "FF", "A;B;C;D;PRINT"))]))
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Flags numéricas (N e I binário), slots por nome e
    # posicional 7 campos: a mesma tabela.
    numeric = mf.load_rows(dbf(
        [("KEY", "C", 8), ("MASK_FLAGS", "N", 4),
         ("MASK_TEXTU", "C", 24)],
        [("AB00CD", "242", "A;B;C;D;PRINT")]))
    binary = mf.load_rows(dbf(
        [("KEY", "C", 8), ("MASK_FLAGS", "I", 4),
         ("MASK_TEXTU", "C", 24)],
        [("AB00CD", 242, "A;B;C;D;PRINT")]))
    slots = mf.load_rows(dbf(
        [("KEY", "C", 8), ("MASK_FLAGS", "C", 4)] + [
            (f"SLOT{slot}", "C", 8) for slot in range(5)],
        [("AB00CD", "F2", "A", "B", "C", "D", "PRINT")]))
    positional = mf.load_rows(dbf(
        [("A", "C", 8), ("B", "C", 4), ("C", "C", 24)],
        [("AB00CD", "F2", "A;B;C;D;PRINT")]))
    assert numeric == binary == slots == positional == rows[:1]
    # Sem colunas reconhecidas, truncado e largura divergente:
    # recusas nomeadas, sem vazar a chave.
    good = dbf([("KEY", "C", 8), ("MASK_FLAGS", "C", 4),
                ("MASK_TEXTU", "C", 24)],
               [("AB00CD", "F2", "A;B;C;D;P")])
    bad_inputs = [
        dbf([("A", "C", 8)], [("AB00CD",)]),
        good[:len(good) - 10],
        good[:10] + (99).to_bytes(2, "little") + good[12:],
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_python_literal_export_loads_same_table():
    # Dump repr() de console/ferramenta Python (aspas simples):
    # caía no caminho JSON e morria como "JSON/NDJSON inválido
    # na linha 1". Nada é executado: só valores literais.
    rows = mf.load_rows(
        "[{'key': 'AB00CD', 'mask_flags': 'F2', "
        "'mask_textures': ['A', 'B', 'C', 'D', 'PRINT']}, "
        "{'key': 'AB00CE', 'mask_flags': 0xC0, "
        "'mask_textures': ('0', '0', '0', '0', 'PRINT')}]")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Indexado pela chave, {"records": [...]}, slots por nome,
    # tuplas posicionais 3/7 e tupla única: a mesma tabela.
    indexed = mf.load_rows(
        "{'AB00CD': {'mask_flags': 'F2', "
        "'mask_textures': 'A;B;C;D;PRINT'}}")
    wrapped = mf.load_rows(
        "{'records': [{'key': 'AB00CD', 'mask_flags': 242, "
        "'slot0': 'A', 'slot1': 'B', 'slot2': 'C', "
        "'slot3': 'D', 'slot4': 'PRINT'}]}")
    positional = mf.load_rows(
        "[('AB00CD', 'F2', 'A;B;C;D;PRINT')]")
    single = mf.load_rows(
        "('AB00CD', 'F2', 'A', 'B', 'C', 'D', 'PRINT')")
    assert indexed == wrapped == positional == single == rows[:1]
    # Campo duplicado, nome solto, chamada e largura errada:
    # recusas nomeadas, sem executar e sem vazar a chave.
    bad_inputs = [
        ("[{'key': 'AB00CD', 'key': 'AB00CE', "
        "'mask_flags': 'F2', 'mask_textures': 'A;B;C;D;P'}]"),
        ("[{'key': AB00CD, 'mask_flags': 'F2', "
        "'mask_textures': 'A;B;C;D;P'}]"),
        ("[{'key': 'AB00CD', 'mask_flags': eval('242'), "
        "'mask_textures': 'A;B;C;D;P'}]"),
        "[('AB00CD', 'F2')]",
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_lua_table_export_loads_same_table():
    # Tabela Lua de ferramenta de jogo/mod: caía no caminho CSV
    # e morria como "sem cabeçalho reconhecido". Nada é
    # executado: só valores literais.
    rows = mf.load_rows(
        "return { {key = 'AB00CD', mask_flags = 'F2', "
        "mask_textures = {'A', 'B', 'C', 'D', 'PRINT'}}, "
        "{key = 'AB00CE', mask_flags = 0xC0, "
        "mask_textures = '0;0;0;0;PRINT'} }")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Indexado pela chave, records = {...}, slots por nome,
    # tabela única e posicionais 3/7: a mesma tabela.
    indexed = mf.load_rows(
        "{['AB00CD'] = {mask_flags = 'F2', "
        "mask_textures = 'A;B;C;D;PRINT'}}")
    wrapped = mf.load_rows(
        "records = {{key = 'AB00CD', mask_flags = 242, "
        "slot0 = 'A', slot1 = 'B', slot2 = 'C', "
        "slot3 = 'D', slot4 = 'PRINT'}}")
    single = mf.load_rows(
        "{key = 'AB00CD', mask_flags = 'F2', "
        "mask_textures = 'A;B;C;D;PRINT'}")
    positional = mf.load_rows(
        "return {{'AB00CD', 'F2', 'A;B;C;D;PRINT'}}")
    assert indexed == wrapped == single == positional == rows[:1]
    # Campo duplicado, nome solto, chamada, concatenação e
    # largura errada: recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        ("return {{key = 'AB00CD', key = 'AB00CE', "
         "mask_flags = 'F2', mask_textures = 'A;B;C;D;P'}}"),
        ("return {{key = AB00CD, mask_flags = 'F2', "
         "mask_textures = 'A;B;C;D;P'}}"),
        ("return {{key = 'AB00CD', "
         "mask_flags = tonumber('242'), "
         "mask_textures = 'A;B;C;D;P'}}"),
        ("return {{key = 'AB00CD', mask_flags = 'F2' .. '', "
         "mask_textures = 'A;B;C;D;P'}}"),
        "return {{'AB00CD', 'F2'}}",
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_js_json5_export_loads_same_table():
    # Objeto JS/JSON5 de ferramenta web/console: chave sem
    # aspas e vírgula final caíam no caminho JSON e morriam
    # como "JSON/NDJSON inválido na linha 1". Nada é
    # executado: só valores literais.
    rows = mf.load_rows(
        "// exportado da ferramenta\n"
        "[{key: 'AB00CD', mask_flags: 'F2', "
        "mask_textures: ['A', 'B', 'C', 'D', 'PRINT'],}, "
        "{key: 'AB00CE', mask_flags: 0xC0, "
        "mask_textures: '0;0;0;0;PRINT'}]")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Atribuição, indexado pela chave, {records: [...]}, slots
    # por nome, objeto único e posicionais 3/7: a mesma tabela.
    assigned = mf.load_rows(
        "const records = [{key: 'AB00CD', mask_flags: 242, "
        "slot0: 'A', slot1: 'B', slot2: 'C', slot3: 'D', "
        "slot4: 'PRINT'}];")
    indexed = mf.load_rows(
        "{AB00CD: {mask_flags: 'F2', "
        "mask_textures: 'A;B;C;D;PRINT'}}")
    wrapped = mf.load_rows(
        "export default {records: [{key: 'AB00CD', "
        "mask_flags: 'F2', mask_textures: 'A;B;C;D;PRINT'}]}")
    single = mf.load_rows(
        "{key: 'AB00CD', mask_flags: 'F2', "
        "mask_textures: 'A;B;C;D;PRINT',}")
    positional = mf.load_rows(
        "module.exports = [['AB00CD', 'F2', 'A;B;C;D;PRINT']];")
    assert assigned == indexed == wrapped == single \
        == positional == rows[:1]
    # Campo duplicado, nome solto, chamada, spread, template
    # interpolado e largura errada: recusas nomeadas, sem
    # vazar a chave.
    bad_inputs = [
        ("[{key: 'AB00CD', key: 'AB00CE', mask_flags: 'F2', "
         "mask_textures: 'A;B;C;D;P'}]"),
        ("[{key: AB00CD, mask_flags: 'F2', "
         "mask_textures: 'A;B;C;D;P'}]"),
        ("[{key: 'AB00CD', mask_flags: parseInt('242'), "
         "mask_textures: 'A;B;C;D;P'}]"),
        ("[{key: 'AB00CD', ...base, mask_flags: 'F2', "
         "mask_textures: 'A;B;C;D;P'}]"),
        ("[{key: `AB00${'CD'}`, mask_flags: 'F2', "
         "mask_textures: 'A;B;C;D;P'}]"),
        "[['AB00CD', 'F2']]",
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_php_array_export_loads_same_table():
    # Dump PHP de ferramenta web (var_export/print_r): caía no
    # caminho CSV e morria como "sem cabeçalho reconhecido".
    # Nada é executado: só valores literais.
    rows = mf.load_rows(
        "<?php return array(array('key' => 'AB00CD', "
        "'mask_flags' => 'F2', 'mask_textures' => "
        "array('A', 'B', 'C', 'D', 'PRINT')), "
        "array('key' => 'AB00CE', 'mask_flags' => 0xC0, "
        "'mask_textures' => '0;0;0;0;PRINT'));")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # print_r, atribuição com slots por nome, indexado pela
    # chave, ['records' => [...]], array único e posicional
    # com chaves numéricas: a mesma tabela.
    printed = mf.load_rows(
        "Array\n(\n    [0] => Array\n        (\n"
        "            [key] => AB00CD\n"
        "            [mask_flags] => F2\n"
        "            [mask_textures] => A;B;C;D;PRINT\n"
        "        )\n)\n")
    assigned = mf.load_rows(
        "$records = [['key' => 'AB00CD', 'mask_flags' => 242, "
        "'slot0' => 'A', 'slot1' => 'B', 'slot2' => 'C', "
        "'slot3' => 'D', 'slot4' => 'PRINT']];")
    indexed = mf.load_rows(
        "['AB00CD' => ['mask_flags' => 'F2', "
        "'mask_textures' => 'A;B;C;D;PRINT']]")
    wrapped = mf.load_rows(
        "['records' => [['key' => 'AB00CD', "
        "'mask_flags' => 'F2', "
        "'mask_textures' => 'A;B;C;D;PRINT']]]")
    single = mf.load_rows(
        "['key' => 'AB00CD', 'mask_flags' => 'F2', "
        "'mask_textures' => 'A;B;C;D;PRINT']")
    positional = mf.load_rows(
        "[[0 => 'AB00CD', 1 => 'F2', "
        "2 => 'A;B;C;D;PRINT'],]")
    assert printed == assigned == indexed == wrapped \
        == single == positional == rows[:1]
    # Campo duplicado, variável, chamada, interpolação,
    # concatenação e largura errada: recusas nomeadas, sem
    # vazar a chave.
    bad_inputs = [
        ("[['key' => 'AB00CD', 'key' => 'AB00CE', "
         "'mask_flags' => 'F2', "
         "'mask_textures' => 'A;B;C;D;P']]"),
        ("[['key' => $k, 'mask_flags' => 'F2', "
         "'mask_textures' => 'A;B;C;D;P']]"),
        ("[['key' => 'AB00CD', "
         "'mask_flags' => intval('242'), "
         "'mask_textures' => 'A;B;C;D;P']]"),
        ('[[\'key\' => "AB00$x", \'mask_flags\' => \'F2\', '
         '\'mask_textures\' => \'A;B;C;D;P\']]'),
        ("[['key' => 'AB00CD', 'mask_flags' => 'F' . '2', "
         "'mask_textures' => 'A;B;C;D;P']]"),
        "[[0 => 'AB00CD', 1 => 'F2']]",
        ("Array\n(\n    [0] => Array\n        (\n"
         "            [key] => AB00CD\n"
         "            [key] => AB00CE\n"
         "            [mask_flags] => F2\n"
         "            [mask_textures] => A;B;C;D;P\n"
         "        )\n)\n"),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_ruby_hash_export_loads_same_table():
    # Dump Ruby de ferramenta (inspect/hash literal): símbolo
    # caía no caminho PHP e morria como "Array PHP inválido";
    # "%w[...]" e "nil" morriam no JS. Nada é executado: só
    # valores literais.
    rows = mf.load_rows(
        '[{:key => "AB00CD", :mask_flags => "F2", '
        ':mask_textures => ["A", "B", "C", "D", "PRINT"]}, '
        '{"key" => "AB00CE", "mask_flags" => 0xC0, '
        '"mask_textures" => "0;0;0;0;PRINT"}]')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Sintaxe nova com %w/nil, indexado pela chave,
    # {records: [...]} com slots, hash único, atribuição e
    # posicional com %w: a mesma tabela.
    modern = mf.load_rows(
        '[{key: "AB00CD", mask_flags: "F2", '
        'mask_textures: %w[A B C D PRINT], extra: nil}]')
    indexed = mf.load_rows(
        '{"AB00CD" => {mask_flags: "F2", '
        'mask_textures: "A;B;C;D;PRINT"}}')
    wrapped = mf.load_rows(
        '{records: [{key: "AB00CD", mask_flags: "F2", '
        'slot0: "A", slot1: "B", slot2: "C", slot3: "D", '
        'slot4: "PRINT"}]}')
    single = mf.load_rows(
        '{key: "AB00CD", mask_flags: "F2", '
        'mask_textures: "A;B;C;D;PRINT"}')
    assigned = mf.load_rows(
        'records = [{:key => "AB00CD", :mask_flags => "F2", '
        ':mask_textures => %i[A B C D PRINT]}];')
    positional = mf.load_rows(
        '[["AB00CD", "F2", %w[A B C D PRINT]],]')
    assert modern == indexed == wrapped == single \
        == assigned == positional == rows[:1]
    # Campo duplicado (símbolo vs string), interpolação,
    # chamada, constante e largura errada: recusas nomeadas,
    # sem vazar a chave.
    bad_inputs = [
        ('[{key: "AB00CD", :key => "AB00CE", '
         'mask_flags: "F2", mask_textures: "A;B;C;D;P"}]'),
        ('[{:key => "AB00#{x}", :mask_flags => "F2", '
         ':mask_textures => "A;B;C;D;P"}]'),
        ('[{:key => "AB00CD", :mask_flags => "F2".to_i, '
         ':mask_textures => "A;B;C;D;P"}]'),
        ('[{:key => KEY, :mask_flags => "F2", '
         ':mask_textures => "A;B;C;D;P"}]'),
        "[[%w[AB00CD F2]]]",
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_perl_dumper_export_loads_same_table():
    # Dump Perl de ferramenta (Data::Dumper): "$VAR1 =" caía
    # no caminho Ruby e morria como "nome/expressão não
    # suportada". Nada é executado: só valores literais.
    rows = mf.load_rows(
        "$VAR1 = [ { 'key' => 'AB00CD', "
        "'mask_flags' => 'F2', 'mask_textures' => "
        "['A', 'B', 'C', 'D', 'PRINT'] }, "
        "{ 'key' => 'AB00CE', 'mask_flags' => 0xC0, "
        "'mask_textures' => '0;0;0;0;PRINT' } ];")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Bareword/qw/undef, indexado com bless, {records => [...]}
    # com slots, hash único e posicional: a mesma tabela.
    modern = mf.load_rows(
        "my $records = [{ key => 'AB00CD', "
        "mask_flags => 242, "
        "mask_textures => [qw(A B C D PRINT)], "
        "extra => undef }];")
    indexed = mf.load_rows(
        "$VAR1 = bless( { 'AB00CD' => { "
        "'mask_flags' => 'F2', 'mask_textures' => "
        "'A;B;C;D;PRINT' } }, 'Tabela' );")
    wrapped = mf.load_rows(
        "{ records => [{ key => 'AB00CD', "
        "mask_flags => 'F2', slot0 => 'A', slot1 => 'B', "
        "slot2 => 'C', slot3 => 'D', slot4 => 'PRINT' }] }")
    single = mf.load_rows(
        "{ key => 'AB00CD', mask_flags => 'F2', "
        "mask_textures => 'A;B;C;D;PRINT' }")
    positional = mf.load_rows(
        "[['AB00CD', 'F2', [qw(A B C D PRINT)]],]")
    assert modern == indexed == wrapped == single \
        == positional == rows[:1]
    # Campo duplicado, variável, chamada, interpolação,
    # concatenação e largura errada: recusas nomeadas, sem
    # vazar a chave.
    bad_inputs = [
        ("$VAR1 = [{ key => 'AB00CD', key => 'AB00CE', "
         "mask_flags => 'F2', "
         "mask_textures => 'A;B;C;D;P' }];"),
        ("$VAR1 = [{ key => $k, mask_flags => 'F2', "
         "mask_textures => 'A;B;C;D;P' }];"),
        ("$VAR1 = [{ key => 'AB00CD', "
         "mask_flags => hex('F2'), "
         "mask_textures => 'A;B;C;D;P' }];"),
        ('$VAR1 = [{ key => "AB00$x", mask_flags => \'F2\', '
         "mask_textures => 'A;B;C;D;P' }];"),
        ("$VAR1 = [{ key => 'AB00CD', "
         "mask_flags => 'F' . '2', "
         "mask_textures => 'A;B;C;D;P' }];"),
        "$VAR1 = [[qw(AB00CD F2)]];",
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_powershell_hashtable_export_loads_same_table():
    # Dump PowerShell de ferramenta Windows: "@{...}" caía
    # no TOML e "$records = @(...)" no Ruby, morrendo
    # nomeados. Nada é executado: só valores literais.
    rows = mf.load_rows(
        "@(@{key='AB00CD'; mask_flags='F2'; "
        "mask_textures=@('A','B','C','D','PRINT')}, "
        "@{key='AB00CE'; mask_flags=0xC0; "
        "mask_textures='0;0;0;0;PRINT'})")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # PSCustomObject com quebra de linha/$null, indexado com
    # [ordered], @{records=@(...)} com slots e posicional:
    # a mesma tabela.
    modern = mf.load_rows(
        "$records = @([PSCustomObject]@{key=\"AB00CD\"\n"
        "mask_flags=242\n"
        "mask_textures=@(\"A\",\"B\",\"C\",\"D\",\"PRINT\")\n"
        "extra=$null})")
    indexed = mf.load_rows(
        "@{'AB00CD'=[ordered]@{mask_flags='F2'; "
        "mask_textures='A;B;C;D;PRINT'}}")
    wrapped = mf.load_rows(
        "@{records=@(@{key='AB00CD'; mask_flags='F2'; "
        "slot0='A'; slot1='B'; slot2='C'; slot3='D'; "
        "slot4='PRINT'})}")
    positional = mf.load_rows(
        "@(@('AB00CD','F2',@('A','B','C','D','PRINT')))")
    assert modern == indexed == wrapped == positional \
        == rows[:1]
    # Campo duplicado (inclusive mudando a caixa: hashtable
    # do PowerShell é case-insensitive), variável,
    # interpolação, concatenação, método e largura errada:
    # recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        ("@(@{key='AB00CD'; Key='AB00CE'; "
         "mask_flags='F2'; mask_textures='A;B;C;D;P'})"),
        ("@(@{key=$k; mask_flags='F2'; "
         "mask_textures='A;B;C;D;P'})"),
        ('@(@{key="AB00$x"; mask_flags=\'F2\'; '
         "mask_textures='A;B;C;D;P'})"),
        ("@(@{key='AB00CD'; mask_flags='F'+'2'; "
         "mask_textures='A;B;C;D;P'})"),
        ("@(@{key='AB00CD'; "
         "mask_flags='F2'.ToString(); "
         "mask_textures='A;B;C;D;P'})"),
        "@(@('AB00CD','F2'))",
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_csharp_initializer_export_loads_same_table():
    # Dump C# de ferramenta .NET: "new[] { new { ... } }"
    # caía no TOML e morria nomeado. Nada é executado: só
    # valores literais.
    rows = mf.load_rows(
        'new[] { new { key = "AB00CD", mask_flags = "F2", '
        'mask_textures = new[] {"A","B","C","D","PRINT"} }, '
        'new Record { Key = "AB00CE", MaskFlags = 0xC0, '
        'MaskTextures = "0;0;0;0;PRINT" } }')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Dictionary indexado (["chave"] = e { chave, valor }),
    # new { records = ... } com slots/$null e posicional:
    # a mesma tabela.
    indexed = mf.load_rows(
        'var records = new Dictionary<string, object> { '
        '["AB00CD"] = new { mask_flags = "F2", '
        'mask_textures = @"A;B;C;D;PRINT" } };')
    pair = mf.load_rows(
        'new Dictionary<string, object> { { "AB00CD", '
        'new { mask_flags = 242, slot0 = "A", slot1 = "B", '
        'slot2 = "C", slot3 = "D", slot4 = "PRINT", '
        'extra = null } } }')
    wrapped = mf.load_rows(
        'new { records = new List<object> { new { '
        'key = "AB00CD", mask_flags = "F2", '
        'mask_textures = new List<string> '
        '{"A","B","C","D","PRINT"} } } }')
    positional = mf.load_rows(
        'new[] { new object[] { "AB00CD", "F2", '
        'new[] {"A","B","C","D","PRINT"} } }')
    assert indexed == pair == wrapped == positional == rows[:1]
    # Campo duplicado, variável, interpolação, concatenação,
    # método/construtor com argumento e largura errada:
    # recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        ('new[] { new { key = "AB00CD", key = "AB00CE", '
         'mask_flags = "F2", mask_textures = "A;B;C;D;P" } }'),
        ('new[] { new { key = k, mask_flags = "F2", '
         'mask_textures = "A;B;C;D;P" } }'),
        ('new[] { new { key = $"AB00{x}", '
         'mask_flags = "F2", mask_textures = "A;B;C;D;P" } }'),
        ('new[] { new { key = "AB00CD", '
         'mask_flags = "F" + "2", '
         'mask_textures = "A;B;C;D;P" } }'),
        ('new[] { new Record("AB00CD") { '
         'mask_flags = "F2", mask_textures = "A;B;C;D;P" } }'),
        'new[] { new object[] { "AB00CD", "F2" } }',
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_java_dump_export_loads_same_table():
    # Dump Java de ferramenta JVM: "List.of(Map.of(...))"
    # caía no CSV e "new ArrayList<>(...)" no C#. Nada é
    # executado: só valores literais.
    rows = mf.load_rows(
        'List.of(Map.of("key", "AB00CD", "mask_flags", "F2", '
        '"mask_textures", List.of("A","B","C","D","PRINT")), '
        'Map.of("key", "AB00CE", "mask_flags", 0xC0, '
        '"mask_textures", "0;0;0;0;PRINT"))')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # ArrayList tipado, Map.ofEntries indexado com slots,
    # Map.of("records", ...) e posicionais (array/record):
    # a mesma tabela.
    typed = mf.load_rows(
        'List<Map<String, Object>> records = new ArrayList<>'
        '(List.of(Map.of("key", "AB00CD", "mask_flags", "F2", '
        '"mask_textures", Arrays.asList'
        '("A","B","C","D","PRINT"))));')
    indexed = mf.load_rows(
        'Map.ofEntries(Map.entry("AB00CD", Map.of('
        '"mask_flags", 242, "slot0", "A", "slot1", "B", '
        '"slot2", "C", "slot3", "D", "slot4", "PRINT")))')
    wrapped = mf.load_rows(
        'var records = Map.of("records", List.of(Map.of('
        '"key", "AB00CD", "mask_flags", "F2", '
        '"mask_textures", "A;B;C;D;PRINT")));')
    positional = mf.load_rows(
        'new String[][]{{"AB00CD", "F2", "A;B;C;D;PRINT"}}')
    record = mf.load_rows(
        'List.of(new Record("AB00CD", "F2", '
        'List.of("A","B","C","D","PRINT")))')
    assert typed == indexed == wrapped == positional \
        == record == rows[:1]
    # Campo duplicado, variável, concatenação, Map.of ímpar,
    # método e largura errada: recusas nomeadas, sem vazar
    # a chave.
    bad_inputs = [
        ('List.of(Map.of("key", "AB00CD", "key", "AB00CE", '
         '"mask_flags", "F2", "mask_textures", "A;B;C;D;P"))'),
        ('List.of(Map.of("key", k, "mask_flags", "F2", '
         '"mask_textures", "A;B;C;D;P"))'),
        ('List.of(Map.of("key", "AB00CD", '
         '"mask_flags", "F" + "2", '
         '"mask_textures", "A;B;C;D;P"))'),
        'List.of(Map.of("key", "AB00CD", "mask_flags"))',
        ('List.of(Map.of("key", "AB00CD", "mask_flags", "F2", '
         '"mask_textures", "A;B;C;D;P").toString())'),
        'new String[][]{{"AB00CD", "F2"}}',
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_go_dump_export_loads_same_table():
    # Dump Go de ferramenta (fmt %#v): "[]main.Record{{...}}"
    # caía no JS e "map[string]Record{...}" no CSV. Nada é
    # executado: só valores literais.
    rows = mf.load_rows(
        '[]main.Record{{Key: "AB00CD", MaskFlags: "F2", '
        'MaskTextures: []string{"A","B","C","D","PRINT"}}, '
        '{Key: "AB00CE", MaskFlags: 0xC0, '
        'MaskTextures: "0;0;0;0;PRINT"}}')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Map indexado com slots, atribuição com map[string]any,
    # {"records": ...}, posicional e struct único: a mesma
    # tabela.
    indexed = mf.load_rows(
        'map[string]main.Record{"AB00CD": {MaskFlags: 242, '
        'Slot0: "A", Slot1: "B", Slot2: "C", Slot3: "D", '
        'Slot4: "PRINT"}}')
    assigned = mf.load_rows(
        'records := []map[string]any{{"key": "AB00CD", '
        '"mask_flags": "F2", "mask_textures": '
        '[]string{"A","B","C","D","PRINT"}}}')
    wrapped = mf.load_rows(
        'map[string]any{"records": []main.Record{{Key: '
        '"AB00CD", MaskFlags: "F2", '
        'MaskTextures: "A;B;C;D;PRINT"}}}')
    positional = mf.load_rows(
        '[][]string{{"AB00CD", "F2", "A;B;C;D;PRINT"}}')
    single = mf.load_rows(
        'main.Record{Key: "AB00CD", MaskFlags: "F2", '
        'MaskTextures: "A;B;C;D;PRINT"}')
    assert indexed == assigned == wrapped == positional \
        == single == rows[:1]
    # Campo duplicado, variável, concatenação, chamada,
    # mistura com/sem chave e largura errada: recusas
    # nomeadas, sem vazar a chave.
    bad_inputs = [
        ('[]main.Record{{Key: "AB00CD", Key: "AB00CE", '
         'MaskFlags: "F2", MaskTextures: "A;B;C;D;P"}}'),
        ('[]main.Record{{Key: k, MaskFlags: "F2", '
         'MaskTextures: "A;B;C;D;P"}}'),
        ('[]main.Record{{Key: "AB00CD", '
         'MaskFlags: "F" + "2", MaskTextures: "A;B;C;D;P"}}'),
        ('[]main.Record{{Key: fmt.Sprintf("AB00CD"), '
         'MaskFlags: "F2", MaskTextures: "A;B;C;D;P"}}'),
        '[]main.Record{{"AB00CD", MaskFlags: "F2"}}',
        '[][]string{{"AB00CD", "F2"}}',
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_rust_dump_export_loads_same_table():
    # Dump Rust de ferramenta (Debug {:#?}/vec!):
    # "vec![Record { ... }]" caía no CSV e "[Record { ... }]"
    # no JS. Nada é executado: só valores literais.
    rows = mf.load_rows(
        'vec![Record { key: "AB00CD", mask_flags: "F2", '
        'mask_textures: vec!["A","B","C","D","PRINT"] }, '
        'Record { key: "AB00CE", mask_flags: 0xC0u8, '
        'mask_textures: ["0","0","0","0","PRINT"] }]')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Mapa indexado (Debug e HashMap::from com Some), array
    # de structs, struct embrulho com records, posicional,
    # tuple struct e const com raw string: a mesma tabela.
    indexed = mf.load_rows(
        '{"AB00CD": Record { mask_flags: 242, slot0: "A", '
        'slot1: "B", slot2: "C", slot3: "D", slot4: "PRINT" }}')
    hashmap = mf.load_rows(
        'let records = HashMap::from([("AB00CD", Record { '
        'mask_flags: "F2", mask_textures: vec![Some("A"), '
        'Some("B"), Some("C"), Some("D"), Some("PRINT")] })]);')
    array = mf.load_rows(
        '[Record { key: "AB00CD", mask_flags: "F2", '
        'mask_textures: "A;B;C;D;PRINT" }]')
    wrapped = mf.load_rows(
        'Export { records: vec![Record { key: "AB00CD", '
        'mask_flags: "F2", mask_textures: "A;B;C;D;PRINT" }] }')
    positional = mf.load_rows(
        'vec![("AB00CD", "F2", "A;B;C;D;PRINT")]')
    tuple_struct = mf.load_rows(
        'vec![Record("AB00CD", "F2", "A;B;C;D;PRINT")]')
    const = mf.load_rows(
        'const RECORDS: &[Record] = &[Record { '
        'key: r#"AB00CD"#, mask_flags: 242, '
        'mask_textures: ["A","B","C","D","PRINT"] }];')
    assert indexed == hashmap == array == wrapped \
        == positional == tuple_struct == const == rows[:1]
    # Campo duplicado, variável/shorthand, concatenação,
    # método, struct update e largura errada: recusas
    # nomeadas, sem vazar a chave.
    bad_inputs = [
        ('vec![Record { key: "AB00CD", key: "AB00CE", '
         'mask_flags: "F2", mask_textures: "A;B;C;D;P" }]'),
        ('vec![Record { key, mask_flags: "F2", '
         'mask_textures: "A;B;C;D;P" }]'),
        ('vec![Record { key: "AB00CD", '
         'mask_flags: "F" + "2", mask_textures: "A;B;C;D;P" }]'),
        ('vec![Record { key: "AB00CD".to_string(), '
         'mask_flags: "F2", mask_textures: "A;B;C;D;P" }]'),
        ('vec![Record { key: "AB00CD", mask_flags: "F2", '
         'mask_textures: "A;B;C;D;P", ..Default::default() }]'),
        'vec![("AB00CD", "F2")]',
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_cpp_initializer_list_export_loads_same_table():
    # Dump C++ de ferramenta (initializer list): o
    # "std::vector<Record> records = {{...}}" caía no CSV
    # posicional e carregava identidade trocada em
    # silêncio (a chave virava o texto da declaração).
    # Nada é executado: só valores literais.
    rows = mf.load_rows(
        'std::vector<Record> records = {'
        '{"AB00CD", 0xF2, {"A","B","C","D","PRINT"}}, '
        '{"AB00CE", 0xC0, {"0","0","0","0","PRINT"}}};')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Designated, array C, mapa indexado (designated e
    # posicional sem chave), include/using, octal/binário,
    # raw string + nullptr/nullopt, std::array com literal
    # adjacente e cast, struct embrulho: a mesma tabela.
    designated = mf.load_rows(
        'std::vector<Record> records = {{.key = "AB00CD", '
        '.mask_flags = "F2", '
        '.mask_textures = {"A","B","C","D","PRINT"}}};')
    carray = mf.load_rows(
        'static const Record kRecords[] = '
        '{{"AB00CD", 242, "A;B;C;D;PRINT"}};')
    indexed = mf.load_rows(
        'std::map<std::string, Record> m = {{"AB00CD", '
        '{.mask_flags = 0xF2, .slot0 = "A", .slot1 = "B", '
        '.slot2 = "C", .slot3 = "D", .slot4 = "PRINT"}}};')
    indexed_positional = mf.load_rows(
        'std::unordered_map<std::string, Record> m'
        '{{"AB00CD", {0xF2, {"A","B","C","D","PRINT"}}}};')
    preamble = mf.load_rows(
        '#include <vector>\nusing namespace std;\n'
        'vector<Record> records = {{"AB00CD", 0b11110010, '
        '{"A","B","C","D","PRINT"}}};')
    octal = mf.load_rows(
        'Record records[] = '
        '{{"AB00CD", 0362, {"A","B","C","D","PRINT"}}};')
    raw_null = mf.load_rows(
        'Record r{.key = R"(AB00CD)", .mask_flags = 0xF2u, '
        '.mask_textures = {std::string("A"), "B", "C", '
        '"D", "PRINT"}};')
    array = mf.load_rows(
        'std::array<Record, 1> records{{{ "AB" "00CD", '
        'static_cast<int>(0xF2), '
        '{"A","B","C","D","PRINT"} }}};')
    wrapped = mf.load_rows(
        'Export{.records = {{"AB00CD", "F2", '
        '"A;B;C;D;PRINT"}}};')
    assert designated == carray == indexed \
        == indexed_positional == preamble == octal \
        == raw_null == array == wrapped == rows[:1]
    # Campo duplicado, variável, concatenação com +,
    # chamada, designated misturado e largura errada:
    # recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        ('std::vector<Record> records = {{.key = "AB00CD", '
         '.key = "AB00CE", .mask_flags = "F2", '
         '.mask_textures = "A;B;C;D;P"}};'),
        ('std::vector<Record> records = '
         '{{key, "F2", "A;B;C;D;P"}};'),
        ('std::vector<Record> records = '
         '{{"AB00CD", "F" + "2", "A;B;C;D;P"}};'),
        ('std::vector<Record> records = '
         '{{"AB00CD", make_flags(), "A;B;C;D;P"}};'),
        ('std::vector<Record> records = '
         '{{.key = "AB00CD", "F2", "A;B;C;D;P"}};'),
        'std::vector<Record> records = {{"AB00CD", "F2"}};',
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_kotlin_dump_export_loads_same_table():
    # Dump Kotlin de ferramenta JVM: o "listOf(mapOf("key"
    # to ...))" caía no CSV e morria como "sem cabeçalho
    # reconhecido". Nada é executado: só valores literais.
    rows = mf.load_rows(
        'val records = listOf('
        'mapOf("key" to "AB00CD", "mask_flags" to "F2", '
        '"mask_textures" to listOf("A","B","C","D","PRINT")), '
        'mapOf("key" to "AB00CE", "mask_flags" to 0xC0, '
        '"mask_textures" to listOf("0","0","0","0","PRINT")))')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Data class nomeada com tipo declarado, mapa indexado
    # com slots, arrayOf posicional, embrulho "records" com
    # Pair e construtor posicional: a mesma tabela.
    named = mf.load_rows(
        'val records: List<Record> = listOf(Record('
        'key = "AB00CD", maskFlags = 0xF2, '
        'maskTextures = listOf("A","B","C","D","PRINT")))')
    indexed = mf.load_rows(
        'mapOf("AB00CD" to Record(maskFlags = 0b11110010, '
        'slot0 = "A", slot1 = "B", slot2 = "C", slot3 = "D", '
        'slot4 = "PRINT"))')
    positional = mf.load_rows(
        'arrayOf(arrayOf("AB00CD", 242, "A;B;C;D;PRINT"))')
    wrapped = mf.load_rows(
        'mapOf("records" to listOf(mapOf('
        'Pair("key", "AB00CD"), Pair("mask_flags", "F2"), '
        'Pair("mask_textures", "A;B;C;D;PRINT"))))')
    ctor = mf.load_rows(
        'const val records = listOf(Record("AB00CD", 242, '
        'listOf("A","B","C","D","PRINT")))')
    assert named == indexed == positional == wrapped == ctor \
        == rows[:1]
    # Campo duplicado, variável, nomeado misturado com
    # posicional, largura errada, template e concatenação:
    # recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        ('listOf(mapOf("key" to "AB00CD", "key" to "AB00CE", '
         '"mask_flags" to "F2", '
         '"mask_textures" to "A;B;C;D;P"))'),
        ('listOf(mapOf("key" to key, "mask_flags" to "F2", '
         '"mask_textures" to "A;B;C;D;P"))'),
        'listOf(Record(key = "AB00CD", "F2", "A;B;C;D;P"))',
        'listOf(arrayOf("AB00CD", "F2"))',
        ('listOf(mapOf("key" to "AB${x}CD", '
         '"mask_flags" to "F2", '
         '"mask_textures" to "A;B;C;D;P"))'),
        ('listOf(mapOf("key" to "AB00CD" + "x", '
         '"mask_flags" to "F2", '
         '"mask_textures" to "A;B;C;D;P"))'),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_swift_dump_export_loads_same_table():
    # Dump Swift de ferramenta macOS/iOS: o dicionário
    # "[\"key\": ...]" caía no JSON e a struct rotulada
    # "Record(key: ...)" no JS, morrendo nomeados. Nada é
    # executado: só valores literais.
    rows = mf.load_rows(
        '[["key": "AB00CD", "mask_flags": "F2", '
        '"mask_textures": ["A","B","C","D","PRINT"]], '
        '["key": "AB00CE", "mask_flags": 0xC0, '
        '"mask_textures": ["0","0","0","0","PRINT"]]]')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Struct rotulada com tipo declarado, mapa indexado com
    # slots, tupla posicional sob "let", embrulho "records",
    # tupla rotulada, Dictionary(uniqueKeysWithValues:) e
    # string raw com slots por índice inteiro: mesma tabela.
    named = mf.load_rows(
        'let records: [Record] = [Record(key: "AB00CD", '
        'maskFlags: 0xF2, '
        'maskTextures: ["A","B","C","D","PRINT"])]')
    indexed = mf.load_rows(
        '["AB00CD": Record(maskFlags: 0b11110010, '
        'slot0: "A", slot1: "B", slot2: "C", slot3: "D", '
        'slot4: "PRINT")]')
    positional = mf.load_rows(
        'let records = [("AB00CD", 242, "A;B;C;D;PRINT")]')
    wrapped = mf.load_rows(
        '["records": [["key": "AB00CD", "mask_flags": "F2", '
        '"mask_textures": "A;B;C;D;PRINT"]]]')
    tupled = mf.load_rows(
        '(key: "AB00CD", maskFlags: 242, '
        'maskTextures: ["A","B","C","D","PRINT"])')
    dictionary = mf.load_rows(
        'let record = Dictionary(uniqueKeysWithValues: '
        '[("key", "AB00CD"), ("mask_flags", "F2"), '
        '("mask_textures", "A;B;C;D;PRINT")])')
    raw = mf.load_rows(
        '[["key": #"AB00CD"#, "mask_flags": 0o362, '
        '"mask_textures": [0: "A", 1: "B", 2: "C", 3: "D", '
        '4: "PRINT"]]]')
    assert named == indexed == positional == wrapped \
        == tupled == dictionary == raw == rows[:1]
    # Campo duplicado, variável, rotulado misturado com
    # posicional, largura errada, interpolação e
    # concatenação: recusas nomeadas, sem vazar a chave.
    bad_inputs = [
        ('[["key": "AB00CD", "key": "AB00CE", '
         '"mask_flags": "F2", '
         '"mask_textures": "A;B;C;D;P"]]'),
        ('[Record(key: someKey, maskFlags: "F2", '
         'maskTextures: "A;B;C;D;P")]'),
        '[Record(key: "AB00CD", "F2", "A;B;C;D;P")]',
        'let records = [("AB00CD", "F2")]',
        (r'[["key": "AB\(x)CD", "mask_flags": "F2", '
         r'"mask_textures": "A;B;C;D;P"]]'),
        ('[["key": "AB00CD" + "x", "mask_flags": "F2", '
         '"mask_textures": "A;B;C;D;P"]]'),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_dart_dump_export_loads_same_table():
    # Dump Dart de ferramenta Flutter/Dart: o literal com
    # genéricos sob "const" caía no JS e o record nomeado
    # no Swift, morrendo nomeados. Nada é executado: só
    # valores literais.
    rows = mf.load_rows(
        "const records = <Map<String, Object?>>["
        "{'key': 'AB00CD', 'maskFlags': 0xF2, "
        "'maskTextures': ['A','B','C','D','PRINT']}, "
        "{'key': 'AB00CE', 'maskFlags': 192, "
        "'maskTextures': ['0','0','0','0','PRINT']}];")
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Record nomeado, construtor com tipo declarado,
    # indexado com slots, record posicional sob "final",
    # embrulho "records", Map.fromEntries/MapEntry,
    # string raw+adjacente, chave símbolo e conjunto de
    # texturas: mesma tabela. Vizinhos JS (chave sem
    # aspas) e Swift (aspas duplas) seguem nos parsers
    # próprios.
    record = mf.load_rows(
        "[(key: 'AB00CD', maskFlags: 242, "
        "maskTextures: ['A','B','C','D','PRINT'])]")
    ctor = mf.load_rows(
        "final List<Record> records = [Record("
        "key: 'AB00CD', maskFlags: 242, "
        "maskTextures: <String>['A','B','C','D','PRINT'])];")
    indexed = mf.load_rows(
        "const x = {'AB00CD': {'maskFlags': 242, "
        "'slot0': 'A', 'slot1': 'B', 'slot2': 'C', "
        "'slot3': 'D', 'slot4': 'PRINT'}};")
    positional = mf.load_rows(
        "final records = [('AB00CD', 242, 'A;B;C;D;PRINT')];")
    wrapped = mf.load_rows(
        "const x = {'records': [{'key': 'AB00CD', "
        "'mask_flags': 'F2', "
        "'mask_textures': 'A;B;C;D;PRINT'}]};")
    entries = mf.load_rows(
        "Map.fromEntries([MapEntry('key', 'AB00CD'), "
        "MapEntry('mask_flags', 'F2'), "
        "MapEntry('mask_textures', 'A;B;C;D;PRINT')])")
    raw = mf.load_rows(
        "[{'key': r'AB00' 'CD', 'mask_flags': 'F2', "
        "'mask_textures': 'A;B;C;D;PRINT'}]")
    symbol = mf.load_rows(
        "[{#key: 'AB00CD', #maskFlags: 242, "
        "#maskTextures: 'A;B;C;D;PRINT'}]")
    texture_set = mf.load_rows(
        "[Record(key: 'AB00CD', maskFlags: 242, "
        "maskTextures: <String>{'A','B','C','D','PRINT'})]")
    assert record == ctor == indexed == positional \
        == wrapped == entries == raw == symbol \
        == texture_set == rows[:1]
    # Campo duplicado, variável, nomeado misturado com
    # posicional, largura errada, interpolação, spread,
    # concatenação e collection if: recusas nomeadas,
    # sem vazar a chave.
    bad_inputs = [
        ("const x = [{'key': 'AB00CD', 'key': 'AB00CE', "
         "'mask_flags': 'F2', "
         "'mask_textures': 'A;B;C;D;P'}];"),
        ("[Record(key: someKey, maskFlags: 'F2', "
         "maskTextures: 'A;B;C;D;P')]"),
        "[(key: 'AB00CD', 'F2', 'A;B;C;D;P')]",
        "final records = [('AB00CD', 'F2')];",
        ("const x = [{'key': 'AB${y}CD', "
         "'mask_flags': 'F2', "
         "'mask_textures': 'A;B;C;D;P'}];"),
        ("const x = <Map<String, Object?>>[...other, "
         "{'key': 'AB00CD', 'mask_flags': 'F2', "
         "'mask_textures': 'A;B;C;D;P'}];"),
        ("[Record(key: 'AB00CD' + 'x', maskFlags: 'F2', "
         "maskTextures: 'A;B;C;D;P')]"),
        ("const x = <Map<String, Object?>>[if (ok) "
         "{'key': 'AB00CD', 'mask_flags': 'F2', "
         "'mask_textures': 'A;B;C;D;P'}];"),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_scala_dump_export_loads_same_table():
    # Dump Scala de ferramenta JVM/Scala: o par
    # "chave" -> valor sob "val ... = List(Map(...))"
    # caía no CSV e a case class em Vector(...) no
    # TOML, morrendo nomeados. Nada é executado: só
    # valores literais.
    rows = mf.load_rows(
        'val records = List(Map("key" -> "AB00CD", '
        '"maskFlags" -> 0xF2, "maskTextures" -> '
        'List("A","B","C","D","PRINT")), '
        'Map("key" -> "AB00CE", "maskFlags" -> 192, '
        '"maskTextures" -> List("0","0","0","0","PRINT")))')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Case class nomeada, indexado com slots sob tipo
    # anotado, Tuple3 posicional, embrulho "records",
    # chave símbolo, cons :: Nil e Some/binário: mesma
    # tabela. Vizinhos Kotlin (listOf) e Java
    # (List.of/Map.of) seguem nos parsers próprios.
    ctor = mf.load_rows(
        'Vector(Record(key = "AB00CD", maskFlags = 242, '
        'maskTextures = Seq("A","B","C","D","PRINT")))')
    indexed = mf.load_rows(
        'val x: Map[String, Any] = Map("AB00CD" -> '
        'Map("maskFlags" -> 242, "slot0" -> "A", '
        '"slot1" -> "B", "slot2" -> "C", "slot3" -> "D", '
        '"slot4" -> "PRINT"))')
    positional = mf.load_rows(
        'List(Tuple3("AB00CD", 242, "A;B;C;D;PRINT"))')
    wrapped = mf.load_rows(
        'Map("records" -> List(Map("key" -> "AB00CD", '
        '"mask_flags" -> "F2", '
        '"mask_textures" -> "A;B;C;D;PRINT")))')
    symbol = mf.load_rows(
        "List(Map('key -> \"AB00CD\", 'maskFlags -> 242, "
        "'maskTextures -> \"A;B;C;D;PRINT\"))")
    cons = mf.load_rows(
        'Record(key = "AB00CD", maskFlags = 242, '
        'maskTextures = "A;B;C;D;PRINT") :: Nil')
    some = mf.load_rows(
        'val records: List[Record] = List(Record('
        'key = "AB00CD", maskFlags = 0b11110010, '
        'maskTextures = Some(List("A","B","C","D",'
        '"PRINT"))))')
    assert ctor == indexed == positional == wrapped \
        == symbol == cons == some == rows[:1]
    # Campo duplicado, variável, nomeado misturado com
    # posicional, largura errada, interpolação,
    # concatenação e spread: recusas nomeadas, sem
    # vazar a chave.
    bad_inputs = [
        ('List(Map("key" -> "AB00CD", "key" -> "AB00CE", '
         '"mask_flags" -> "F2", '
         '"mask_textures" -> "A;B;C;D;P"))'),
        ('Vector(Record(key = someKey, maskFlags = 242, '
         'maskTextures = "A;B;C;D;P"))'),
        'List(Record(key = "AB00CD", 242, "A;B;C;D;P"))',
        'List(Tuple3("AB00CD", "F2"))',
        ('List(Map("key" -> s"AB${y}CD", '
         '"mask_flags" -> "F2", '
         '"mask_textures" -> "A;B;C;D;P"))'),
        ('List(Map("key" -> "AB00CD" + "x", '
         '"mask_flags" -> "F2", '
         '"mask_textures" -> "A;B;C;D;P"))'),
        ('val records = List(other: _*, '
         'Map("key" -> "AB00CD", "mask_flags" -> "F2", '
         '"mask_textures" -> "A;B;C;D;P"))'),
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_elixir_dump_export_loads_same_table():
    # Dump Elixir de ferramenta BEAM/Elixir: o mapa
    # "%{key: ...}" sob "records = [...]" caía no JS e
    # o par "\"key\" => valor" no Ruby, morrendo
    # nomeados. Nada é executado: só valores literais.
    rows = mf.load_rows(
        'records = [%{key: "AB00CD", mask_flags: 0xF2, '
        'mask_textures: ["A", "B", "C", "D", "PRINT"]}, '
        '%{key: "AB00CE", mask_flags: 192, '
        'mask_textures: ["0", "0", "0", "0", "PRINT"]}]')
    assert [(r.key, r.mask_flags, r.aux_count) for r in rows] == [
        ("AB00CD", 0xF2, 4), ("AB00CE", 0xC0, 0)]
    # Struct, keyword list, tupla posicional, embrulho
    # "records" com sigil ~w, indexado com slots sob
    # binário e chave átomo: mesma tabela. Vizinhos
    # Ruby (hash sem "%{}") e JS seguem nos parsers
    # próprios.
    struct = mf.load_rows(
        '[%Record{key: "AB00CD", mask_flags: 242, '
        'mask_textures: "A;B;C;D;PRINT"}]')
    keyword = mf.load_rows(
        '[[key: "AB00CD", mask_flags: 242, '
        'mask_textures: "A;B;C;D;PRINT"]]')
    positional = mf.load_rows(
        'records = [{"AB00CD", 242, "A;B;C;D;PRINT"}]')
    wrapped = mf.load_rows(
        '%{records: [%{key: "AB00CD", mask_flags: "F2", '
        'mask_textures: ~w(A B C D PRINT)}]}')
    indexed = mf.load_rows(
        '%{"AB00CD" => %{mask_flags: 0b11110010, '
        'slot0: "A", slot1: "B", slot2: "C", slot3: "D", '
        'slot4: "PRINT"}}')
    atom = mf.load_rows(
        '[%{:key => ~s(AB00CD), :mask_flags => 242, '
        ':mask_textures => "A;B;C;D;PRINT"}]')
    assert struct == keyword == positional == wrapped \
        == indexed == atom == rows[:1]
    # Campo duplicado, variável, update de mapa,
    # interpolação, concatenação, keyword misturado
    # com posicional e largura errada: recusas
    # nomeadas, sem vazar a chave.
    bad_inputs = [
        ('[%{key: "AB00CD", key: "AB00CE", '
         'mask_flags: "F2", '
         'mask_textures: "A;B;C;D;P"}]'),
        ('[%{key: some_key, mask_flags: 242, '
         'mask_textures: "A;B;C;D;P"}]'),
        ('[%{base | key: "AB00CD", mask_flags: 242, '
         'mask_textures: "A;B;C;D;P"}]'),
        ('[%{key: "AB#{y}CD", mask_flags: "F2", '
         'mask_textures: "A;B;C;D;P"}]'),
        ('[%{key: "AB00CD" <> "x", mask_flags: "F2", '
         'mask_textures: "A;B;C;D;P"}]'),
        '[[key: "AB00CD", 242, "A;B;C;D;P"]]',
        'records = [{"AB00CD", "F2"}]',
    ]
    for bad in bad_inputs:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_truncated_dump_refuses_named_never_crashes():
    # Fuzz de truncamento/mutação (29/12/2026): dump cortado
    # no meio vazava IndexError cru — o _peek devolve "" no
    # EOF e "" in "\"'" é True em Python, caindo no _string
    # sem caractere. Toda forma truncada recusa nomeada
    # (MaskFlagsError), nunca crash sem contexto.
    samples = [
        ('return {{key="AB00CD",mask_flags=242,'
        'mask_textures={"A","B","C","D","PRINT"}}}'),
        ('const records=[{key:"AB00CD",mask_flags:242,'
        'mask_textures:["A","B","C","D","PRINT"]}];'),
        ("<?php $records=[['key'=>'AB00CD','mask_flags'=>242,"
        "'mask_textures'=>['A','B','C','D','PRINT']]];"),
        ('records=[{key:"AB00CD",mask_flags:242,'
        'mask_textures:["A","B","C","D","PRINT"]}]'),
        ("$records=[{key=>'AB00CD',mask_flags=>242,"
        "mask_textures=>['A','B','C','D','PRINT']}];"),
        ('$records=@(@{key="AB00CD";mask_flags=242;'
        'mask_textures=@("A","B","C","D","PRINT")})'),
        ('var records=new[]{new{key="AB00CD",mask_flags=242,'
        'mask_textures=new[]{"A","B","C","D","PRINT"}}};'),
        ('var records=List.of(Map.of("key","AB00CD",'
        '"mask_flags",242,"mask_textures",'
        'List.of("A","B","C","D","PRINT")));'),
        ('records:=[]map[string]any{{"key":"AB00CD",'
        '"mask_flags":242,"mask_textures":[]string'
        '{"A","B","C","D","PRINT"}}}'),
        ('let records=vec![Record{key:"AB00CD",'
        'mask_flags:242,mask_textures:'
        '["A","B","C","D","PRINT"]}];'),
        ('let records=[["key":"AB00CD","mask_flags":242,'
        '"mask_textures":["A","B","C","D","PRINT"]]]'),
        ('records=[%{key:"AB00CD",mask_flags:242,'
        'mask_textures:["A","B","C","D","PRINT"]}]'),
    ]
    for sample in samples:
        assert len(mf.load_rows(sample)) == 1
        for cut in range(len(sample) + 1):
            for truncated in (sample[:cut],
                              sample[:cut] + '"'):
                try:
                    mf.load_rows(truncated)
                except mf.MaskFlagsError:
                    pass
    # Octal legado Go carrega pelo valor ("0362" é 242);
    # "08" e separador Rust inválido recusam nomeados, sem
    # vazar ValueError cru do int().
    go_octal = mf.load_rows(
        'records:=[]map[string]any{{"key":"AB00CD",'
        '"mask_flags":0362,"mask_textures":[]string'
        '{"A","B","C","D","PRINT"}}}')
    assert go_octal[0].mask_flags == 242
    rust_zero = mf.load_rows(
        'let records=vec![Record{key:"AB00CD",'
        'mask_flags:042,mask_textures:'
        '["A","B","C","D","PRINT"]}];')
    assert rust_zero[0].mask_flags == 42
    for bad in (
            ('records:=[]map[string]any{{"key":"AB00CD",'
            '"mask_flags":08,"mask_textures":[]string'
            '{"A","B","C","D","PRINT"}}}'),
            ('let records=vec![Record{key:"AB00CD",'
            'mask_flags:24_,mask_textures:'
            '["A","B","C","D","PRINT"]}];')):
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)


def test_deep_nesting_and_huge_int_refuse_named_never_crash():
    # Auditoria de limites (29/12/2026): aninhamento com
    # milhares de colchetes vazava RecursionError cru nos
    # parsers Lua/JS/Python/TOML e inteiro com 6000 dígitos
    # vazava o ValueError do limite de conversão do Python
    # (JSON e formatação do erro de faixa em parse_flags).
    deep = [
        "records = " + "{" * 3000 + "}" * 3000,
        "const records = " + "[" * 3000 + "]" * 3000 + ";",
        "records = " + "[" * 3000 + "]" * 3000,
        "[" * 5000 + "]" * 5000,
    ]
    huge = [
        '[{"key":"AB00CD","mask_flags":' + "9" * 6000 +
        ',"mask_textures":["0","0","0","0","P"]}]',
        "key,mask_flags,mask_textures\nAB00CD,0x" + "F" * 6000 +
        ",0;0;0;0;P\n",
        "key,mask_flags,mask_textures\nAB00CD," + "9" * 6000 +
        ",0;0;0;0;P\n",
    ]
    for bad in deep + huge:
        with pytest.raises(mf.MaskFlagsError) as excinfo:
            mf.load_rows(bad)
        assert "AB00CD" not in str(excinfo.value)
        assert len(str(excinfo.value)) < 200
    # Controle 674 intacto e forma válida segue carregando.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,192,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0


def test_undecodable_bytes_refuse_named_never_crash():
    # Auditoria de bytes (29/12/2026): fuzz com bytes
    # aleatórios vazava UnicodeDecodeError cru — bytes
    # indefinidos no cp1252 (0x81, 0x8D, 0x8F, 0x90, 0x9D)
    # e UTF-16 truncado (ímpar ou surrogate solto).
    bad = [
        b"\xff\xfeA",
        b"\xff\xfe=\xd8",
        b"\xfe\xff\xd8=",
        b"key,mask_flags,mask_textures\n\x81,F2,0;0;0;0;P\n",
        b"key,mask_flags,mask_textures\nAB00CD,\x9d,0;0;0;0;P\n",
        bytes(range(256)),
    ]
    for raw in bad:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(raw)
    # Formas válidas UTF-16/cp1252 seguem carregando e o
    # controle 674 fica intacto.
    csv_form = ("key,mask_flags,mask_textures\n"
                "99DDD0B0,192,0;0;0;0;670891C1CAFD29E3\n")
    for raw in (csv_form.encode("utf-16"),
                csv_form.encode("cp1252")):
        rows = mf.load_rows(raw)
        assert rows[0].mask_flags == 0xC0
        assert rows[0].aux_count == 0


def test_oversized_field_and_control_chars_refuse_named():
    # Auditoria de limites (29/12/2026): campo CSV acima do
    # limite do módulo csv (128 KiB) vazava _csv.Error cru e
    # NUL na chave era aceito como peça fantasma.
    bad = [
        "key,mask_flags,mask_textures\n" + "A" * 200_000 +
        ",1,0;0;0;0;P\n",
        "key,mask_flags,mask_textures\nA\x00B,1,0;0;0;0;P\n",
        "key,mask_flags,mask_textures\nAB00CD,1,0;0;0;0;P\x07\n",
        ('[{"key": "A\\u0000B", "mask_flags": 1,'
         ' "mask_textures": ["0","0","0","0","P"]}]'),
    ]
    for text in bad:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(text)
    # Controle 674 intacto.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,192,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0


def test_non_scalar_and_infinite_fields_refuse_named():
    # Auditoria de tipos (29/12/2026): objeto/lista/true/
    # Infinity num slot viravam texto via str() e contavam
    # como textura presente; chave Infinity/surrogate virava
    # peça fantasma. False/NaN em textura é ausência.
    slot = '[{"key":"A","mask_flags":242,"mask_textures":[%s]}]'
    bad = [slot % v for v in (
        '{"x":1},"2","3","4","5"', '["1"],"2","3","4","5"',
        'true,"2","3","4","5"', 'Infinity,"2","3","4","5"',
        '"\\ud800","2","3","4","5"')]
    bad += [
        ('[{"key":{"x":1},"mask_flags":242,'
         '"mask_textures":["1","2","3","4","5"]}]'),
        ('[{"key":Infinity,"mask_flags":242,'
         '"mask_textures":["1","2","3","4","5"]}]'),
        ('[{"key":"A\\ud800","mask_flags":242,'
         '"mask_textures":["1","2","3","4","5"]}]'),
    ]
    for text in bad:
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(text)
    # Ausência false/NaN e float inteiro de planilha seguem
    # carregando; 123.0 é a mesma chave que 123 (duplicada
    # na correlação, não peça nova).
    rows = mf.load_rows(
        '[{"key":123.0,"mask_flags":192,"mask_textures":'
        '[false,NaN,null,0,"P"]}]')
    assert rows[0].key == "7B" and rows[0].aux_count == 0
    with pytest.raises(mf.MaskFlagsError):
        mf.correlate(rows + mf.load_rows(
            '[{"key":123,"mask_flags":192,"mask_textures":'
            '["0","0","0","0","P"]}]'))
    # Controle 674 intacto.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,192,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0


def test_scientific_notation_flags_not_hex():
    # Auditoria de formas numéricas (29/12/2026): planilha
    # grava float em notação científica ("2.42E+02" = 242) e
    # o "e" do expoente caía no caminho hex, recusando a
    # exportação; pior, _is_hex_form marcava a coluna como
    # hex e os valores só com dígitos da mesma tabela eram
    # lidos em outra base. "1E2" sem separador/sinal segue
    # hex (ambíguo numa coluna hex de verdade).
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        'AAA1,2.42E+02,"A|B|C|D|E"\n'
        'BBB2,192,"0|0|0|0|E"\n')
    assert [r.mask_flags for r in rows] == [242, 192]
    rows = mf.load_rows(
        "key;mask_flags;mask_textures\n"
        "AAA1;2,42E+02;A|B|C|D|E\n")
    assert rows[0].mask_flags == 242
    assert mf.parse_flags("242e+0") == 242
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags("2.425E+02")  # não inteiro
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags("1E2")  # hex 0x1E2, fora de 0-255
    # Coluna hex de verdade segue hex.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        'AAA1,F2,"A|B|C|D|E"\n'
        'BBB2,10,"0|0|0|0|E"\n')
    assert [r.mask_flags for r in rows] == [242, 16]
    # Controle 674 intacto.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,1.92E+02,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0


def test_excel_text_marker_flags_not_refused():
    # Auditoria de formas numéricas (30/12/2026): o marcador
    # de texto do Excel ("'242", '="242"') já era aceito no
    # hash, mas a mesma exportação na coluna MaskFlags
    # recusava a tabela inteira; e '="2.42E+02"' marcava a
    # coluna como hex pelo "e", deslocando a base dos
    # valores só com dígitos. Conteúdo inválido segue
    # recusa nomeada e coluna hex de verdade segue hex.
    rows = mf.load_rows(
        "key;mask_flags;mask_textures\n"
        "AAA1;'242;A|B|C|D|E\n"
        "BBB2;192;0|0|0|0|E\n")
    assert [r.mask_flags for r in rows] == [242, 192]
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        'AAA1,"=""2.42E+02""","A|B|C|D|E"\n'
        'BBB2,192,"0|0|0|0|E"\n')
    assert [r.mask_flags for r in rows] == [242, 192]
    assert mf.parse_flags('="F2"') == 242
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags('="xyz"')
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        'AAA1,"=""F2""","A|B|C|D|E"\n'
        'BBB2,10,"0|0|0|0|E"\n')
    assert [r.mask_flags for r in rows] == [242, 16]
    # Controle 674 intacto.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,'192,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0


def test_explicit_hex_marker_flags_and_column_base():
    # Auditoria de formas numéricas (30/12/2026): o prefixo de
    # cor/log ("#F2") já era aceito no hash, mas na coluna
    # MaskFlags recusava a tabela inteira; e marcador hex
    # explícito só com dígitos ("$10", "&H10", "10h") não
    # marcava a coluna como hex, então o "10" puro da mesma
    # tabela lia dez enquanto "$10" lia 16 — bits deslocados
    # em metade das linhas. Marcador inválido segue recusa
    # nomeada e coluna decimal pura segue decimal.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        'AAA1,#F2,"A|B|C|D|E"\n'
        'BBB2,10,"0|0|0|0|E"\n')
    assert [r.mask_flags for r in rows] == [242, 16]
    for marker in ("$10", "&H10", "10h", "#10"):
        rows = mf.load_rows(
            "key,mask_flags,mask_textures\n"
            f'AAA1,{marker},"A|B|C|D|E"\n'
            'BBB2,10,"0|0|0|0|E"\n')
        assert [r.mask_flags for r in rows] == [16, 16], marker
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags("#xyz")
    with pytest.raises(mf.MaskFlagsError):
        mf.parse_flags("#242")  # hex 0x242, fora de 0-255
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        'AAA1,242,"A|B|C|D|E"\n'
        'BBB2,10,"0|0|0|0|E"\n')
    assert [r.mask_flags for r in rows] == [242, 10]
    # Controle 674 intacto.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,#C0,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0


def test_numeric_hash_is_value_not_decimal_text():
    # Hash exportado como número (JSON/SQLite): o inteiro é
    # o valor do hash. str(11206861) gravava "11206861", que
    # não casa com a mesma peça em hex ("AB00CD" — contava
    # duas vezes) e colide com a peça hex 11206861. A forma
    # canônica é o hex do valor, na chave e nas texturas
    # (161 = A1; 0 segue sentinela de ausência).
    rows = mf.load_rows(
        '[{"key":11206861,"mask_flags":242,'
        '"mask_textures":[161,0,"C3","D4","E5"]}]')
    assert rows[0].key == "AB00CD"
    assert rows[0].mask_textures == ("A1", "0", "C3", "D4", "E5")
    assert rows[0].aux_count == 3
    # A mesma peça em hex é duplicada, não peça nova.
    with pytest.raises(mf.MaskFlagsError):
        mf.correlate(rows + mf.load_rows(
            '[{"key":"AB00CD","mask_flags":192,'
            '"mask_textures":["A1","B2","C3","D4","E5"]}]'))
    # Índice hex com campo interno numérico é a mesma peça.
    rows = mf.load_rows(
        '{"AB00CD":{"key":11206861,"mask_flags":242,'
        '"mask_textures":["A1","B2","C3","D4","E5"]}}')
    assert rows[0].key == "AB00CD"
    # Negativo (hash com sinal sem largura) e float não
    # inteiro recusam nomeados, sem peça fantasma.
    for bad in (('[{"key":-1,"mask_flags":242,'
                 '"mask_textures":["A1","B2","C3","D4","E5"]}]'),
                ('[{"key":1.5,"mask_flags":242,'
                 '"mask_textures":["A1","B2","C3","D4","E5"]}]'),
                ('[{"key":"A","mask_flags":242,'
                 '"mask_textures":[-1,"B2","C3","D4","E5"]}]')):
        with pytest.raises(mf.MaskFlagsError):
            mf.load_rows(bad)
    # Controle 674 intacto.
    rows = mf.load_rows(
        "key,mask_flags,mask_textures\n"
        "99DDD0B0,192,0;0;0;0;670891C1CAFD29E3\n")
    assert rows[0].mask_flags == 0xC0 and rows[0].aux_count == 0
