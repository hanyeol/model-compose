"""Every bundled example must load and pass semantic validation.

Examples are the first thing people copy, and nothing else notices when a schema
change leaves one of them behind.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pytest

from mindor.core.compose import validate_compose_config
from mindor.dsl.loader import load_compose_config

EXAMPLES_ROOT = Path(__file__).resolve().parents[3] / "examples"
EXAMPLES = sorted(path.relative_to(EXAMPLES_ROOT).as_posix() for path in EXAMPLES_ROOT.rglob("model-compose*.yml"))

# Remove an entry together with the fix.
KNOWN_INVALID: Dict[str, str] = {
    "model-tasks/face-embedding/dlib/model-compose.yml":                      "`params.normalize_embeddings` is a variable, the schema only takes a boolean",
    "model-tasks/face-embedding/facenet/model-compose.yml":                   "`params.normalize_embeddings` is a variable, the schema only takes a boolean",
    "model-tasks/music-generation/midi-ddsp/model-compose.yml":               "`instrument` is a variable, the schema only takes an enum literal",
    "model-tasks/music-generation/minimax-music3/model-compose.yml":          "workflow references action `generate`, which the component does not declare",
    "model-tasks/music-source-separation/mel-band-roformer/model-compose.yml": "`params:` is empty and parses as null",
    "model-tasks/music-transcription/game/model-compose.yml":                 "`params:` is empty and parses as null",
    "model-tasks/music-transcription/piano-transcription/model-compose.yml":  "`params:` is empty and parses as null",
    "model-tasks/text-generation/llama-lora/huggingface/model-compose.yml":   "action still uses `text`, the schema calls it `prompt`",
    "model-tasks/text-generation/qwen2-quantized/llamacpp/model-compose.yml": "action still uses `text`, the schema calls it `prompt`",
    "workflow-queue/non-stream/dispatcher/model-compose.yml":                 "validator rejects workflows that live on a remote queue worker",
    "workflow-queue/stream/dispatcher/model-compose.yml":                     "validator rejects workflows that live on a remote queue worker",
}


class AnyEnvironment(dict):
    """Supplies a value for every `${env.*}` reference that has no default."""

    NUMERIC = { "VASTAI_VOLUME_ID": "1" }

    def __contains__(self, name: object) -> bool:
        return True

    def get(self, name, default=None):
        return default if default is not None else self.NUMERIC.get(name, "placeholder")


@pytest.mark.parametrize("example", [
    pytest.param(example, marks=pytest.mark.xfail(strict=True, raises=(ValueError, AssertionError), reason=KNOWN_INVALID[example]))
    if example in KNOWN_INVALID else example
    for example in EXAMPLES
])
def test_example_is_valid(example):
    path = EXAMPLES_ROOT / example
    config = load_compose_config(path.parent, [ path ], AnyEnvironment())

    assert validate_compose_config(config) == []


def test_known_invalid_examples_exist():
    assert set(KNOWN_INVALID) <= set(EXAMPLES)
