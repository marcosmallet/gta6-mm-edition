from PIL import Image

from scripts.material_hypotheses import hypotheses


def test_material_hypotheses_distinguish_rgb_tint_and_selection_without_changing_alpha():
    fixture = Image.new("RGBA", (2, 1))
    fixture.putdata([(200, 90, 30, 137), (30, 120, 200, 0)])
    outputs = hypotheses(fixture)
    assert outputs["rgb-direto"].tobytes() == fixture.tobytes()
    assert all(r.getchannel("A").tobytes() == b"\x89\x00" for r in outputs.values())
    assert outputs["tint-por-canal"].getpixel((0, 0)) == (30, 200, 90, 137)
    assert len({r.getpixel((0, 0)) for r in outputs.values()}) == len(outputs)
