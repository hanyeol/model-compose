"""A streaming text-generation task that dies mid-generation must end as FAILED.

Runs the huggingface driver end to end (component, workflow runner, controller)
on a randomly initialised GPT-2 built on the fly, so nothing is downloaded.
"""

from __future__ import annotations

import asyncio

import pytest

from mindor.core.component.component import ComponentInstances
from mindor.core.controller.base import TaskStatus
from mindor.core.controller.controller import create_controller
from mindor.dsl.schema.compose import ComposeConfig

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")
tokenizers = pytest.importorskip("tokenizers")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()


@pytest.fixture(scope="module")
def model_path(tmp_path_factory) -> str:
    path = str(tmp_path_factory.mktemp("tiny-gpt2"))
    vocab = { word: index for index, word in enumerate([ "<unk>", "<eos>", *[ f"w{index}" for index in range(62) ] ]) }

    tokenizer = tokenizers.Tokenizer(tokenizers.models.WordLevel(vocab, unk_token="<unk>"))
    tokenizer.pre_tokenizer = tokenizers.pre_tokenizers.Whitespace()
    transformers.PreTrainedTokenizerFast(
        tokenizer_object=tokenizer, unk_token="<unk>", eos_token="<eos>", pad_token="<eos>",
    ).save_pretrained(path)

    torch.manual_seed(0)
    model = transformers.GPT2LMHeadModel(transformers.GPT2Config(
        vocab_size=len(vocab), n_positions=64, n_embd=16, n_layer=1, n_head=1,
        eos_token_id=vocab["<eos>"], bos_token_id=vocab["<eos>"],
    ))
    model.save_pretrained(path)

    return path


async def _start_controller(model_path: str):
    compose = ComposeConfig.model_validate({
        "controller": { "runtime": "native", "adapters": [] },
        "components": [ {
            "id":     "lm",
            "type":   "model",
            "task":   "text-generation",
            "driver": "huggingface",
            "model":  { "provider": "local", "path": model_path },
            "device": "cpu",
            "action": {
                "prompt":            "w1 w2 w3",
                "streaming":         True,
                "min_output_length": 20,
                "max_output_length": 20,
                "params":            { "do_sample": False },
            },
        } ],
        "workflows": [ { "id": "wf", "jobs": [ { "id": "generate", "component": "lm" } ] } ],
    })
    controller = create_controller(
        compose.controller, compose.workflows, compose.machines, compose.components, compose.systems,
        compose.listeners, compose.gateways, compose.tracers, compose.loggers, daemon=False,
    )
    await controller.start()

    return controller


async def _run_stream(controller) -> tuple[list, BaseException | None, TaskStatus]:
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)
    chunks, error = [], None

    try:
        async for chunk in state.output:
            chunks.append(chunk)
    except Exception as e:
        error = e

    final = await asyncio.wait_for(controller.wait_for_terminal_state(state.task_id), timeout=10)

    return chunks, error, final.status


class TestStreamingFailure:
    @pytest.mark.anyio
    async def test_error_during_generation_fails_the_task(self, model_path, monkeypatch):
        forward, calls = transformers.GPT2LMHeadModel.forward, 0

        def _failing_forward(self, *args, **kwargs):
            nonlocal calls
            calls += 1

            if calls > 5:
                raise RuntimeError("CUDA out of memory")

            return forward(self, *args, **kwargs)

        monkeypatch.setattr(transformers.GPT2LMHeadModel, "forward", _failing_forward)
        controller = await _start_controller(model_path)

        try:
            chunks, error, status = await asyncio.wait_for(_run_stream(controller), timeout=60)
        finally:
            await controller.stop()

        assert chunks, "text produced before the failure should still be delivered"
        assert "CUDA out of memory" in str(error)
        assert status == TaskStatus.FAILED

    @pytest.mark.anyio
    async def test_healthy_generation_still_completes(self, model_path):
        controller = await _start_controller(model_path)

        try:
            chunks, error, status = await asyncio.wait_for(_run_stream(controller), timeout=60)
        finally:
            await controller.stop()

        assert error is None and chunks
        assert status == TaskStatus.COMPLETED
