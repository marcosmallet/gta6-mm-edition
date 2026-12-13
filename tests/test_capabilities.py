from dataclasses import replace

import pytest

from backend.capabilities import provider_checks
from backend.evidence import REGISTRY
from backend.providers import CompatibilityContext

CTX = CompatibilityContext(
    "PPSA38500", "01.002.002", "13.60", "pkg", "SSD M.2", "1.7beta12"
)


def checks(provider, context=CTX, pack=True, source=True):
    rows = provider_checks(provider, context, pack, source)
    assert 4 <= len(rows) <= 6
    assert len({row["key"] for row in rows}) == len(rows)
    for row in rows:
        assert set(row) == {"key", "label", "status", "detail"}
        assert all(isinstance(value, str) and value for value in row.values())
        assert row["status"] in {"verified", "missing", "incompatible", "unknown"}
    return {row["key"]: row for row in rows}


@pytest.mark.parametrize("pack", [True, False])
@pytest.mark.parametrize("source", [True, False])
def test_simulator_prerequisites_never_attest_rollback(pack, source):
    rows = checks("simulator", pack=pack, source=source)
    assert rows["version"]["status"] == "verified"
    assert rows["pack"]["status"] == ("verified" if pack else "missing")
    assert rows["format"]["status"] == ("verified" if pack else "unknown")
    assert rows["source"]["status"] == ("verified" if source else "missing")
    assert rows["rollback"]["status"] == "unknown"
    assert "SHA-256" in rows["rollback"]["detail"]


@pytest.mark.parametrize(
    "changes",
    [
        {"title_id": "PPSA00000"},
        {"game_version": "01.002.001"},
        {"observed_version": "01.002.001"},
        {"observed_version": ""},
    ],
)
def test_simulator_rejects_conflicting_profiles(changes):
    rows = checks("simulator", replace(CTX, **changes))
    assert rows["version"]["status"] == "incompatible"


def test_simulator_accepts_short_version():
    rows = checks("simulator", replace(CTX, observed_version="1.002.002"))
    assert rows["version"]["status"] == "verified"


@pytest.mark.parametrize("provider", ["shvi", "nsfs", "leonidaid"])
def test_local_validation_cannot_confirm_ps5_support(provider):
    rows = checks(provider)
    assert rows == checks(provider, pack=False, source=False)
    assert rows["version"]["status"] == (
        "unknown" if provider == "nsfs" else "incompatible"
    )
    assert rows["target"]["status"] == "missing"
    assert "decorations_3_3.ttpf" in rows["target"]["label"]
    assert "1019" in rows["target"]["label"]
    assert rows["format"]["status"] == rows["rollback"]["status"] == "unknown"


def test_nsfs_flags_only_reported_configuration():
    assert "RPF original" in checks("nsfs")["scope"]["detail"]
    for change in (
        {"shadowmount": "unknown"},
        {"firmware": "10.60"},
        {"install_type": "unknown"},
        {"title_id": "PPSA00000"},
    ):
        scope = checks("nsfs", replace(CTX, **change))["scope"]
        assert scope["status"] == "unknown"
        assert "coincidem" not in scope["detail"]


def test_unsupported_interfaces_have_distinct_scopes():
    assert "ttdb_ui.ttpf" in checks("leonidaid")["scope"]["detail"]
    assert checks("shvi")["scope"]["status"] == "incompatible"


def test_unknown_provider_has_no_fallback():
    with pytest.raises(ValueError, match="Provedor"):
        provider_checks("unsupported", CTX, True, True)


def test_registry_distinguishes_ps5_release_and_public_sdk():
    entries = {row["id"]: row for row in REGISTRY}
    assert len(entries) == len(REGISTRY)
    for key, version in (("shvi", "0.3.1"), ("shvi-sdk", "0.5.0")):
        row = entries[key]
        assert row["version"] == version
        assert len(row["commit"]) == 40 and row["commit"] in row["url"]
        assert row["license"] == "GPL-3.0-or-later"
    assert entries["shvi"]["target_game_version"] == "01.002.001"
    assert entries["shvi-sdk"]["target_game_version"] == "—"
