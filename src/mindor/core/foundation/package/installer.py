from typing import Optional, Tuple, List, Dict, Union
from pathlib import Path
from packaging.requirements import Requirement, SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version, InvalidVersion
from importlib.metadata import version, metadata, PackageNotFoundError
from mindor.core.foundation.platform_dirs import app_cache_dir
from mindor.core.utils.github import download_github_tarball
from mindor.core.utils.locks import AsyncFileLock
from mindor.core.utils.shell import run_command
from mindor.core.logger import logging
import asyncio, importlib, re, shutil, subprocess, sys, tempfile
import mindor

# The directory that hosts the running `mindor` package — site-packages root
# under a normal install, or `src/` under an editable install. Custom services
# that need to drop an ad-hoc package alongside `mindor` (rename-and-install
# patterns for upstream repos that ship as a bare `src/`) copy into this root
# so the new package becomes importable without touching `sys.path`.
_MINDOR_INSTALL_ROOT: Path = Path(mindor.__file__).resolve().parent.parent

async def install_packages(
    package_specs: List[str],
    repository: Optional[str] = None,
    pip_options: Optional[List[str]] = None,
) -> None:
    """Install `package_specs` into the running interpreter via uv or pip.

    Pass `repository` to override the default PyPI resolution with a direct
    URL or a wheel index. `pip_options` appends extra flags to the command.
    """
    install_specs, extra_options = _resolve_install_specs(package_specs, repository)
    pip_options = extra_options + (pip_options or [])

    uv_path = shutil.which("uv")

    if uv_path:
        command = [
            uv_path, "pip", "install",
            "--python", sys.executable,
            "--break-system-packages",
            *install_specs,
        ] + pip_options
    else:
        supports_break_system_packages = Version(version("pip")) >= Version("23.0.1")
        command = [
            sys.executable, "-m", "pip", "install",
            "--upgrade",
            *([ "--break-system-packages" ] if supports_break_system_packages else []),
            *install_specs,
        ] + pip_options

    logging.info(f"Installing packages: {' '.join(package_specs)}")

    # Inherit stdout/stderr so long builds show live progress and pip's
    # error output stays visible on failure.
    process = await asyncio.create_subprocess_exec(
        *command,
        stdin=asyncio.subprocess.DEVNULL,
    )

    await process.wait()

    if process.returncode != 0:
        raise subprocess.CalledProcessError(process.returncode, command)

def _git_source_cache_dir(module_name: str, revision: Optional[str]) -> Path:
    """Return the current account's cache path for one GitHub source revision."""
    return Path(app_cache_dir("git-sources")) / module_name / (revision or "HEAD")


async def install_package_from_github(
    module_name: str,
    repo_url: str,
    revision: Optional[str] = None,
    submodules: Optional[List[Tuple[str, str, Optional[str]]]] = None,
    source_path: Optional[str] = None,
    subdirs: Optional[List[Union[str, Tuple[str, str]]]] = None,
    bundle: Optional[Tuple[str, List[str]]] = None,
    pip_options: Optional[List[str]] = None,
) -> None:
    """Fetch a GitHub repository and install selected pieces of it locally.

    Downloads once into ``<app cache>/git-sources/<module_name>/<revision>``
    (or ``.../<module_name>/HEAD`` when ``revision`` is not pinned), optionally
    patches the cached tree via ``submodules``, then processes ``source_path``,
    ``subdirs``, and ``bundle`` against it. Keying the cache by revision and
    account keeps two callers that request different revisions or accounts of
    the same module from clobbering each other — the earlier caller's clone
    stays intact under its own cache directory.

    ``submodules`` patches missing submodules onto vendor forks — upstream
    repos that vendored a subtree but dropped its ``.gitmodules`` entries
    (e.g. HY-World-2.0 vendoring gsplat without the glm submodule). Each entry
    ``(path, repo_url, revision)`` mirrors a ``.gitmodules`` record and is
    fetched into ``<clone_dir>/<path>`` right after the main clone, so any
    downstream ``source_path`` / ``subdirs`` / ``bundle`` step sees the tree
    with the vendored dependency in place. Already-populated targets are
    skipped.

    ``source_path`` names a directory whose ``setup.py`` / ``pyproject.toml``
    should be built by pip (single build root). Use for upstream packages
    with C/CUDA extensions; ``pip_options`` is forwarded verbatim (typically
    ``["--no-build-isolation"]`` when the upstream ``setup.py`` imports torch
    at build time — pip's isolated build env has none).

    ``subdirs`` lists pure-Python source folders to drop next to ``mindor``
    without invoking pip. Each entry is either a package name (used as both
    source and target) or a ``(package_name, source_path)`` tuple that
    renames the copied subdirectory; renamed entries also get their internal
    ``import``/``from`` references to the original top rewritten to the new
    name.

    ``bundle`` groups several loose repo-root modules under a single new
    package. Pass ``(package_name, [source, ...])`` where each ``source`` is
    either a directory or a bare ``.py`` file at the repo root (relative to
    the clone). The sources are copied under ``_MINDOR_INSTALL_ROOT/
    <package_name>/`` with a generated ``__init__.py``, and every top-level
    reference to one of the bundled names is rewritten to
    ``<package_name>.<name>`` so cross-module imports inside the bundle
    resolve. Use for upstream repos that ship scripts/modules at the root
    without packaging metadata (e.g. TripoSplat, FLOAT) — this avoids both
    polluting the top-level import namespace and the need for pip.

    Downloads via ``git clone --recursive`` when the ``git`` binary is on
    PATH (needed for repos with submodules or LFS assets); falls back to a
    tarball otherwise. The tarball fallback silently drops submodules — repos
    that require them will surface as import/build failures further down.
    """
    clone_dir = _git_source_cache_dir(module_name, revision)
    use_git = shutil.which("git") is not None

    if not clone_dir.exists():
        clone_dir.parent.mkdir(parents=True, exist_ok=True)

        # Prefer git when the binary is on PATH — needed for repos with
        # submodules or LFS content. Fall back to a tarball otherwise;
        # submodule-bearing repos silently lose their submodules on the tarball
        # path and will surface as import/build failures further down.
        if use_git:
            # Two-step clone-then-checkout so `revision` can be a branch, tag,
            # or commit SHA. `git clone --branch` refuses SHAs, and the rest of
            # this repo already pins upstreams by short SHA (see musetalk,
            # latentsync, hallo3, ...), so a SHA-friendly path is mandatory.
            command = [ "git", "clone", "--recursive", repo_url, str(clone_dir) ]
            _, stderr, returncode = await run_command(command)

            if returncode != 0:
                raise subprocess.CalledProcessError(returncode, command, stderr=stderr)

            if revision is not None:
                command = [ "git", "checkout", revision ]
                _, stderr, returncode = await run_command(command, working_dir=str(clone_dir))

                if returncode != 0:
                    raise subprocess.CalledProcessError(returncode, command, stderr=stderr)

                command = [ "git", "submodule", "update", "--init", "--recursive" ]
                _, stderr, returncode = await run_command(command, working_dir=str(clone_dir))

                if returncode != 0:
                    raise subprocess.CalledProcessError(returncode, command, stderr=stderr)
        else:
            await download_github_tarball(repo_url, revision, clone_dir)

    if submodules is not None:
        for path, repo_url, revision in submodules:
            module_dir = clone_dir / path

            # Treat an existing non-empty target as already populated — matches
            # how git itself leaves initialized submodules alone.
            if module_dir.exists() and any(module_dir.iterdir()):
                continue

            module_dir.parent.mkdir(parents=True, exist_ok=True)

            if use_git:
                command = [ "git", "clone", "--recursive", repo_url, str(module_dir) ]
                _, stderr, returncode = await run_command(command)

                if returncode != 0:
                    raise subprocess.CalledProcessError(returncode, command, stderr=stderr)

                if revision is not None:
                    command = [ "git", "checkout", revision ]
                    _, stderr, returncode = await run_command(command, working_dir=str(module_dir))

                    if returncode != 0:
                        raise subprocess.CalledProcessError(returncode, command, stderr=stderr)

                    command = [ "git", "submodule", "update", "--init", "--recursive" ]
                    _, stderr, returncode = await run_command(command, working_dir=str(module_dir))

                    if returncode != 0:
                        raise subprocess.CalledProcessError(returncode, command, stderr=stderr)
            else:
                await download_github_tarball(repo_url, revision, module_dir)

    if source_path is not None:
        package_dir = clone_dir / source_path

        if not package_dir.exists():
            raise FileNotFoundError(f"Package source '{source_path}' not found in downloaded repo at {clone_dir}")

        # Pip replaces the entire installed tree on every install, so a prior
        # `.mindor-revision` is guaranteed to be wiped — only the drop-next-to-
        # mindor paths below need the explicit teardown. Recording the installed
        # revision after pip install (located via `find_spec(module_name)`) lets
        # the matching `is_package_installed(module_name, revision=...)` guard
        # in the caller short-circuit on subsequent runs when the pin is
        # unchanged.
        await install_packages([ str(package_dir) ], pip_options=pip_options)

        if revision is not None:
            _save_installed_revision_for_module(module_name, revision)

    if subdirs is not None:
        for package in subdirs:
            if isinstance(package, tuple):
                package_name, package_source_path = package
            else:
                package_name, package_source_path = package, package

            source = clone_dir / package_source_path
            package_dir = _MINDOR_INSTALL_ROOT / package_name

            if not source.exists():
                raise FileNotFoundError(f"Package source '{package_source_path}' not found in downloaded repo at {clone_dir}")

            # Serialize writers under the host's _MINDOR_INSTALL_ROOT. Unlike
            # `install_packages`, which delegates to pip/uv (their own locking
            # and atomic rename-into-place make an outer lock redundant), the
            # subdirs/bundle paths do raw shutil copies with no upstream guarantee,
            # so without this lock two concurrent writers could race a half-
            # populated tree into place (#28).
            async with AsyncFileLock(_MINDOR_INSTALL_ROOT / f".{package_name}.mindor.lock"):
                # Re-check under the lock: another writer may have finished the
                # install for this revision while we were waiting.
                if package_dir.exists() and _is_revision_installed(package_dir, revision):
                    continue

                if package_dir.exists():
                    shutil.rmtree(package_dir)

                shutil.copytree(source, package_dir)

                # `package_source_path == "."` means the repo root is the package —
                # there is no original top-level module name to rewrite. Skip the
                # rewrite in that case; callers that rely on the repo root being
                # on sys.path (e.g. because upstream uses `from models import ...`
                # style top-level imports) are expected to insert it themselves at
                # load time.
                parts = Path(package_source_path).parts
                top_module = parts[0] if parts else None

                if top_module is not None and top_module != package_name:
                    rewrite_python_imports(package_dir, { top_module: package_name })

                if revision is not None:
                    _save_installed_revision(package_dir, revision)

    if bundle is not None:
        package_name, sources = bundle
        package_dir = _MINDOR_INSTALL_ROOT / package_name

        async with AsyncFileLock(_MINDOR_INSTALL_ROOT / f".{package_name}.mindor.lock"):
            if not (package_dir.exists() and _is_revision_installed(package_dir, revision)):
                if package_dir.exists():
                    shutil.rmtree(package_dir)

                package_dir.mkdir(parents=True, exist_ok=False)
                (package_dir / "__init__.py").write_text("", encoding="utf-8")

                top_modules: List[str] = []

                for source_path in sources:
                    source = clone_dir / source_path
                    top_module = Path(source_path).stem

                    if source.is_dir():
                        shutil.copytree(source, package_dir / top_module)
                    elif source.is_file():
                        shutil.copy2(source, package_dir / f"{top_module}.py")
                    else:
                        raise FileNotFoundError(f"Bundle source '{source_path}' not found in downloaded repo at {clone_dir}")

                    top_modules.append(top_module)

                rewrite_python_imports(package_dir, { name: f"{package_name}.{name}" for name in top_modules })

                if revision is not None:
                    _save_installed_revision(package_dir, revision)

    importlib.invalidate_caches()

def is_package_installed(module_name: str, revision: Optional[str] = None) -> bool:
    """Return True when `module_name` is importable.

    When `revision` is passed, additionally require that the installed package
    carries a matching `.mindor-revision` marker.
    """
    spec = importlib.util.find_spec(module_name)

    if spec is not None:
        if revision is not None:
            package_dir = _resolve_package_dir(spec)

            if package_dir is not None and _is_revision_installed(package_dir, revision):
                return True
        else:
            return True

    return False

def patch_installed_module_source(
    module_name: str,
    relative_path: str,
    replacements: List[Tuple[str, str]],
) -> bool:
    """Apply text replacements to a file inside an installed package.

    Locates the package via `find_spec`, resolves `relative_path` under the
    package directory, and performs each `(old, new)` substring replacement
    in order. Returns True and invalidates importlib caches when the file
    actually changed.
    """
    spec = importlib.util.find_spec(module_name)

    if spec is None or spec.origin is None:
        return False

    source_path = Path(spec.origin).parent / relative_path

    if not source_path.is_file():
        return False

    source = source_path.read_text(encoding="utf-8")
    patched_source = source

    for old, new in replacements:
        patched_source = patched_source.replace(old, new)

    if patched_source == source:
        return False

    source_path.write_text(patched_source, encoding="utf-8")
    importlib.invalidate_caches()

    return True

def rewrite_python_imports(root: Path, mapping: Dict[str, str]) -> None:
    """Rewrite top-level import names inside every `.py` file under `root`.

    For each `old -> new` pair, replaces occurrences of `import old[.…]` and
    `from old[.…] import …` at the start of any line.
    """
    patterns: List[Tuple[re.Pattern[str], str]] = []

    for old, new in mapping.items():
        old_escaped = re.escape(old)
        patterns.append((re.compile(rf"(?m)^(\s*import\s+){old_escaped}(\b)"), rf"\1{new}\2"))
        patterns.append((re.compile(rf"(?m)^(\s*from\s+){old_escaped}(\b)"), rf"\1{new}\2"))

    for path in root.rglob("*.py"):
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        rewritten = source

        for pattern, replacement in patterns:
            rewritten = pattern.sub(replacement, rewritten)

        if rewritten != source:
            path.write_text(rewritten, encoding="utf-8")

def parse_requirement(package_spec: str) -> Optional[Requirement]:
    """Parse `package_spec` as a PEP 508 requirement, or return None on failure."""
    try:
        return Requirement(package_spec)
    except Exception:
        return None

def is_requirement_satisfied(
    requirement: Requirement,
    repository: Optional[str] = None,
    canonical_names: Optional[List[str]] = None,
) -> bool:
    """Check whether an installed distribution satisfies `requirement`.

    `repository` narrows the check to a specific wheel channel. `canonical_names`
    lists extra distribution names to accept as equivalent.
    """
    specifier: SpecifierSet = requirement.specifier

    for name in [ requirement.name ] + (canonical_names or []):
        try:
            installed_version = version(canonicalize_name(name))  # e.g. "4.41.2"
        except PackageNotFoundError:
            continue

        if specifier and not specifier.contains(installed_version, prereleases=True):
            continue

        if requirement.extras and not is_extra_requirement_satisfied(requirement):
            continue

        if not _installed_wheel_matches_channel(installed_version, repository):
            continue

        return True

    return False

def is_extra_requirement_satisfied(requirement: Requirement) -> bool:
    """Check whether the extras listed on `requirement` have their dependencies installed.

    Walks the `Requires-Dist` entries gated by `extra == "..."` markers and
    verifies each dependency is itself satisfied.
    """
    distribution_name = canonicalize_name(requirement.name)

    try:
        distribution_metadata = metadata(distribution_name)
    except PackageNotFoundError:
        return False

    requires_dist = distribution_metadata.get_all("Requires-Dist") or []
    provides_extra = { canonicalize_name(extra) for extra in distribution_metadata.get_all("Provides-Extra") or [] }
    requested_extras = { canonicalize_name(extra) for extra in requirement.extras }

    if not requested_extras.issubset(provides_extra):
        return False

    for dependency_spec in requires_dist:
        try:
            dependency = Requirement(dependency_spec)
        except Exception:
            continue

        if dependency.marker is None:
            continue

        if not any(dependency.marker.evaluate({ "extra": extra }) for extra in requested_extras):
            continue

        if not is_requirement_satisfied(dependency):
            return False

    return True

def remove_requirement(requirements: List[str], package_name: str) -> Optional[str]:
    """Remove the first spec in `requirements` that targets `package_name` and return it.

    Mutates `requirements` in place; returns None when no matching spec is present.
    """
    canonical_name = canonicalize_name(package_name)

    for index, spec in enumerate(requirements):
        requirement = parse_requirement(spec)

        if requirement and canonicalize_name(requirement.name) == canonical_name:
            return requirements.pop(index)

    return None

def get_mindor_install_root() -> Path:
    return _MINDOR_INSTALL_ROOT

def _installed_wheel_matches_channel(installed_version: str, repository: Optional[str]) -> bool:
    """Return False when the installed wheel came from a different CUDA channel than `repository`.

    Compares the installed version's local segment against the channel parsed
    from `repository`. Returns True when either side has no channel.
    """
    if repository is None:
        return True

    channel_match = re.search(r"/whl/([^/]+)/?$", repository)

    if channel_match is None:
        return True

    requested_channel = channel_match.group(1)

    try:
        installed_channel = Version(installed_version).local
    except InvalidVersion:
        return True

    if not installed_channel:
        return True

    return installed_channel == requested_channel

def _is_revision_installed(package_dir: Path, revision: str) -> bool:
    """Return True when `package_dir`'s `.mindor-revision` matches `revision`."""
    revision_path = package_dir / ".mindor-revision"

    try:
        return revision_path.read_text(encoding="utf-8").strip() == revision
    except FileNotFoundError:
        return False
    except OSError:
        return False

def _save_installed_revision(package_dir: Path, revision: str) -> None:
    """Record the installed revision inside `package_dir` via a `.mindor-revision` marker."""
    revision_path = package_dir / ".mindor-revision"
    revision_path.write_text(revision, encoding="utf-8")

def _save_installed_revision_for_module(module_name: str, revision: str) -> None:
    """Resolve `module_name`'s installed directory and record the revision there.

    Invalidates import caches first so `find_spec` sees any just-installed package.
    """
    importlib.invalidate_caches()

    spec = importlib.util.find_spec(module_name)

    if spec is None:
        return

    package_dir = _resolve_package_dir(spec)

    if package_dir is None:
        return

    _save_installed_revision(package_dir, revision)

def _resolve_install_specs(package_specs: List[str], repository: Optional[str]) -> Tuple[List[str], List[str]]:
    """Translate (specs, repository) into (final_specs, extra_pip_options).

    Direct-URL repositories replace the specs entirely. Other values are
    treated as an index URL and surface as a `--index-url` option.
    """
    if repository is None:
        return package_specs, []

    if repository.startswith("git+"):
        return [ repository ], []

    if repository.endswith((".whl", ".tar.gz", ".zip")):
        return [ repository ], []

    return package_specs, [ "--index-url", repository ]

def _resolve_package_dir(spec: "importlib.machinery.ModuleSpec") -> Optional[Path]:
    """Return the on-disk directory that holds the installed package.

    Prefers `submodule_search_locations` and falls back to the parent of
    `spec.origin`. Returns None when neither is available.
    """
    locations = spec.submodule_search_locations

    if locations:
        return Path(next(iter(locations)))

    if spec.origin and spec.origin not in ("built-in", "frozen"):
        return Path(spec.origin).parent

    return None
