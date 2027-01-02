"""Unit tests for ``mindor.core.foundation.package`` pure helpers.

``install_package`` is a subprocess wrapper and is not unit-tested here.
"""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import patch

from packaging.requirements import Requirement

from mindor.core.foundation.package import installer
from mindor.core.foundation.package.installer import (
    is_requirement_satisfied,
    parse_requirement,
)


class TestInstallPackageFromGitHub:
    def test_cache_is_per_account_and_ignores_unwritable_shared_tmp(self, tmp_path, monkeypatch):
        shared = tmp_path / "shared-tmp"
        shared_sources = shared / "mindor-git-sources"
        shared_sources.mkdir(parents=True)
        shared_sources.chmod(0o500)
        cache_home = tmp_path / "account-cache"
        monkeypatch.setenv("MINDOR_CACHE_HOME", str(cache_home))
        monkeypatch.setattr(tempfile, "gettempdir", lambda: str(shared))
        monkeypatch.setattr(installer.shutil, "which", lambda name: None)

        downloaded = []

        async def fake_download(repo_url, revision, target):
            downloaded.append(Path(target))
            Path(target).mkdir(parents=True)
            (Path(target) / "marker").write_text("ok", encoding="utf-8")

        monkeypatch.setattr(installer, "download_github_tarball", fake_download)
        try:
            asyncio.run(
                installer.install_package_from_github(
                    "demo-module",
                    "https://github.com/example/demo",
                    revision="abc123",
                )
            )
        finally:
            shared_sources.chmod(0o755)

        expected = cache_home / "git-sources" / "demo-module" / "abc123"
        assert downloaded == [expected]
        assert (expected / "marker").read_text(encoding="utf-8") == "ok"


class TestParseRequirement:
    def test_simple_name(self):
        req = parse_requirement("torch")
        assert isinstance(req, Requirement)
        assert req.name == "torch"
        assert str(req.specifier) == ""

    def test_with_version_constraint(self):
        req = parse_requirement("torch>=2.0.0")
        assert req.name == "torch"
        assert str(req.specifier) == ">=2.0.0"

    def test_with_compound_constraint(self):
        req = parse_requirement("transformers>=4.0,<5.0")
        assert req.name == "transformers"
        # SpecifierSet renders in canonical order
        assert ">=4.0" in str(req.specifier)
        assert "<5.0" in str(req.specifier)

    def test_with_extras(self):
        req = parse_requirement("uvicorn[standard]")
        assert req.name == "uvicorn"
        assert "standard" in req.extras

    def test_vcs_url_returns_none(self):
        # `pip` accepts `git+https://...` but PEP 508 does not — parse should fail.
        assert parse_requirement("git+https://github.com/foo/bar") is None

    def test_invalid_string_returns_none(self):
        assert parse_requirement("!!!not a requirement!!!") is None

    def test_empty_string_returns_none(self):
        assert parse_requirement("") is None


class TestIsRequirementSatisfied:
    def test_installed_package_without_constraint_satisfies(self):
        # `pytest` itself is installed in the test environment.
        req = Requirement("pytest")
        assert is_requirement_satisfied(req) is True

    def test_missing_package_returns_false(self):
        req = Requirement("definitely-not-a-real-package-xyz")
        assert is_requirement_satisfied(req) is False

    def test_satisfied_version_constraint(self):
        with patch("mindor.core.foundation.package.installer.version", return_value="2.5.0"):
            assert is_requirement_satisfied(Requirement("foo>=2.0.0")) is True

    def test_unsatisfied_version_constraint(self):
        with patch("mindor.core.foundation.package.installer.version", return_value="1.0.0"):
            assert is_requirement_satisfied(Requirement("foo>=2.0.0")) is False

    def test_exact_match(self):
        with patch("mindor.core.foundation.package.installer.version", return_value="2.5.0"):
            assert is_requirement_satisfied(Requirement("foo==2.5.0")) is True
            assert is_requirement_satisfied(Requirement("foo==2.5.1")) is False

    def test_canonicalises_name(self):
        # ``Foo_Bar`` should resolve via the canonical form ``foo-bar``.
        with patch("mindor.core.foundation.package.installer.version") as v:
            v.return_value = "1.0.0"
            assert is_requirement_satisfied(Requirement("Foo_Bar")) is True
            # canonicalize_name normalises hyphens/underscores/dots.
            v.assert_called_once()
            assert v.call_args[0][0] == "foo-bar"

    def test_prerelease_versions_accepted_when_constraint_allows(self):
        with patch("mindor.core.foundation.package.installer.version", return_value="2.0.0a1"):
            # Per the implementation, prereleases are always considered.
            assert is_requirement_satisfied(Requirement("foo>=2.0.0a0")) is True
