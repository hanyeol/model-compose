"""Setup requirements of the HuggingFace image-text-to-text driver.

The Qwen-VL and InternVL processors refuse to load without torchvision, so setup
has to install it before the first model load. The other architectures do not need it.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from mindor.core.component.services.model.base.huggingface import base as huggingface_base
from mindor.core.component.services.model.tasks.image_text_to_text import huggingface as huggingface_driver
from mindor.core.component.services.model.tasks.image_text_to_text.huggingface import HuggingfaceImageTextToTextTaskDriver
from mindor.dsl.schema.component import HuggingfaceImageTextToTextModelComponentConfig


def _make_driver(architecture: str) -> HuggingfaceImageTextToTextTaskDriver:
    config = HuggingfaceImageTextToTextModelComponentConfig(
        type="model",
        task="image-text-to-text",
        driver="huggingface",
        architecture=architecture,
        model="dummy/model",
    )
    owner = MagicMock()
    owner.id = "image-text-to-text"
    owner.config = config
    return HuggingfaceImageTextToTextTaskDriver(owner, daemon=False)


@pytest.fixture(autouse=True)
def _keep_torch_specs(monkeypatch: pytest.MonkeyPatch) -> None:
    # torch_requirements probes nvidia-smi; keep the specifiers untouched.
    for module in (huggingface_base, huggingface_driver):
        monkeypatch.setattr(module, "torch_requirements", lambda *specs: list(specs), raising=False)


@pytest.mark.parametrize("architecture", [ "auto", "qwen2-vl", "qwen2.5-vl", "internvl" ])
def test_requires_torchvision(architecture: str):
    requirements = _make_driver(architecture)._get_setup_requirements()

    assert "torch" in requirements
    assert "torchvision" in requirements


@pytest.mark.parametrize("architecture", [ "llava", "llava-next", "idefics3", "lighton-ocr" ])
def test_does_not_require_torchvision(architecture: str):
    requirements = _make_driver(architecture)._get_setup_requirements()

    assert "torch" in requirements
    assert "torchvision" not in requirements


def test_lighton_ocr_keeps_transformers_v5_pin():
    requirements = _make_driver("lighton-ocr")._get_setup_requirements()

    assert [ r for r in requirements if r.startswith("transformers") ] == [ "transformers>=5.0.0" ]
