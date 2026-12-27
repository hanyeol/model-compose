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

    All specs go into a single pip/uv command so the resolver sees every
    constraint at once. Installing one spec at a time lets the resolver
    ignore co-installed-but-unrelated packages — e.g. `pip install --upgrade
    huggingface_hub` on an env with `diffusers==0.41` silently upgrades
    `huggingface_hub` to 2.x even though diffusers pins it `<2.0`
    (#177). Grouping specs under one invocation lets
    the resolver pick a mutually compatible version set, or fail loudly.

    Each entry in `package_specs` follows pip syntax — a versioned requirement
    (`"torch>=2.0.0"`), a direct URL (`"git+https://github.com/..."`), a local
    path, or any other spec pip accepts.

    `repository` names where to fetch from, when the caller wants to override
    the default PyPI resolution. Three shapes are recognized:

    - `"git+<url>"` — install the git URL directly; ``package_specs`` is
      ignored and ``repository`` becomes the sole install target. Callers
      should only pair this form with a single-item ``package_specs``.
    - A direct archive URL (ends with ``.whl`` / ``.tar.gz`` / ``.zip``) —
      install the archive directly; same single-target rule as above.
    - Any other value — treated as a wheel index URL, passed through as
      ``--index-url <repository>`` while every entry in ``package_specs``
      resolves against it.

    `pip_options` appends extra flags not covered by `repository`
    (e.g. ``["--no-deps"]``, ``["--no-build-isolation"]``). Combines with
    the index-url form when both are set.

    pip's default `install` refuses to touch a same-named distribution, so
    `--upgrade` is always passed on the pip path to force resolution against
    the requested spec. uv already honors the spec on every install and
    treats `--upgrade` as "re-resolve the entire dependency tree against
    the latest versions" — which would drag unrelated pins (torch/CUDA
    channels) forward — so we deliberately omit `--upgrade` on the uv path.

    Prefers uv when available (faster resolves, and uv's default hardlink
    install shares wheel bytes across venvs on the same filesystem — a large
    deal for torch/CUDA installs). Falls back to `python -m pip install` when
    uv isn't on PATH. Either way, the install targets `sys.executable`, so
    the package is importable in the same process. Callers running on
    filesystems that don't support hardlinks (RunPod MooseFS volumes)
    override uv's default with `UV_LINK_MODE=copy` in the environment.

    `--break-system-packages` is passed because containerized runtimes
    (RunPod, Docker) often sit on a PEP 668 "externally managed" system
    Python; both uv and pip would otherwise refuse to install anything.
    The flag is a no-op in venvs and on non-marked interpreters, so it
    is safe to pass whenever the target pip supports it. pip added the
    flag in 23.0.1, so older pips (Ubuntu 22.04's stock venv ships 22.0.2)
    would reject it as an unknown option (#178) —
    skip it there. uv has always supported the flag.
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
    ``subdirs``, and ``bundle`` against it. Keying the cache by revision keeps
    two callers that request different revisions of the same module from
    clobbering each other — the earlier caller's clone stays intact under its
    own revision directory, and a later caller with a different revision
    creates a fresh clone next to it.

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
    carries a matching `.mindor-revision` file — the one
    `install_package_from_github` writes next to its installs. Drivers that
    pin an upstream revision pass the pin here so venvs that were provisioned
    against an older pin surface as "not installed" and trigger reinstall,
    instead of silently continuing to import the stale copy
    (#28).

    `revision=None` skips the revision check — kept for callers that don't
    track revisions (pure PyPI packages).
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

def rewrite_python_imports(root: Path, mapping: Dict[str, str]) -> None:
    """Rewrite top-level import names inside every `.py` file under `root`.

    For each `old -> new` pair, replaces occurrences of `import old[.…]` and
    `from old[.…] import …` at the start of any line (allowing leading
    whitespace). Rewriting is line-anchored and word-bounded so identifiers
    that merely share a prefix with `old` (e.g. `srcutil`) are left untouched.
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
    """Parse `package_spec` as a PEP 508 requirement.

    Returns None when the spec is not a valid PEP 508 requirement — for example
    direct URLs (`"git+https://..."`) or local paths — so callers can distinguish
    "not a versioned dependency" from a parse error.
    """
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

    `repository` narrows the check to a specific PyTorch wheel channel — the
    installed local segment (`+cuXXX`) must match, so a channel switch forces
    a reinstall. `canonical_names` lists extra distribution names to accept
    as equivalent, for packages that ship the same module under several
    distribution names (e.g. `onnxruntime` / `onnxruntime-gpu`).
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

    Base version and existence are the caller's job — this function only walks
    the `Requires-Dist` entries gated by `extra == "..."` markers and verifies
    each of those dependencies is itself satisfied. Returns False if any is
    missing or if the target package's metadata cannot be read.

    An extra the installed distribution does NOT declare in `Provides-Extra`
    is treated as unsatisfied. Without that guard a typo'd extra silently
    passes — pip/uv don't error on unknown extras, so a misspelled name would
    skip the install path on first run and then be read as "already
    satisfied" on every subsequent run (#82).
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

    Matches on canonicalized distribution names rather than raw prefixes so
    `transformers` doesn't accidentally strip `transformers-foo`. Mutates
    `requirements` in place; returns None when no matching spec is present.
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

    Wheels from `.../whl/cu126/` embed `+cu126` in their version. If the caller
    routes to a different channel (e.g. cu128), reinstalling is the only way to
    swap the CUDA build — pip won't touch a same-version distribution otherwise.
    Falls through (returns True) when either side lacks a channel token, so
    non-torch packages and CPU wheels don't trigger spurious reinstalls.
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
    """Return True when `package_dir`'s `.mindor-revision` matches `revision`.

    False both when the file is missing (fresh install) and when its contents
    differ (pinned revision moved) — either way the caller should treat the
    target as needing a reinstall.
    """
    revision_path = package_dir / ".mindor-revision"

    try:
        return revision_path.read_text(encoding="utf-8").strip() == revision
    except FileNotFoundError:
        return False
    except OSError:
        return False

def _save_installed_revision(package_dir: Path, revision: str) -> None:
    """Record the installed revision inside `package_dir`.

    Callers must skip this when they have no revision to record — an empty
    file would falsely report "pinned to the empty string" on the next read.
    """
    revision_path = package_dir / ".mindor-revision"
    revision_path.write_text(revision, encoding="utf-8")

def _save_installed_revision_for_module(module_name: str, revision: str) -> None:
    """Resolve `module_name`'s installed directory and record the revision there.

    Used for pip-installed sources where the layout is set by setup.py and the
    package name may not match `_MINDOR_INSTALL_ROOT/<module_name>`. Invalidates
    the import caches first so pip's fresh install is visible to `find_spec`.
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

    Direct-URL repositories (git / archive) replace the specs entirely with
    the URL — callers that pair a direct-URL repository with a multi-item
    spec list will see the extra entries dropped. Index URLs leave the specs
    intact and surface as a ``--index-url`` option that applies to all of
    them.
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

    Prefers `submodule_search_locations` so namespace/regular packages resolve
    to the containing directory; falls back to the parent of `spec.origin` for
    single-file modules shipped by pip as a top-level `.py`. Returns None when
    neither is available (builtin / frozen / partial specs).
    """
    locations = spec.submodule_search_locations

    if locations:
        return Path(next(iter(locations)))

    if spec.origin and spec.origin not in ("built-in", "frozen"):
        return Path(spec.origin).parent

    return None
