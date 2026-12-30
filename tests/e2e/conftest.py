"""Fixtures shared by the end-to-end suites."""

from __future__ import annotations

from typing import Any, Dict

import pytest

from mindor.core.component.component import ComponentInstances
from mindor.core.controller.controller import create_controller
from mindor.dsl.schema.compose import ComposeConfig


@pytest.fixture
async def start_controller():
    """Factory that boots an in-process controller from a plain config dict."""
    controllers = []

    async def _start(config: Dict[str, Any]):
        compose = ComposeConfig.model_validate({ "controller": { "runtime": "native", "adapters": [] }, **config })
        controller = create_controller(
            compose.controller, compose.workflows, compose.machines, compose.components, compose.systems,
            compose.listeners, compose.gateways, compose.tracers, compose.loggers, daemon=False,
        )
        await controller.start()
        controllers.append(controller)

        return controller

    yield _start

    for controller in controllers:
        for task_id in list(controller._inflight_tasks):
            await controller.cancel_workflow(task_id)

        await controller.stop()

    # A non-daemon controller leaves components to their owner. An isolated one
    # that is not stopped keeps its worker process, and with it this test run, alive.
    for component in list(ComponentInstances.values()):
        if component.started:
            await component.stop()
