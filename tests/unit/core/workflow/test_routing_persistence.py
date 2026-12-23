"""Routing persistence and rewind correctness.

These scenarios cover the case a real `if`/`switch`/`random-router` creates:
the router always returns a ``RoutingTarget`` on every call. The pre-fix runner
retired unselected candidates eagerly at the first router completion, which
broke four distinct situations:

1. `if`-driven loops that pass on the 2nd/3rd attempt — the pass branch is
   dropped the moment the first attempt fails.
2. Two routers sharing the same candidate — once the first router declines,
   the second router can no longer reach that candidate.
3. Downstream joins waiting on a nested unselected branch — the branch is
   never explicitly skipped and the workflow dead-locks with "No runnable
   jobs but pending jobs remain."
4. Rewind that lands on a different branch than the first run — the
   previously-unselected branch is already gone from `routing_jobs`.

We stub the DSL layer with SimpleNamespace configs and `ScriptedJob` runners,
exactly like the existing routing-scenario suite, but each router script
produces a fresh `RoutingTarget` on every (re)instantiation so repeated
routing decisions are exercised the way a live `IfJob` would make them.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable, Dict, Iterable, List, Optional, Set
from unittest.mock import MagicMock

import pytest

from mindor.core.workflow import runner as workflow_module
from mindor.core.workflow.job.base import Job, RoutingTarget
from mindor.core.workflow.runner import WorkflowRunner


@pytest.fixture
def anyio_backend():
    return "asyncio"


def make_cfg(
    job_id: str,
    depends_on: Optional[List[Any]] = None,
    routes: Optional[Iterable[str]] = None,
    max_run_count: int = 25,
) -> SimpleNamespace:
    depends_on = depends_on or []
    routes_set: Set[str] = set(routes or [])

    return SimpleNamespace(
        id=job_id,
        depends_on=depends_on,
        max_run_count=max_run_count,
        type=SimpleNamespace(value="mock"),
        retry=None,
        on_error=None,
        get_routing_jobs=lambda: set(routes_set),
    )


class ScriptedJob(Job):
    """A Job whose `_run()` returns pre-scripted outputs on each successive call.

    Unlike the "replace on rewind" pattern in older tests, each instance can
    be driven by a factory that produces outputs on demand — so a router that
    always routes stays a router after rewind without needing a special script.
    """

    def __init__(self, id: str, produce: Callable[[int], Any], trace: List[str]):
        self.id = id
        self.config = None
        self.global_configs = None
        self._produce = produce
        self._trace = trace
        self._call_index = 0

    async def _run(self, context, run_id, default_input, is_terminal) -> Any:
        output = self._produce(self._call_index)
        self._trace.append(self.id)
        self._call_index += 1
        return output


def make_context() -> MagicMock:
    context = MagicMock()
    context.task_id = "test-task"
    context.input = {}
    context.context = {}
    context.job_run_ids = {}
    context.sources = {"jobs": {}}
    context.complete_job = MagicMock(
        side_effect=lambda job_id, output: context.sources["jobs"].__setitem__(job_id, {"output": output})
    )

    async def _noop_notify(*args, **kwargs):
        return None

    async def _noop_render(value, skip_decode=False):
        return value

    context.job_event_notifier = MagicMock()
    context.job_event_notifier.notify = _noop_notify
    context.render_variable = _noop_render
    return context


def make_runner(cfg: Dict[str, SimpleNamespace]) -> WorkflowRunner:
    runner = WorkflowRunner.__new__(WorkflowRunner)
    runner.id = "wf"
    runner.jobs = cfg
    runner.output = None
    runner.global_configs = None
    return runner


def install_factories(
    monkeypatch,
    factories: Dict[str, Callable[[int], Any]],
    trace: List[str],
) -> Dict[str, int]:
    """Install a `create_job` that spins up a fresh ScriptedJob per instance.

    Each factory is a function `(call_index: int) -> output`. The call_index
    is PER-INSTANCE: when rewind recreates the job, its instance count is
    looked up in `instance_counts` and the global call history is the trace.
    """
    instance_counts: Dict[str, int] = {}

    def _fake_create_job(job_id: str, config: SimpleNamespace, global_configs: Any) -> Job:
        if job_id not in factories:
            raise AssertionError(f"create_job called for unregistered job '{job_id}'")
        instance_counts[job_id] = instance_counts.get(job_id, 0) + 1
        job = ScriptedJob(job_id, factories[job_id], trace)
        job.config = config
        return job

    monkeypatch.setattr(workflow_module, "create_job", _fake_create_job)
    return instance_counts


async def run_workflow(
    monkeypatch,
    cfg: Dict[str, SimpleNamespace],
    factories: Dict[str, Callable[[int], Any]],
) -> tuple[Any, List[str]]:
    trace: List[str] = []
    install_factories(monkeypatch, factories, trace)

    routing_ids: Set[str] = {
        target_id for job in cfg.values() for target_id in job.get_routing_jobs()
    }
    pending = {
        job_id: workflow_module.create_job(job_id, c, None)
        for job_id, c in cfg.items()
        if job_id not in routing_ids
    }
    routing = {
        job_id: workflow_module.create_job(job_id, c, None)
        for job_id, c in cfg.items()
        if job_id in routing_ids
    }

    runner = make_runner(cfg)
    output = await runner._run_jobs(make_context(), pending, routing)
    return output, trace


# --------------------------------------------------------------------------- #
# Scenario A — `if` loop passes on each of the first three attempts.
# --------------------------------------------------------------------------- #


class TestIfLoopPassesByAttempt:
    """Mirrors the user's `repro.yml`: counter loops via a gate `if` job,
    and on the Nth attempt the gate takes the pass branch."""

    @staticmethod
    def _cfg(pass_after: int) -> Dict[str, SimpleNamespace]:
        return {
            "start": make_cfg("start", routes=["make"]),
            "make":  make_cfg("make"),
            "gate":  make_cfg("gate", depends_on=["make"], routes=["done", "make"]),
            "done":  make_cfg("done"),
        }

    @staticmethod
    def _factories(pass_after: int) -> Dict[str, Callable[[int], Any]]:
        # make: emits an increasing counter — one per execution.
        def make_out(idx: int) -> int:
            return idx + 1  # we care about identity only; pick stable monotone value

        # gate: real IfJob always returns a RoutingTarget. Pre-fix tests used
        # scripts that only routed on the first call; here each run routes.
        # We pass on the Nth gate call, loop on earlier ones.
        def gate_out(idx: int) -> RoutingTarget:
            # idx is per-instance; after rewind the gate is a FRESH instance
            # whose idx resets to 0. So we track globally via a closure.
            raise NotImplementedError

        raise NotImplementedError

    @pytest.mark.anyio
    async def test_passes_on_first_attempt(self, monkeypatch):
        cfg = {
            "start": make_cfg("start", routes=["make"]),
            "make":  make_cfg("make"),
            "gate":  make_cfg("gate", depends_on=["make"], routes=["done", "make"]),
            "done":  make_cfg("done"),
        }
        gate_calls = {"n": 0}

        def gate_out(idx: int) -> RoutingTarget:
            gate_calls["n"] += 1
            # 1st attempt: pass immediately.
            return RoutingTarget("done")

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "start": lambda _: RoutingTarget("make"),
                "make":  lambda _: "made",
                "gate":  gate_out,
                "done":  lambda _: "finished",
            },
        )
        assert output == "finished"
        assert trace.count("make") == 1
        assert trace.count("done") == 1

    @pytest.mark.anyio
    async def test_passes_on_second_attempt(self, monkeypatch):
        cfg = {
            "start": make_cfg("start", routes=["make"]),
            "make":  make_cfg("make"),
            "gate":  make_cfg("gate", depends_on=["make"], routes=["done", "make"]),
            "done":  make_cfg("done"),
        }
        gate_calls = {"n": 0}

        def gate_out(idx: int) -> RoutingTarget:
            gate_calls["n"] += 1
            if gate_calls["n"] < 2:
                return RoutingTarget("make")
            return RoutingTarget("done")

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "start": lambda _: RoutingTarget("make"),
                "make":  lambda _: "made",
                "gate":  gate_out,
                "done":  lambda _: "finished",
            },
        )
        assert output == "finished"
        assert trace.count("make") == 2
        assert trace.count("gate") == 2
        assert trace.count("done") == 1
        # `done` runs only on the final gate pass — exactly once.
        assert trace[-1] == "done"

    @pytest.mark.anyio
    async def test_passes_on_third_attempt(self, monkeypatch):
        cfg = {
            "start": make_cfg("start", routes=["make"]),
            "make":  make_cfg("make"),
            "gate":  make_cfg("gate", depends_on=["make"], routes=["done", "make"]),
            "done":  make_cfg("done"),
        }
        gate_calls = {"n": 0}

        def gate_out(idx: int) -> RoutingTarget:
            gate_calls["n"] += 1
            if gate_calls["n"] < 3:
                return RoutingTarget("make")
            return RoutingTarget("done")

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "start": lambda _: RoutingTarget("make"),
                "make":  lambda _: "made",
                "gate":  gate_out,
                "done":  lambda _: "finished",
            },
        )
        assert output == "finished"
        assert trace.count("make") == 3
        assert trace.count("gate") == 3
        assert trace.count("done") == 1
        assert trace[-1] == "done"


# --------------------------------------------------------------------------- #
# Scenario B — Downstream job joins on the pass branch after a loop.
# --------------------------------------------------------------------------- #


class TestDownstreamAfterLoopPass:
    """A job whose `depends_on` is the pass branch must run once the gate
    finally picks that branch, no matter how many times the loop iterated."""

    @pytest.mark.anyio
    async def test_downstream_runs_after_loop_completes(self, monkeypatch):
        cfg = {
            "start": make_cfg("start", routes=["make"]),
            "make":  make_cfg("make"),
            "gate":  make_cfg("gate", depends_on=["make"], routes=["done", "make"]),
            "done":  make_cfg("done"),
            "tail":  make_cfg("tail", depends_on=["done"]),
        }
        gate_calls = {"n": 0}

        def gate_out(idx: int) -> RoutingTarget:
            gate_calls["n"] += 1
            if gate_calls["n"] < 3:
                return RoutingTarget("make")
            return RoutingTarget("done")

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "start": lambda _: RoutingTarget("make"),
                "make":  lambda _: "made",
                "gate":  gate_out,
                "done":  lambda _: "finished",
                "tail":  lambda _: "tail-done",
            },
        )
        assert output == "tail-done"
        assert trace[-2:] == ["done", "tail"]


# --------------------------------------------------------------------------- #
# Scenario C — Two routers share a candidate. Earlier router declines,
# later router picks it.
# --------------------------------------------------------------------------- #


class TestSharedCandidate:
    @pytest.mark.anyio
    async def test_second_router_picks_shared_candidate(self, monkeypatch):
        # a_router routes=[X, S]  — picks X.
        # b_router routes=[S, Z]  — picks S (shared target). Runs sequentially after a_router.
        cfg = {
            "a_router": make_cfg("a_router", routes=["X", "S"]),
            "b_router": make_cfg("b_router", depends_on=["a_router"], routes=["S", "Z"]),
            "X":        make_cfg("X"),
            "S":        make_cfg("S"),
            "Z":        make_cfg("Z"),
        }

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "a_router": lambda _: RoutingTarget("X"),
                "b_router": lambda _: RoutingTarget("S"),
                "X":        lambda _: "x-out",
                "S":        lambda _: "s-out",
                "Z":        lambda _: "z-out",
            },
        )
        # X is terminal (nobody depends on X); S is terminal too. The merge
        # yields one of their outputs. We assert both branches actually ran.
        assert "X" in trace and "S" in trace
        assert "Z" not in trace


# --------------------------------------------------------------------------- #
# Scenario D — Rewind lands on a different branch than the first run.
# --------------------------------------------------------------------------- #


class TestRewindPicksDifferentBranch:
    @pytest.mark.anyio
    async def test_rewound_router_picks_other_branch(self, monkeypatch):
        # entry (no deps) kicks `router`. router routes=[A, B]. tail joins on
        # OR[A, B] and routes back to router once before routing to stop.
        # First router run picks A; the rewind forces B. We expect B to run
        # after rewind and stop to produce the final output.
        cfg = {
            "entry":  make_cfg("entry", routes=["router"]),
            "router": make_cfg("router", routes=["A", "B"]),
            "A":      make_cfg("A"),
            "B":      make_cfg("B"),
            "tail":   make_cfg("tail", depends_on=[["A", "B"]], routes=["router", "stop"]),
            "stop":   make_cfg("stop"),
        }
        router_calls = {"n": 0}
        tail_calls = {"n": 0}

        def router_out(idx: int) -> RoutingTarget:
            router_calls["n"] += 1
            return RoutingTarget("A" if router_calls["n"] == 1 else "B")

        def tail_out(idx: int) -> RoutingTarget:
            tail_calls["n"] += 1
            if tail_calls["n"] == 1:
                return RoutingTarget("router")
            return RoutingTarget("stop")

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "entry":  lambda _: RoutingTarget("router"),
                "router": router_out,
                "A":      lambda _: "a-out",
                "B":      lambda _: "b-out",
                "tail":   tail_out,
                "stop":   lambda _: "stop-out",
            },
        )
        assert output == "stop-out"
        # Both A and B eventually ran (A on the first router, B on the rewind).
        assert "A" in trace
        assert "B" in trace
        # The first run chose A, so A appears before B in execution order.
        assert trace.index("A") < trace.index("B")


# --------------------------------------------------------------------------- #
# Scenario E — Nested routers; a join waits for the unselected inner branch.
# Previously, this dead-locked because the inner branch was never skipped.
# --------------------------------------------------------------------------- #


class TestNestedUnselectedJoin:
    @pytest.mark.anyio
    async def test_join_on_unselected_inner_branch_does_not_deadlock(self, monkeypatch):
        # outer routes=[inner, leaf_t]. inner routes=[leaf_a, leaf_b].
        # outer picks leaf_t. inner is never selected → inner should be
        # skipped. join depends_on=[leaf_a] (an inner target) must therefore
        # also be skip-propagated, not block the workflow.
        cfg = {
            "outer":  make_cfg("outer", routes=["inner", "leaf_t"]),
            "inner":  make_cfg("inner", routes=["leaf_a", "leaf_b"]),
            "leaf_t": make_cfg("leaf_t"),
            "leaf_a": make_cfg("leaf_a"),
            "leaf_b": make_cfg("leaf_b"),
            "join":   make_cfg("join", depends_on=["leaf_a"]),
        }

        output, trace = await run_workflow(
            monkeypatch,
            cfg,
            {
                "outer":  lambda _: RoutingTarget("leaf_t"),
                "inner":  lambda _: RoutingTarget("leaf_a"),
                "leaf_t": lambda _: "t",
                "leaf_a": lambda _: "a",
                "leaf_b": lambda _: "b",
                "join":   lambda _: "joined",
            },
        )
        assert output == "t"
        assert "inner" not in trace
        assert "leaf_a" not in trace
        assert "leaf_b" not in trace
        assert "join" not in trace


# --------------------------------------------------------------------------- #
# Scenario F — Gate loops forever; max_run_count must trip.
# --------------------------------------------------------------------------- #


class TestMaxRunCountOnInfiniteLoop:
    @pytest.mark.anyio
    async def test_infinite_fail_exceeds_max_run_count(self, monkeypatch):
        cfg = {
            "start": make_cfg("start", routes=["make"]),
            "make":  make_cfg("make", max_run_count=3),
            "gate":  make_cfg("gate", depends_on=["make"], routes=["done", "make"], max_run_count=10),
            "done":  make_cfg("done"),
        }

        def gate_out(idx: int) -> RoutingTarget:
            return RoutingTarget("make")

        with pytest.raises(RuntimeError, match="max_run_count"):
            await run_workflow(
                monkeypatch,
                cfg,
                {
                    "start": lambda _: RoutingTarget("make"),
                    "make":  lambda _: "made",
                    "gate":  gate_out,
                    "done":  lambda _: "finished",
                },
            )


# --------------------------------------------------------------------------- #
# Scenario G — Router targets a non-existent job id → RuntimeError.
# --------------------------------------------------------------------------- #


class TestUnknownRoutingTarget:
    @pytest.mark.anyio
    async def test_unknown_target_raises(self, monkeypatch):
        cfg = {
            # `otherwise`-style routers can render a target string at runtime,
            # so the schema-level validator cannot always catch the typo.
            "start": make_cfg("start", routes=["real"]),
            "real":  make_cfg("real"),
        }

        def start_out(idx: int) -> RoutingTarget:
            return RoutingTarget("ghost")  # not in cfg

        with pytest.raises(RuntimeError, match="ghost"):
            await run_workflow(
                monkeypatch,
                cfg,
                {
                    "start": start_out,
                    "real":  lambda _: "r",
                },
            )
