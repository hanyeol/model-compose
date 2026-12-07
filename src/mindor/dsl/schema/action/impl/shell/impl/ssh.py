from typing import Union
from pydantic import Field
from .common import CommonShellActionConfig

class SshShellActionConfig(CommonShellActionConfig):
    pty: Union[bool, str] = Field(default=False, description="Whether to allocate a pseudo-terminal.")
