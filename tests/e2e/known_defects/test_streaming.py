"""Known defects: streams used in ways a single-use source cannot support."""

from __future__ import annotations

from typing import Any, Dict

import pytest

from mindor.core.compose import validate_compose_config
from mindor.dsl.schema.compose import ComposeConfig


def _streaming_shell(*command: str, **fields: Any) -> Dict[str, Any]:
    return { "type": "shell", "action": { "command": list(command), "streaming": True }, **fields }


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="validation does not know which job outputs are single-use streams")
def test_two_readers_of_one_stream_are_reported_by_validate():
    compose = ComposeConfig.model_validate({
        "components": [
            _streaming_shell("echo", "hi", id="gen"),
            { "id": "cat", "type": "shell", "action": { "command": [ "cat" ], "stdin": "${input.text}" } },
        ],
        "workflows": [ { "id": "wf", "jobs": [
            { "id": "source", "component": "gen" },
            { "id": "a", "component": "cat", "depends_on": [ "source" ], "input": { "text": "${jobs.source.output}" } },
            { "id": "b", "component": "cat", "depends_on": [ "source" ], "input": { "text": "${jobs.source.output}" } },
        ] } ],
    })

    assert validate_compose_config(compose) != []
