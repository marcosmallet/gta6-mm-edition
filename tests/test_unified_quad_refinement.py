"""Testes do refino do quadrilátero do marcador unificado.

Subconjunto deliberado do arnês (docs/UNIFIED_QUAD_REFINEMENT.md):
cada refino leva segundos; a suíte cobre o penhasco de marcação,
a recuperação, o controle negativo sem marcador e a integração
com a sessão em cascata limitada ao estágio escalar.
"""

from PIL import Image

from backend import perspective_sampling as ps
from backend import unified_marker as um
from backend import unified_quad_refinement as uqr

QUAD = ps.QUADS["perspective_trapezoid"]
PROVENANCE = {
    "source_kind": "synthetic_local",
    "variant": "white",
    "entry": 1019,
    "control_untouched": True,
    "synthetic_art": True,
    "recorded_by": "test_unified_quad_refinement",
    "recorded_at": "local",
}


def _photo(truth=("identity", "slot4_direct_rgb", "alpha_blend_srgb")):
    image = um.render_observed_image(*truth, size=512)
    return ps._degrade(ps._warp(image, QUAD), exposure=0.85, noise=3.0)


def test_marking_error_cliff_and_fast_score():
    photo = _photo()
    near = [(x + 20, y) for x, y in QUAD]
    far = [(x + 40, y) for x, y in QUAD]
    assert uqr._ready(um.classify_photo(photo, near))
    assert not uqr._ready(um.classify_photo(photo, far))
    score_true, combo = uqr.fast_score(photo, QUAD)
    score_far, _combo = uqr.fast_score(photo, far)
    assert score_true < 2
    assert combo["transform"] == "identity"
    assert score_far > 10 * score_true


def test_refine_recovers_shifted_quad():
    photo = _photo(("rot90_cw", "perm_grb", "alpha_blend_linear"))
    marked = [(x + 40, y) for x, y in QUAD]
    refinement = uqr.refine_quad(photo, marked)
    assert refinement["usable"] is True
    assert refinement["native_ready"] is False
    verdict = um.classify_photo(photo, refinement["quad_refined"])
    assert uqr._ready(verdict)
    assert verdict["best"]["transform"] == "rot90_cw"
    assert verdict["best"]["alpha"] == "alpha_blend_linear"


def test_refine_recovers_scaled_quad():
    photo = _photo()
    centroid = (sum(p[0] for p in QUAD) / 4,
                sum(p[1] for p in QUAD) / 4)
    marked = [(centroid[0] + (x - centroid[0]) * 0.85,
               centroid[1] + (y - centroid[1]) * 0.85)
              for x, y in QUAD]
    refinement = uqr.refine_quad(photo, marked)
    assert refinement["usable"] is True
    verdict = um.classify_photo(photo, refinement["quad_refined"])
    assert uqr._ready(verdict)
    assert verdict["best"]["transform"] == "identity"
    assert verdict["best"]["alpha"] == "alpha_blend_srgb"


def test_refine_does_not_invent_marker_on_blank():
    blank = ps._degrade(Image.new("RGB", (640, 640), (90, 95, 100)),
                        noise=3.0)
    refinement = uqr.refine_quad(blank, QUAD)
    verdict = um.classify_photo(blank, refinement["quad_refined"])
    assert not uqr._ready(verdict)


def test_evaluate_photo_skips_refinement_when_marked_ready():
    session = uqr.evaluate_photo(_photo(), QUAD, PROVENANCE,
                                 max_stage="plain")
    assert session["verdict"] == "ready_for_review"
    assert session["quad_refinement"]["attempted"] is False


def test_evaluate_photo_refines_when_marked_unreadable():
    marked = [(x + 40, y) for x, y in QUAD]
    session = uqr.evaluate_photo(_photo(), marked, PROVENANCE,
                                 max_stage="plain")
    assert session["quad_refinement"]["attempted"] is True
    assert session["quad_refinement"]["used_refined"] is True
    assert session["verdict"] == "ready_for_review"
    assert session["sampling"]["quad_marked"] == \
        [list(point) for point in marked]
    assert session["native_ready"] is False


def test_refine_recovers_diagonal_corner_error_seed2():
    # Regressão: corner60 (+60,+60 num canto) com ruído seed 2
    # ficava preso em mínimo local da descida só em eixos
    # (incompatible, RMSE 23); movimentos diagonais de canto
    # recuperam. O ruído de _degrade é semeado, logo reproduzível.
    truth = ("flip_top_bottom", "grayscale_luma", "alpha_ignored")
    image = um.render_observed_image(*truth, size=512)
    photo = ps._degrade(ps._warp(image, QUAD), exposure=0.85,
                        noise=3.0, seed=2)
    marked = uqr._perturbed_quads(QUAD)["corner60"]
    refinement = uqr.refine_quad(photo, marked)
    assert refinement["usable"] is True
    verdict = um.classify_photo(photo, refinement["quad_refined"])
    assert uqr._ready(verdict)
    assert verdict["best"]["transform"] == "flip_top_bottom"
    assert verdict["best"]["alpha"] == "alpha_ignored"
