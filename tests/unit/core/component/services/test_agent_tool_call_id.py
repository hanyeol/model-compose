"""Tests for stable tool_call_id synthesis in the agent component.

When an LLM provider omits or returns an empty `id` for a tool_call block,
`AgentAction._extract_tool_calls` substitutes a hash-based ID derived from
the tool name and arguments. The ID must be deterministic across runs so
repeated invocations with the same payload correlate.
"""

import pytest

from mindor.core.component.services.agent import AgentAction, _stable_tool_call_id


def _extract(message):
    stub = AgentAction.__new__(AgentAction)
    return stub._extract_tool_calls(message)


class TestStableToolCallId:
    def test_same_input_produces_same_id(self):
        a = _stable_tool_call_id("get_weather", {"city": "Seoul", "unit": "celsius"})
        b = _stable_tool_call_id("get_weather", {"city": "Seoul", "unit": "celsius"})
        assert a == b

    def test_key_order_is_irrelevant(self):
        a = _stable_tool_call_id("get_weather", {"city": "Seoul", "unit": "celsius"})
        b = _stable_tool_call_id("get_weather", {"unit": "celsius", "city": "Seoul"})
        assert a == b

    def test_different_arguments_produce_different_ids(self):
        a = _stable_tool_call_id("get_weather", {"city": "Seoul"})
        b = _stable_tool_call_id("get_weather", {"city": "Busan"})
        assert a != b

    def test_different_name_produces_different_id(self):
        a = _stable_tool_call_id("get_weather", {"city": "Seoul"})
        b = _stable_tool_call_id("get_time", {"city": "Seoul"})
        assert a != b

    def test_empty_arguments(self):
        result = _stable_tool_call_id("ping", {})
        assert result.startswith("call_")
        assert len(result) == len("call_") + 16

    def test_non_ascii_arguments(self):
        a = _stable_tool_call_id("get_weather", {"도시": "서울"})
        b = _stable_tool_call_id("get_weather", {"도시": "서울"})
        assert a == b
        assert a.startswith("call_")

    def test_id_shape(self):
        result = _stable_tool_call_id("x", {})
        assert result.startswith("call_")
        hex_part = result[len("call_"):]
        assert len(hex_part) == 16
        assert all(c in "0123456789abcdef" for c in hex_part)


class TestExtractToolCalls:
    def test_preserves_provider_supplied_id(self):
        extracted = _extract({
            "content": [
                {"type": "tool_call", "id": "toolu_01abc", "name": "get_weather", "arguments": {"city": "Seoul"}},
            ]
        })
        assert extracted == [
            {"id": "toolu_01abc", "name": "get_weather", "arguments": {"city": "Seoul"}},
        ]

    def test_synthesizes_id_when_missing(self):
        extracted = _extract({
            "content": [
                {"type": "tool_call", "name": "get_weather", "arguments": {"city": "Seoul"}},
            ]
        })
        assert len(extracted) == 1
        assert extracted[0]["id"].startswith("call_")
        assert extracted[0]["name"] == "get_weather"
        assert extracted[0]["arguments"] == {"city": "Seoul"}

    def test_synthesizes_id_when_empty_string(self):
        extracted = _extract({
            "content": [
                {"type": "tool_call", "id": "", "name": "get_weather", "arguments": {"city": "Seoul"}},
            ]
        })
        assert extracted[0]["id"].startswith("call_")

    def test_synthesizes_id_when_none(self):
        extracted = _extract({
            "content": [
                {"type": "tool_call", "id": None, "name": "get_weather", "arguments": {"city": "Seoul"}},
            ]
        })
        assert extracted[0]["id"].startswith("call_")

    def test_synthesized_id_is_stable_across_extracts(self):
        message = {
            "content": [
                {"type": "tool_call", "name": "get_weather", "arguments": {"city": "Seoul"}},
            ]
        }
        first = _extract(message)
        second = _extract(message)
        assert first[0]["id"] == second[0]["id"]

    def test_mixed_blocks(self):
        extracted = _extract({
            "content": [
                {"type": "text", "text": "Checking the weather for you."},
                {"type": "tool_call", "name": "get_weather", "arguments": {"city": "Seoul"}},
                {"type": "tool_call", "id": "toolu_02", "name": "get_time", "arguments": {}},
            ]
        })
        assert len(extracted) == 2
        assert extracted[0]["id"].startswith("call_")
        assert extracted[1]["id"] == "toolu_02"

    def test_empty_content(self):
        assert _extract({"content": []}) == []
        assert _extract({"content": None}) == []
        assert _extract({}) == []
