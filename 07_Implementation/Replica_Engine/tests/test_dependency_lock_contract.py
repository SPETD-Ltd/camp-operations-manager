"""Guard the locked runtime dependencies and supported SQLCipher wheels."""

from __future__ import annotations

import tomllib
from pathlib import Path


ENGINE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_FILE = ENGINE_ROOT / "pyproject.toml"
LOCK_FILE = ENGINE_ROOT / "uv.lock"

SUPPORTED_SQLCIPHER_WHEELS = {
    "sqlcipher3-0.6.5-cp311-cp311-manylinux_2_28_x86_64.whl",
    "sqlcipher3-0.6.5-cp314-cp314-manylinux_2_28_x86_64.whl",
    "sqlcipher3-0.6.5-cp311-cp311-macosx_10_9_x86_64.whl",
    "sqlcipher3-0.6.5-cp314-cp314-macosx_10_15_x86_64.whl",
    "sqlcipher3-0.6.5-cp311-cp311-macosx_11_0_arm64.whl",
    "sqlcipher3-0.6.5-cp314-cp314-macosx_11_0_arm64.whl",
}


def _read_toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def test_locked_runtime_versions_match_project_pins():
    project = _read_toml(PROJECT_FILE)
    lock = _read_toml(LOCK_FILE)

    requirements = {
        requirement.split("==", 1)[0].lower().replace("_", "-"):
        requirement.split("==", 1)[1]
        for requirement in project["project"]["dependencies"]
    }
    locked = {
        package["name"]: package["version"]
        for package in lock["package"]
        if package["name"] in requirements
    }

    assert locked == requirements
    assert lock["requires-python"] == project["project"]["requires-python"]


def test_sqlcipher_lock_has_hashed_wheels_for_every_supported_desktop_target():
    lock = _read_toml(LOCK_FILE)
    package = next(
        package for package in lock["package"] if package["name"] == "sqlcipher3"
    )
    wheels = package["wheels"]
    filenames = {wheel["url"].rsplit("/", 1)[-1] for wheel in wheels}

    assert package["version"] == "0.6.5"
    assert SUPPORTED_SQLCIPHER_WHEELS <= filenames

    for wheel in wheels:
        assert wheel["url"].startswith("https://files.pythonhosted.org/")
        assert wheel["hash"].startswith("sha256:")
        assert len(wheel["hash"]) == len("sha256:") + 64


def test_keyring_lock_is_pinned_and_has_a_universal_python_wheel():
    lock = _read_toml(LOCK_FILE)
    package = next(
        package for package in lock["package"] if package["name"] == "keyring"
    )

    assert package["version"] == "25.7.0"
    assert any(
        wheel["url"].endswith("keyring-25.7.0-py3-none-any.whl")
        and wheel["hash"].startswith("sha256:")
        for wheel in package["wheels"]
    )
