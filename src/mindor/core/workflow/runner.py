from typing import Optional, Dict, List, Set, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.workflow import JobConfig
from mindor.core.component import ComponentGlobalConfigs
from mindor.core.component.streaming import ComponentOutputStreamEncodingIterator
from mindor.core.foundation.streaming.cleanup import cleanup_dangling_streams
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamEncodingIterator
from mindor.core.utils.time import TimeTracker
from mindor.core.logger import logging
from mindor.core.tracer import tracing
from .context import WorkflowContext
from .interrupt import InterruptPoint
from .job import Job, RoutingTarget, create_job
from .job.impl.common import CompositeJob
from .job.streaming import JobOutputStreamIterator, JobOutputStreamEncodingIterator, StreamTerminatedEvent
from .job.context import JobContext
import asyncio

class WorkflowRunner:
    def __init__(
        self,
        id: str,
        jobs: List[JobConfig],
        output: Optional[Any],
        global_configs: ComponentGlobalConfigs,
    ):
        self.id: str = id
        self.jobs: Dict[str, JobConfig] = { job.id: job for job in jobs }
        self.output: Optional[Any] = output
        self.global_configs: ComponentGlobalConfigs = global_configs

    async def run(self, context: WorkflowContext) -> Any:
        routing_job_ids: Set[str] = { job_id for job in self.jobs.values() for job_id in job.get_routing_jobs() }
        routing_jobs: Dict[str, Job] = { job_id: create_job(job_id, self.jobs[job_id], self.global_configs) for job_id in routing_job_ids }
        pending_jobs: Dict[str, Job] = { job_id: create_job(job_id, job, self.global_configs) for job_id, job in self.jobs.items() if job_id not in routing_job_ids }

        workflow_time_tracker = TimeTracker()

        tracing.on_workflow_start(context.task_id, self.id, context.input, context.context.get("session_id"), context.context.get("metadata"))
        logging.info("[task-%s] Workflow '%s' started.", context.task_id, self.id)

        try:
            output = await self._run_jobs(context, pending_jobs, routing_jobs)

            if self.output is not None:
                output = await context.render_variable(self.output)

            if isinstance(output, (StreamIterator, AsyncIterator)):
                async def _on_terminated(event: StreamTerminatedEvent, error: Optional[str]) -> None:
                    elapsed = workflow_time_tracker.elapsed()

                    if event == "completed":
                        tracing.on_workflow_end(context.task_id, self.id, None, elapsed)
                        logging.info("[task-%s] Workflow '%s' completed in %.2f seconds.", context.task_id, self.id, elapsed)
                    elif event == "cancelled":
                        logging.info("[task-%s] Workflow '%s' cancelled after %.2f seconds.", context.task_id, self.id, elapsed)
                    else:
                        tracing.on_workflow_error(context.task_id, self.id, error, elapsed)
                        logging.error("[task-%s] Workflow '%s' failed after %.2f seconds: %s", context.task_id, self.id, elapsed, error)

                    await context.clear_sources(completed=bool(event == "completed"))

                if isinstance(output, (StreamEncodingIterator, JobOutputStreamEncodingIterator)):
                    output = JobOutputStreamEncodingIterator(output, _on_terminated)
                else:
                    output = JobOutputStreamIterator(output, _on_terminated)
            else:
                elapsed = workflow_time_tracker.elapsed()

                tracing.on_workflow_end(context.task_id, self.id, output, elapsed)
                logging.info("[task-%s] Workflow '%s' completed in %.2f seconds.", context.task_id, self.id, elapsed)

                await context.clear_sources()

            return output
        except asyncio.CancelledError:
            elapsed = workflow_time_tracker.elapsed()

            logging.info("[task-%s] Workflow '%s' cancelled after %.2f seconds.", context.task_id, self.id, elapsed)

            await context.clear_sources(completed=False)

            raise
        except Exception as e:
            elapsed = workflow_time_tracker.elapsed()

            tracing.on_workflow_error(context.task_id, self.id, e, elapsed)
            logging.exception("[task-%s] Workflow '%s' failed after %.2f seconds: %s", context.task_id, self.id, elapsed, e)

            await context.clear_sources(completed=False)

            raise

    async def _run_jobs(
        self,
        context: WorkflowContext,
        pending_jobs: Dict[str, Job],
        routing_jobs: Dict[str, Job],
    ) -> Any:
        routing_target_ids: Set[str] = { target_id for job in self.jobs.values() for target_id in job.get_routing_jobs() }
        running_job_ids: Set[str] = set()
        completed_job_ids: Set[str] = set()
        skipped_job_ids: Set[str] = set()
        scheduled_job_tasks: Dict[str, asyncio.Task] = {}
        job_time_trackers: Dict[str, TimeTracker] = {}
        job_run_counts: Dict[str, int] = {}
        output: Any = None

        # Quiescence detection: points currently parked on their future, keyed
        # by point id so parallel points on the same Job (e.g. for-each inline
        # iterations) are tracked independently. When every running Job has at
        # least one parked point, the Runner tells the handler to flush.
        interrupted_jobs: Dict[str, str] = {}
        quiescence_event = asyncio.Event()

        def _on_job_interrupted(point: InterruptPoint) -> None:
            interrupted_jobs[point.id] = point.job_id
            quiescence_event.set()

        def _on_interrupt_resolved(point: InterruptPoint) -> None:
            interrupted_jobs.pop(point.id, None)

        context.interrupt_handler.set_on_job_interrupted(_on_job_interrupted)
        context.interrupt_handler.set_on_interrupt_resolved(_on_interrupt_resolved)

        try:
            while pending_jobs:
                # Propagate skip to pending jobs with dead deps and to routing
                # candidates whose potential sources have all been resolved.
                # Fixed-point loop because each skip can cascade to the next.
                while True:
                    skippable_jobs = [ job for job in pending_jobs.values() if self._is_skippable_job(job, completed_job_ids, skipped_job_ids) ]
                    reachable_routing_job_ids = self._get_reachable_routing_job_ids(pending_jobs, running_job_ids, routing_jobs)
                    skippable_routing_job_ids = [ job_id for job_id in list(routing_jobs.keys()) if job_id not in reachable_routing_job_ids ]

                    if not skippable_jobs and not skippable_routing_job_ids:
                        break

                    for job in skippable_jobs:
                        skipped_job_ids.add(job.id)
                        del pending_jobs[job.id]

                        logging.debug("[task-%s] Job '%s:%s' skipped: no reachable dependencies.", context.task_id, job.id, self.id)

                    for job_id in skippable_routing_job_ids:
                        skipped_job_ids.add(job_id)
                        del routing_jobs[job_id]

                        logging.debug("[task-%s] Routing target '%s:%s' skipped: no live routing source.", context.task_id, job_id, self.id)

                if not pending_jobs:
                    break

                runnable_jobs = [ job for job in pending_jobs.values() if self._is_runnable_job(job, running_job_ids, completed_job_ids, skipped_job_ids) ]

                for job in runnable_jobs:
                    if job.id not in scheduled_job_tasks:
                        job_time_trackers[job.id] = TimeTracker()
                        context.job_run_ids[job.id] = []

                        try:
                            scheduled_job_tasks[job.id] = self._schedule_job(job, context, job_run_counts)
                        except Exception as e:
                            await context.job_event_notifier.notify(
                                "failed",
                                job.id,
                                self.jobs[job.id].type.value,
                                context=context,
                                error=str(e)
                            )

                            raise

                        running_job_ids.add(job.id)

                if not scheduled_job_tasks:
                    raise RuntimeError("No runnable jobs but pending jobs remain.")

                quiescence_waiter = asyncio.create_task(quiescence_event.wait())

                try:
                    done, _ = await asyncio.wait(
                        [ *scheduled_job_tasks.values(), quiescence_waiter ],
                        return_when=asyncio.FIRST_COMPLETED,
                    )

                    if quiescence_waiter in done:
                        quiescence_event.clear()
                        completed_job_tasks = { t for t in done if t is not quiescence_waiter }

                        # Flush when every running Job is parked at an interrupt
                        # AND no Job completed in this wake (completed Jobs may
                        # unblock dependents that would then schedule more work).
                        if not completed_job_tasks and self._running_jobs_quiesced(running_job_ids, set(interrupted_jobs.values()), pending_jobs):
                            await context.interrupt_handler.flush()

                            continue
                    else:
                        completed_job_tasks = done
                        quiescence_waiter.cancel()
                except BaseException:
                    quiescence_waiter.cancel()

                    raise

                for completed_job_task in completed_job_tasks:
                    completed_job_id = next(job_id for job_id, job_task in scheduled_job_tasks.items() if job_task == completed_job_task)
                    is_job_completed = True

                    # From here on this loop reports the job's outcome, so it must
                    # not be picked up again by `_cancel_running_jobs`.
                    del scheduled_job_tasks[completed_job_id]

                    try:
                        completed_job_output = await completed_job_task
                    except Exception as e:
                        job_elapsed = job_time_trackers[completed_job_id].elapsed()

                        await context.job_event_notifier.notify(
                            "failed",
                            completed_job_id,
                            self.jobs[completed_job_id].type.value,
                            context=context,
                            elapsed=job_elapsed,
                            error=str(e)
                        )

                        raise

                    if isinstance(completed_job_output, RoutingTarget):
                        next_job_id = completed_job_output.job_id
                        job_elapsed = job_time_trackers[completed_job_id].elapsed()

                        if next_job_id is not None and next_job_id not in self.jobs:
                            raise RuntimeError(f"Job '{completed_job_id}' routed to unknown target '{next_job_id}'.")

                        # Rewind the chosen target if it has already finished.
                        # Pull in everything downstream of it via depends_on
                        # and routing so the fresh routing decision can take
                        # effect; peer rewound routing targets go back to
                        # routing_jobs to await a new selection.
                        if next_job_id in completed_job_ids or next_job_id in skipped_job_ids:
                            rewind_job_ids = self._get_dependent_job_ids(next_job_id, completed_job_ids | skipped_job_ids | { completed_job_id })

                            for rewind_job_id in rewind_job_ids:
                                completed_job_ids.discard(rewind_job_id)
                                skipped_job_ids.discard(rewind_job_id)
                                context.sources["jobs"].pop(rewind_job_id, None)
                                job_time_trackers.pop(rewind_job_id, None)

                                new_job = create_job(rewind_job_id, self.jobs[rewind_job_id], self.global_configs)

                                if rewind_job_id != next_job_id and rewind_job_id in routing_target_ids:
                                    routing_jobs[rewind_job_id] = new_job
                                    pending_jobs.pop(rewind_job_id, None)
                                else:
                                    pending_jobs[rewind_job_id] = new_job
                                    routing_jobs.pop(rewind_job_id, None)

                            if completed_job_id in rewind_job_ids:
                                is_job_completed = False

                        if next_job_id in routing_jobs:
                            await context.job_event_notifier.notify(
                                "routed",
                                completed_job_id,
                                self.jobs[completed_job_id].type.value,
                                context=context,
                                elapsed=job_elapsed,
                                next_job_id=next_job_id
                            )

                            logging.info("[task-%s] Routing to job '%s' from job '%s'.", context.task_id, next_job_id, completed_job_id)

                            pending_jobs[next_job_id] = routing_jobs.pop(next_job_id)

                            job_time_trackers[next_job_id] = TimeTracker()
                            context.job_run_ids[next_job_id] = []

                            try:
                                next_job = pending_jobs[next_job_id]
                                scheduled_job_tasks[next_job_id] = self._schedule_job(next_job, context, job_run_counts)
                            except Exception as e:
                                await context.job_event_notifier.notify(
                                    "failed",
                                    next_job_id,
                                    self.jobs[next_job_id].type.value,
                                    context=context,
                                    error=str(e)
                                )

                                raise

                            running_job_ids.add(next_job_id)
                        elif next_job_id is None:
                            await context.job_event_notifier.notify(
                                "completed",
                                completed_job_id,
                                self.jobs[completed_job_id].type.value,
                                context=context,
                                elapsed=job_elapsed,
                                output=None
                            )

                            logging.info("[task-%s] Job '%s:%s' completed without routing.", context.task_id, completed_job_id, self.id)
                        elif next_job_id in pending_jobs or next_job_id in running_job_ids:
                            # Rewound into pending (or already in flight);
                            # the main loop will schedule it on next pass.
                            await context.job_event_notifier.notify(
                                "routed",
                                completed_job_id,
                                self.jobs[completed_job_id].type.value,
                                context=context,
                                elapsed=job_elapsed,
                                next_job_id=next_job_id
                            )

                            logging.info("[task-%s] Routing to job '%s' from job '%s'.", context.task_id, next_job_id, completed_job_id)
                        else:
                            raise RuntimeError(
                                f"Job '{completed_job_id}' routed to '{next_job_id}', "
                                f"but '{next_job_id}' is not pending, running, or a live routing candidate."
                            )
                    else:
                        if isinstance(completed_job_output, (StreamIterator, AsyncIterator)):
                            job_time_tracker = job_time_trackers[completed_job_id]
                            job_id = completed_job_id
                            job_type = self.jobs[completed_job_id].type.value
                            job_context = pending_jobs[completed_job_id].context

                            async def _on_terminated(event: StreamTerminatedEvent, error: Optional[str], job_id=job_id, job_type=job_type, job_time_tracker=job_time_tracker, job_context=job_context) -> None:
                                job_elapsed = job_time_tracker.elapsed()

                                await context.job_event_notifier.notify(
                                    event,
                                    job_id,
                                    job_type,
                                    context=context,
                                    elapsed=job_elapsed,
                                    error=error
                                )

                                if event == "completed":
                                    tracing.on_job_end(context.task_id, job_id, self.id, None, job_elapsed)
                                    logging.info("[task-%s] Job '%s:%s' completed in %.2f seconds.", context.task_id, job_id, self.id, job_elapsed)
                                else:
                                    logging.info("[task-%s] Job '%s:%s' %s after %.2f seconds.", context.task_id, job_id, self.id, event, job_elapsed)

                                await job_context.clear_sources()

                            if isinstance(completed_job_output, (StreamEncodingIterator, ComponentOutputStreamEncodingIterator)):
                                completed_job_output = JobOutputStreamEncodingIterator(completed_job_output, _on_terminated)
                            else:
                                completed_job_output = JobOutputStreamIterator(completed_job_output, _on_terminated)

                        context.complete_job(completed_job_id, completed_job_output)

                        if not isinstance(completed_job_output, JobOutputStreamIterator):
                            job_elapsed = job_time_trackers[completed_job_id].elapsed()

                            await context.job_event_notifier.notify(
                                "completed",
                                completed_job_id,
                                self.jobs[completed_job_id].type.value,
                                context=context,
                                elapsed=job_elapsed,
                                output=completed_job_output
                            )

                            tracing.on_job_end(context.task_id, completed_job_id, self.id, completed_job_output, job_elapsed)
                            logging.info("[task-%s] Job '%s:%s' completed in %.2f seconds.", context.task_id, completed_job_id, self.id, job_elapsed)
                            logging.debug("[task-%s] Job '%s:%s' output: %s", context.task_id, completed_job_id, self.id, completed_job_output)

                        if self._is_terminal_job(completed_job_id):
                            if isinstance(output, dict) and isinstance(completed_job_output, dict):
                                output = { **output, **completed_job_output }
                            else:
                                output = completed_job_output

                    running_job_ids.remove(completed_job_id)

                    if is_job_completed:
                        # on_error.to routed away: the source produced no usable
                        # output. Treat it as skipped so OR-joins wait for the
                        # fallback and `depends_on: [source]` skip-propagates.
                        if isinstance(completed_job_output, RoutingTarget) and completed_job_output.is_error_route:
                            skipped_job_ids.add(completed_job_id)
                        else:
                            completed_job_ids.add(completed_job_id)
                        del pending_jobs[completed_job_id]
        except (Exception, asyncio.CancelledError):
            await self._cancel_running_jobs(context, scheduled_job_tasks, job_time_trackers)

            raise
        finally:
            context.interrupt_handler.set_on_job_interrupted(None)
            context.interrupt_handler.set_on_interrupt_resolved(None)

        return output

    def _schedule_job(
        self,
        job: Job,
        context: WorkflowContext,
        run_counts: Dict[str, int],
    ) -> asyncio.Task:
        """Enforce max_run_count and create the asyncio.Task running `job`.

        Mutates `counts[job.id]` and raises RuntimeError if the limit is exceeded.
        Kept as a discrete method so both scheduling sites in `_run_jobs`
        (initial dispatch + routing rewind) share one source of truth.
        """
        run_counts[job.id] = run_counts.get(job.id, 0) + 1

        if run_counts[job.id] > job.config.max_run_count:
            raise RuntimeError(f"Job '{job.id}' has reached its max_run_count ({job.config.max_run_count}).")

        async def on_job_start(input: Any, job_id: str = job.id) -> None:
            await context.job_event_notifier.notify(
                "started",
                job_id,
                self.jobs[job_id].type.value,
                context=context,
                input=input
            )

            tracing.on_job_start(context.task_id, job_id, self.id, input)
            logging.info("[task-%s] Job '%s:%s' started.", context.task_id, job_id, self.id)
            logging.debug("[task-%s] Job '%s:%s' input: %s", context.task_id, job_id, self.id, input)

        job.context = JobContext(context, job.id, is_terminal=self._is_terminal_job(job.id))

        async def _run_job() -> Any:
            try:
                output = await job.run(job.context, on_start=on_job_start)
            except BaseException:
                await job.context.clear_sources()
                raise

            if isinstance(output, (StreamIterator, AsyncIterator)):
                # Streaming output's generator may still reference the job
                # context's sources through the renderer; defer cleanup to
                # stream termination via the wrapper installed in _run_jobs.
                return output

            await job.context.clear_sources()

            return output

        return asyncio.create_task(_run_job())

    async def _cancel_running_jobs(
        self,
        context: WorkflowContext,
        scheduled_job_tasks: Dict[str, asyncio.Task],
        job_time_trackers: Dict[str, TimeTracker],
    ) -> None:
        """Cancel and await every job left in flight when the workflow aborts.

        Without this, siblings of a failed job would keep running detached from the
        workflow, producing side effects after the task was already reported failed.
        Jobs that had finished before the abort but were not processed yet report
        their actual outcome rather than "cancelled".
        """
        finished_job_ids = { job_id for job_id, job_task in scheduled_job_tasks.items() if job_task.done() }

        for job_task in scheduled_job_tasks.values():
            if not job_task.done():
                job_task.cancel()

        results = await asyncio.gather(*scheduled_job_tasks.values(), return_exceptions=True)

        for job_id, result in zip(scheduled_job_tasks, results):
            job_elapsed = job_time_trackers[job_id].elapsed()
            event, output, error = "cancelled", None, None

            if job_id in finished_job_ids:
                if isinstance(result, Exception):
                    event, error = "failed", str(result)
                elif not isinstance(result, (BaseException, RoutingTarget, StreamIterator, AsyncIterator)):
                    event, output = "completed", result

            await context.job_event_notifier.notify(
                event,
                job_id,
                self.jobs[job_id].type.value,
                context=context,
                elapsed=job_elapsed,
                output=output,
                error=error,
            )

            logging.info("[task-%s] Job '%s:%s' %s after %.2f seconds.", context.task_id, job_id, self.id, event, job_elapsed)

            # Never registered as a workflow source, so the context sweep can't reach it.
            await cleanup_dangling_streams(result)

    def _running_jobs_quiesced(
        self,
        running_job_ids: Set[str],
        interrupted_job_ids: Set[str],
        pending_jobs: Dict[str, Job],
    ) -> bool:
        for job_id in running_job_ids:
            if job_id in interrupted_job_ids:
                continue

            job = pending_jobs.get(job_id)

            if isinstance(job, CompositeJob) and any(job.contains_inline_job(job_id) for job_id in interrupted_job_ids):
                continue

            return False

        return True

    def _is_runnable_job(
        self,
        job: Job,
        running_job_ids: Set[str],
        completed_job_ids: Set[str],
        skipped_job_ids: Set[str],
    ) -> bool:
        if job.id in running_job_ids:
            return False

        for item in job.config.depends_on:
            if isinstance(item, list):
                # OR-group: wait until every member has resolved and at least
                # one actually completed. If a member is still pending/running,
                # fire too early and the completed sibling's output is missing.
                if not all(job_id in completed_job_ids or job_id in skipped_job_ids for job_id in item):
                    return False

                if not any(job_id in completed_job_ids for job_id in item):
                    return False
            else:
                if item not in completed_job_ids and item not in skipped_job_ids:
                    return False

        return True

    def _is_skippable_job(
        self,
        job: Job,
        completed_job_ids: Set[str],
        skipped_job_ids: Set[str],
    ) -> bool:
        if not job.config.depends_on:
            return False

        for item in job.config.depends_on:
            if isinstance(item, list):
                if any(job_id in completed_job_ids for job_id in item):
                    return False

                if not all(job_id in skipped_job_ids for job_id in item):
                    return False
            else:
                if item in completed_job_ids:
                    return False

                if item not in skipped_job_ids:
                    return False

        return True

    def _is_terminal_job(self, job_id: str) -> bool:
        for other_id, other_job in self.jobs.items():
            if other_id == job_id:
                continue

            if job_id in self._flatten_job_depends_on(other_job):
                return False

        return True

    def _get_reachable_routing_job_ids(
        self,
        pending_jobs: Dict[str, Job],
        running_job_ids: Set[str],
        routing_jobs: Dict[str, Job],
    ) -> Set[str]:
        reachable: Set[str] = set()
        frontier: List[str] = [ *pending_jobs.keys(), *running_job_ids ]

        while frontier:
            job_id = frontier.pop()

            for target_id in self.jobs[job_id].get_routing_jobs():
                if target_id in routing_jobs and target_id not in reachable:
                    reachable.add(target_id)
                    frontier.append(target_id)

        return reachable

    def _get_dependent_job_ids(self, root_job_id: str, candidate_job_ids: Set[str]) -> Set[str]:
        dependents: Set[str] = set()

        def _visit(job_id: str) -> None:
            if job_id in dependents or job_id not in candidate_job_ids:
                return

            dependents.add(job_id)

            for other_id, other_job in self.jobs.items():
                if job_id in self._flatten_job_depends_on(other_job):
                    _visit(other_id)

            # Routing-downstream: a rewound router must also reset the branch
            # it previously chose so a new routing decision can pick differently.
            for target_id in self.jobs[job_id].get_routing_jobs():
                _visit(target_id)

        _visit(root_job_id)

        return dependents

    def _flatten_job_depends_on(self, job: JobConfig) -> List[str]:
        return [ job_id for item in job.depends_on for job_id in (item if isinstance(item, list) else [ item ]) ]
