"""Tests for the unified model cache root."""

import os

import pytest

from mindor.core.foundation.model_cache import model_cache_dir


@pytest.fixture
def cache_home(tmp_path, monkeypatch):
    root = tmp_path / "mindor-cache"
    monkeypatch.setenv("MINDOR_CACHE_HOME", str(root))
    return root


class TestModelCacheDir:
    def test_lives_under_app_cache_models(self, cache_home):
        assert model_cache_dir() == os.path.join(str(cache_home), "models")

    def test_joins_subpaths(self, cache_home):
        assert model_cache_dir("sonic", "checkpoints") == os.path.join(str(cache_home), "models", "sonic", "checkpoints")
