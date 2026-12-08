from typing import Any, Union, Optional, Dict, List
from pydantic import Field, model_validator
from ...common import CommonActionConfig

class CommonShellActionConfig(CommonActionConfig):
    command: Union[List[str], List[List[str]]] = Field(..., description="Shell command or list of commands to execute.")
    stdin: Optional[Any] = Field(default=None, description="Bytes, text, or byte-stream resource piped to the command's standard input.")
    working_dir: Optional[str] = Field(default=None, description="Working directory the command runs from.")
    env: Dict[str, str] = Field(default_factory=dict, description="Environment variables set for the command process.")
    timeout: Optional[Union[str, int, float]] = Field(default=None, description="Maximum time to wait for the command to complete before failing.")
    success_when: Optional[Union[int, str, List[Union[int, str]]]] = Field(default=None, description="Exit codes that mark the command as successful; defaults to `[0]` when unset.")
    fail_when: Optional[Union[int, str, List[Union[int, str]]]] = Field(default=None, description="Exit codes that mark the command as failed; all other codes succeed.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of input commands processed per batch.")
    streaming: Union[bool, str] = Field(default=False, description="Whether stdout lines are emitted incrementally as they are produced.")

    @model_validator(mode="after")
    def validate_success_or_fail_when(self):
        if self.success_when is not None and self.fail_when is not None:
            raise ValueError("'success_when' and 'fail_when' are mutually exclusive")
        return self
