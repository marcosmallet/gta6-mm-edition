"""Testes do M&M Texture Bridge com fixtures totalmente sintéticas."""

import hashlib
import io
import json
import struct
import unittest
import zipfile

from backend.texture_bridge import (
    DDS_BYTES,
    MIP_BYTES,
    BridgeError,
    CompatibilityChecker,
    IntegrationPlanner,
    PackageReader,
    ProviderRegistry,
    ResourceDescriptor,
    TextureValidator,
    diagnose,
)


def synthetic_dds(dxgi=99, mipmaps=9):
    legacy = [124, 0xA1007, 1024, 1024, 1024**2, 0, mipmaps] + [0] * 11
    header = (
        b"DDS "
        + struct.pack("<18I", *legacy)
        + struct.pack("<II4s5I", 32, 4, b"DX10", 0, 0, 0, 0, 0)
        + struct.pack("<10I", 0x401008, 0, 0, 0, 0, dxgi, 3, 0, 1, 1)
    )
    body = b"".join(bytes([i]) * size for i, size in enumerate(MIP_BYTES))
    return header + body


def synthetic_pack(dds=None, manifest_overrides=None, corrupt_hash=False):
    files = {
        "base.png": b"base-sintetica",
        "art.png": b"arte-sintetica",
        "composition.png": b"composicao-sintetica",
        "stamp.dds": dds if dds is not None else synthetic_dds(),
        "quality.json": b"{}",
    }
    manifest = {
        "schema_version": 2,
        "evidence": "D",
        "platform": "PC",
        "reference_profile": "PPSA38500-01.002.002",
        "reference_item": "4215264C",
        "reference_texture": "9AD9A9CD2697B2E7",
        "reference_entry": 1019,
        "control_entry": 674,
        "ps5_validated": False,
        "files": {
            name: hashlib.sha256(body).hexdigest() for name, body in files.items()
        },
    }
    if corrupt_hash:
        manifest["files"]["stamp.dds"] = "0" * 64
    manifest.update(manifest_overrides or {})
    files["manifest.json"] = json.dumps(manifest).encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, body in sorted(files.items()):
            archive.writestr(name, body)
    return output.getvalue()


class TextureValidatorTest(unittest.TestCase):
    def test_valid_synthetic_dds(self):
        report = TextureValidator.validate_dds(synthetic_dds())
        self.assertTrue(report.valid, report.problems)
        self.assertEqual(report.size, DDS_BYTES)
        self.assertEqual(report.dxgi, 99)
        self.assertEqual(len(report.mip_sha256), 9)
        self.assertTrue(all(report.mip_sha256))

    def test_rejects_wrong_dxgi_and_mipmaps(self):
        report = TextureValidator.validate_dds(synthetic_dds(dxgi=98, mipmaps=1))
        self.assertFalse(report.valid)
        self.assertTrue(any("DXGI" in p for p in report.problems))
        self.assertTrue(any("Mipmaps" in p for p in report.problems))

    def test_rejects_truncated(self):
        report = TextureValidator.validate_dds(synthetic_dds()[:200])
        self.assertFalse(report.valid)


class PackageReaderTest(unittest.TestCase):
    def test_valid_pack(self):
        package = PackageReader.read(synthetic_pack())
        self.assertTrue(package.valid, package.problems)
        self.assertTrue(package.file_hashes_ok)

    def test_rejects_corrupt_hash(self):
        package = PackageReader.read(synthetic_pack(corrupt_hash=True))
        self.assertFalse(package.valid)
        self.assertFalse(package.file_hashes_ok)

    def test_rejects_ps5_validated_claim(self):
        package = PackageReader.read(
            synthetic_pack(manifest_overrides={"ps5_validated": True})
        )
        self.assertFalse(package.valid)

    def test_rejects_non_zip(self):
        with self.assertRaises(BridgeError):
            PackageReader.read(b"nao-e-zip")


class PlannerTest(unittest.TestCase):
    def test_only_standalone_lab_is_compatible(self):
        package = PackageReader.read(synthetic_pack())
        plan = IntegrationPlanner().plan(package)
        self.assertEqual(plan.selected_provider, "standalone-lab")
        self.assertIn("ready-for-lab", plan.states)
        native = [v for v in plan.verdicts if v.provider_id != "standalone-lab"]
        self.assertTrue(all(not v.compatible for v in native))
        self.assertTrue(any("bloqueada" in b for b in plan.blockers))

    def test_invalid_package_selects_nothing(self):
        package = PackageReader.read(synthetic_pack(corrupt_hash=True))
        plan = IntegrationPlanner().plan(package)
        self.assertIsNone(plan.selected_provider)
        self.assertIn("rejected", plan.states)

    def test_ui_image_provider_is_not_garment_compatible(self):
        registry = ProviderRegistry()
        verdict = CompatibilityChecker.check(
            registry.get("leonidaid"), ResourceDescriptor()
        )
        self.assertFalse(verdict.compatible)
        self.assertTrue(any("vestuário" in b for b in verdict.blockers))

    def test_diagnose_report(self):
        report = diagnose(synthetic_pack())
        self.assertTrue(report["package"]["valid"])
        self.assertEqual(report["native_ps5_integration"], "blocked")
        self.assertEqual(report["resource"]["control_entry"], 674)


if __name__ == "__main__":
    unittest.main()
