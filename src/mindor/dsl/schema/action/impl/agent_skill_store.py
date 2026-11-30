from typing import Union, Literal, Optional, List, Annotated, Any
from enum import Enum
from pydantic import Field
from .common import CommonActionConfig

class AgentSkillStoreActionMethod(str, Enum):
    GET = "get"

class CommonAgentSkillStoreActionConfig(CommonActionConfig):
    method: AgentSkillStoreActionMethod = Field(..., description="Skill catalog operation this action performs.")

class AgentSkillStoreGetActionConfig(CommonAgentSkillStoreActionConfig):
    method: Literal[AgentSkillStoreActionMethod.GET]
    name: Any = Field(..., description="Name of the skill to retrieve. May be a single string, a list, or a stream.")
    batch_size: Optional[int] = Field(default=None, ge=1, description="Batch size when name is a list or stream.")

AgentSkillStoreActionConfig = Annotated[
    Union[
        AgentSkillStoreGetActionConfig,
    ],
    Field(discriminator="method")
]
