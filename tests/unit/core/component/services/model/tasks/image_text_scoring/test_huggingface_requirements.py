"""Setup requirements of the HuggingFace image-text-scoring drivers.

The Qwen3-VL processor refuses to load without torchvision; the CLIP family
does not need it.
"""

from __future__ import annotations

from typing import List
from unittest.mock import MagicMock

import pytest

from mindor.core.component.services.model.base.huggingface import base as huggingface_base
from mindor.core.component.services.model.tasks.image_text_scoring.huggingface.architectures import qwen3_vl
from mindor.core.component.services.model.tasks.image_text_scoring.huggingface.architectures.clip import (
    ClipHuggingfaceImageTextScoringTaskDriver,
)
from mindor.core.component.services.model.tasks.image_text_scoring.huggingface.architectures.qwen3_vl import (
    Qwen3VlHuggingfaceImageTextScoringTaskDriver,
)
from mindor.dsl.schema.component import HuggingfaceImageTextScoringModelComponentConfig


def _get_requirements(driver_class: type, architecture: str) -> List[str]:
    config = HuggingfaceImageTextScoringModelComponentConfig(
        type="model",
        task="image-text-scoring",
        driver="huggingface",
        architecture=architecture,
        model="dummy/model",
    )
    owner = MagicMock()
    owner.id = "image-text-scoring"
    owner.config = config
    return driver_class(owner, daemon=False)._get_setup_requirements()


@pytest.fixture(autouse=True)
def _keep_torch_specs(monkeypatch: pytest.MonkeyPatch) -> None:
    # torch_requirements probes nvidia-smi; keep the specifiers untouched.
    for module in (huggingface_base, qwen3_vl):
        monkeypatch.setattr(module, "torch_requirements", lambda *specs: list(specs), raising=False)


def test_qwen3_vl_requires_torchvision():
    requirements = _get_requirements(Qwen3VlHuggingfaceImageTextScoringTaskDriver, "qwen3-vl")

    assert "torch" in requirements
    assert "torchvision" in requirements


@pytest.mark.parametrize("architecture", [ "clip", "siglip" ])
def test_clip_family_requirements_unchanged(architecture: str):
    assert _get_requirements(ClipHuggingfaceImageTextScoringTaskDriver, architecture) == [
        "torch",
        "transformers>=4.52.0",
        "huggingface_hub<3.0",
        "accelerate",
        "peft>=0.5.0",
        "sentencepiece",
    ]
