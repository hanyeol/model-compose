from mindor.core.foundation.platform_dirs import app_data_dir
from pathlib import Path
import hashlib

def get_component_state_path(component_id: str) -> Path:
    """Absolute path to a component's per-project persistent state directory
    under ``<xdg_data_home>/mindor/projects/<ns>/components/<component_id>/``.
    Returned without being created — callers mkdir when they first write."""
    return Path(app_data_dir("projects", get_project_namespace(), "components", component_id))

def get_machine_state_path(machine_id: str) -> Path:
    """Absolute path to a shared machine's per-project persistent state
    directory under ``<xdg_data_home>/mindor/projects/<ns>/machines/<machine_id>/``.
    Returned without being created — callers mkdir when they first write."""
    return Path(app_data_dir("projects", get_project_namespace(), "machines", machine_id))

def get_project_namespace() -> str:
    """Short stable hash of the current compose project's working directory.
    Namespaces persistent per-project state (pod auth tokens, caches, ...)
    on the host so parallel compose projects do not collide. Resolves cwd
    first so symlinks / `.`-relative segments map to the same bucket."""
    return hashlib.sha256(str(Path.cwd().resolve()).encode("utf-8")).hexdigest()[:16]
