from typing import Union, Dict, List, Generator
from pathlib import Path
from dotenv import dotenv_values
from contextlib import contextmanager
import os

def load_env_files(work_dir: Union[ str, Path ], env_files: List[Union[ str, Path ]]) -> Dict[str, str]:
    if len(env_files) == 0:
        env_file = Path(work_dir) / ".env"

        if env_file.exists():
            env_files.append(env_file)
    
    env_dicts = []

    for env_file in env_files:
        env_dicts.append(dotenv_values(env_file))

    merged_env = {}

    for env_dict in env_dicts:
        merged_env.update({key: value for key, value in env_dict.items() if value is not None})

    return merged_env

def merge_env_data(env: Dict[str, str], env_data: List[str]) -> Dict[str, str]:
    # Merge current shell environment variables (overrides .env file values)
    env.update(os.environ)

    for env_entry in env_data:
        if "=" not in env_entry:
            raise ValueError(f"Invalid env entry: {env_entry}")

        key, value = env_entry.split("=", 1)
        env[key] = value

    return env

@contextmanager
def override_environ(env: Dict[str, str]) -> Generator[None, None, None]:
    """Temporarily overlay `env` onto os.environ and restore the prior values on exit."""
    original_env = { key: os.environ.get(key) for key in env }
    os.environ.update(env)

    try:
        yield
    finally:
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
