from typing import Dict, List, Any
from mindor.dsl.schema.controller import ControllerConfig
from mindor.dsl.schema.machine import MachineConfig
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.listener import ListenerConfig
from mindor.dsl.schema.gateway import GatewayConfig
from mindor.dsl.schema.workflow import WorkflowConfig
from mindor.dsl.schema.tracer import TracerConfig
from mindor.dsl.schema.logger import LoggerConfig
from mindor.dsl.utils.enum import enum_union_to_str

class ControllerRuntimeSpecs:
    def __init__(
        self,
        controller: ControllerConfig,
        machines: List[MachineConfig],
        components: List[ComponentConfig],
        listeners: List[ListenerConfig],
        gateways: List[GatewayConfig],
        workflows: List[WorkflowConfig],
        tracers: List[TracerConfig],
        loggers: List[LoggerConfig]
    ):
        self.controller: ControllerConfig = controller
        self.machines: List[MachineConfig] = machines
        self.components: List[ComponentConfig] = components
        self.listeners: List[ListenerConfig] = listeners
        self.gateways: List[GatewayConfig] = gateways
        self.workflows: List[WorkflowConfig] = workflows
        self.tracers: List[TracerConfig] = tracers
        self.loggers: List[LoggerConfig] = loggers

    def generate_native_runtime_specs(self) -> Dict[str, Any]:
        specs: Dict[str, Any] = {}

        specs["controller"] = { **self.controller.model_dump(), "runtime": "native" }

        if getattr(self.controller.webui, "server_dir", None):
            specs["controller"]["webui"]["server_dir"] = "webui/server"

        if getattr(self.controller.webui, "static_dir", None):
            specs["controller"]["webui"]["static_dir"] = "webui/static"

        specs["machines"] = [ machine.model_dump() for machine in self.machines ]

        specs["components"] = [
            { **component.model_dump(), "runtime": "native" } for component in self.components
        ]

        specs["listeners"] = [ listener.model_dump() for listener in self.listeners ]
        specs["gateways" ] = [ gateway.model_dump()  for gateway  in self.gateways  ]
        specs["workflows"] = [ workflow.model_dump() for workflow in self.workflows ]
        specs["tracers"  ] = [ tracer.model_dump()   for tracer   in self.tracers   ]
        specs["loggers"  ] = [ logger.model_dump()   for logger   in self.loggers   ]

        return enum_union_to_str(specs)
