from mindor.core.foundation.requirement_manager import RequirementManager

class RuntimeManager(RequirementManager):
    """Base for runtime managers that orchestrate an isolated runtime (venv,
    container, remote pod, native host). Inherits requirement declaration /
    install from `RequirementManager`; subclasses layer their own lifecycle
    (setup/teardown + start/stop or launch/terminate)."""
