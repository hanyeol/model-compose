from typing import Any, Optional
from mindor.dsl.schema.component import WorkflowComponentConfig
from mindor.dsl.schema.action import ActionConfig, WorkflowActionConfig
from mindor.core.machine.service import MachineService
from ..action.base import ComponentAction
from ..base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ..context import ComponentActionContext

class WorkflowAction(ComponentAction):
    config: WorkflowActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        is_direct_output = not self.config.output or self.config.output == "${output}"

        input = (await context.render_variable(self.config.input)) if self.config.input else context.input
        output = await context.workflow.workflow_delegate(self.config.workflow, input, context.workflow.interrupt_handler)
        context.register_source("output", output)

        return (await context.render_variable(self.config.output)) if not is_direct_output else output

@register_component(ComponentType.WORKFLOW)
class WorkflowComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: WorkflowComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        return await WorkflowAction(
            self,
            action
        ).run(context)
