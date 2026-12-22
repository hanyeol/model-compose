from __future__ import annotations

from typing import Optional, Union, List
import asyncio

_BROKEN_XET_VERSIONS = frozenset({ "1.33.0" })

async def hf_hub_download(
    repo_id: str,
    filename: str,
    subfolder: Optional[str] = None,
    revision: Optional[str] = None,
    cache_dir: Optional[str] = None,
    local_files_only: Union[bool, str] = False,
    token: Optional[str] = None,
) -> str:
    import huggingface_hub

    _disable_broken_xet(huggingface_hub.__version__)

    return await asyncio.to_thread(
        huggingface_hub.hf_hub_download,
        repo_id=repo_id,
        filename=filename,
        subfolder=subfolder,
        revision=revision,
        cache_dir=cache_dir,
        local_files_only=local_files_only,
        token=token,
    )

async def snapshot_download(
    repo_id: str,
    revision: Optional[str] = None,
    cache_dir: Optional[str] = None,
    allow_patterns: Optional[List[str]] = None,
    local_files_only: Union[bool, str] = False,
    token: Optional[str] = None,
) -> str:
    import huggingface_hub

    _disable_broken_xet(huggingface_hub.__version__)

    return await asyncio.to_thread(
        huggingface_hub.snapshot_download,
        repo_id=repo_id,
        revision=revision,
        cache_dir=cache_dir,
        allow_patterns=allow_patterns,
        local_files_only=local_files_only,
        token=token,
    )

def _disable_broken_xet(version: str) -> None:
    # Listed huggingface_hub releases hit the Xet `xet-read-token` endpoint
    # for Xet-disabled repos (e.g. bert-base-uncased) and 404, breaking
    # snapshot_download / hf_hub_download for legacy models. Flip the
    # runtime flag so the library takes the legacy path; other versions
    # are unaffected. Idempotent.
    if version in _BROKEN_XET_VERSIONS:
        from huggingface_hub import constants

        constants.HF_HUB_DISABLE_XET = True
