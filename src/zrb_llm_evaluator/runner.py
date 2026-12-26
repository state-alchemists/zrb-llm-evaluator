"""Async experiment runner with subprocess orchestration."""

# SPEC: .sdlc/specs/experiment-runner/spec.md
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-001, EXPERIMENT-RUNNER:REQ-002, EXPERIMENT-RUNNER:REQ-003,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-004, EXPERIMENT-RUNNER:REQ-005, EXPERIMENT-RUNNER:REQ-006,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-007, EXPERIMENT-RUNNER:REQ-008,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-009, EXPERIMENT-RUNNER:REQ-010, EXPERIMENT-RUNNER:REQ-011,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-012, EXPERIMENT-RUNNER:REQ-016, EXPERIMENT-RUNNER:REQ-017,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-018, EXPERIMENT-RUNNER:REQ-019,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-020, EXPERIMENT-RUNNER:REQ-021, EXPERIMENT-RUNNER:REQ-022,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-023, EXPERIMENT-RUNNER:REQ-024,
# IMPLEMENTS: EXPERIMENT-RUNNER:NFR-001, EXPERIMENT-RUNNER:NFR-002, RULE-005, RULE-012
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-030, EXPERIMENT-RUNNER:REQ-031
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-035, EXPERIMENT-RUNNER:REQ-036, EXPERIMENT-RUNNER:REQ-038,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-039, EXPERIMENT-RUNNER:REQ-040,
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-044, EXPERIMENT-RUNNER:REQ-045

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import shutil
import signal
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from zrb_llm_evaluator.cli_adapters import resolve_cli_adapter
from zrb_llm_evaluator.cost_parser import build_trial_trace, detect_provider_error
from zrb_llm_evaluator.loader import TestCase, make_safe_name, make_session_name
from zrb_llm_evaluator.models import (
    Experiment,
    ExperimentConfig,
    TrialResult,
    ValidationCheck,
    ValidationResult,
)
from zrb_llm_evaluator.protocols import CliAdapter

logger = logging.getLogger(__name__)


# Terminal statuses — cells with these statuses are skipped on resume.
TERMINAL_STATUSES: set[str] = {
    "EXCELLENT",
    "PASS",
    "FAIL",
    "TIMEOUT",
    "ERROR",
}


# ---------------------------------------------------------------------------
# Cell planning
# ---------------------------------------------------------------------------

# @sdlc EXPERIMENT-RUNNER:REQ-004
@dataclass
class Cell:
    """A single cell in the experiment grid: model x test_case x trial."""

    model: str
    test_case: str
    trial_index: int


# @sdlc EXPERIMENT-RUNNER:REQ-004
def build_cell_plan(config: ExperimentConfig) -> list[Cell]:
    """Build the full grid of (model, test_case, trial) combinations.

    Args:
    ----
        config: Validated experiment configuration.

    Returns:
    -------
        List of ``Cell`` instances representing all combinations.

    """
    cells: list[Cell] = []
    for model in config.models:
        for tcd in config.test_case_dirs:
            case_name = tcd.name
            for trial_idx in range(1, config.trials + 1):
                cells.append(Cell(model=model, test_case=case_name, trial_index=trial_idx))
    return cells


# ---------------------------------------------------------------------------
# Results persistence
# ---------------------------------------------------------------------------

# @sdlc EXPERIMENT-RUNNER:REQ-003, EXPERIMENT-RUNNER:REQ-006, EXPERIMENT-RUNNER:REQ-017
class ResumeManager:
    """Manages loading and atomically appending results to ``results.json``."""

    def __init__(self, results_path: Path) -> None:
        """Initialize with path to ``results.json``.

        Args:
        ----
            results_path: Path to the results file.

        """
        self._results_path = results_path
        self._results: list[TrialResult] = []
        self._completed_keys: set[tuple[str, str, int]] = set()
        self._result_map: dict[tuple[str, str, int], TrialResult] = {}

    # @sdlc EXPERIMENT-RUNNER:REQ-006
    def load(self) -> list[TrialResult]:
        """Load existing results if the file exists.

        Returns
        -------
            The list of previously persisted ``TrialResult`` instances.

        """
        if not self._results_path.is_file():
            self._results = []
            self._completed_keys.clear()
            self._result_map.clear()
            return []

        raw = self._results_path.read_text(encoding="utf-8")
        if not raw.strip():
            self._results = []
            self._completed_keys.clear()
            self._result_map.clear()
            return []

        data: list[dict[str, object]] = json.loads(raw)
        self._results = [TrialResult.model_validate(item) for item in data]
        for r in self._results:
            key = (r.model, r.test_case, r.trial_index)
            self._completed_keys.add(key)
            self._result_map[key] = r
        return self._results

    # @sdlc EXPERIMENT-RUNNER:REQ-006
    def is_completed(self, model: str, test_case: str, trial_index: int) -> bool:
        """Check whether a cell already has a terminal result.

        Args:
        ----
            model: Model identifier.
            test_case: Test case name.
            trial_index: Trial number.

        Returns:
        -------
            ``True`` if the cell has a terminal status.

        """
        key = (model, test_case, trial_index)
        if key not in self._completed_keys:
            return False
        result = self._result_map.get(key)
        if result is None:
            return False
        return result.status in TERMINAL_STATUSES

    # @sdlc EXPERIMENT-RUNNER:REQ-003, EXPERIMENT-RUNNER:REQ-017
    def append(self, result: TrialResult) -> None:
        """Atomically append a trial result to ``results.json``.

        Args:
        ----
            result: The completed trial result.

        """
        self._results.append(result)
        key = (result.model, result.test_case, result.trial_index)
        self._completed_keys.add(key)
        self._result_map[key] = result
        self._flush()

    def _flush(self) -> None:
        """Atomically write all results to disk."""
        data = [r.model_dump(mode="json") for r in self._results]
        parent = self._results_path.parent
        parent.mkdir(parents=True, exist_ok=True)
        tmp: Path | None = None
        try:
            fd, tmp_path = tempfile.mkstemp(
                dir=str(parent),
                prefix=".results_tmp_",
                suffix=".json",
            )
            os.close(fd)
            tmp = Path(tmp_path)
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(str(tmp), str(self._results_path))
        finally:
            if tmp is not None and tmp.exists():
                tmp.unlink(missing_ok=True)

    @property
    def results(self) -> list[TrialResult]:
        """All accumulated results."""
        return list(self._results)


# ---------------------------------------------------------------------------
# Per-trial runner
# ---------------------------------------------------------------------------

# @sdlc EXPERIMENT-RUNNER:REQ-001, EXPERIMENT-RUNNER:REQ-005, EXPERIMENT-RUNNER:REQ-012,
# @sdlc EXPERIMENT-RUNNER:REQ-016, EXPERIMENT-RUNNER:REQ-018, EXPERIMENT-RUNNER:REQ-020,
# @sdlc EXPERIMENT-RUNNER:REQ-021, EXPERIMENT-RUNNER:REQ-022, EXPERIMENT-RUNNER:REQ-023,
# @sdlc EXPERIMENT-RUNNER:REQ-024, EXPERIMENT-RUNNER:REQ-035,
# @sdlc EXPERIMENT-RUNNER:REQ-039, EXPERIMENT-RUNNER:REQ-040

def _opaque_cell_name(model: str, test_case: str, trial_index: int) -> str:
    """Return a stable cell name that reveals nothing about what it tests."""
    digest = hashlib.sha256(f"{model}\0{test_case}\0{trial_index}".encode()).hexdigest()
    return f"t{digest[:12]}"


class TrialRunner:
    """Executes a single trial as a subprocess.

    All CLI-specific behavior (argv, env vars, and output parsing) is
    delegated to a resolved ``CliAdapter`` (REQ-035) — this class contains
    no CLI-specific logic of its own (RULE-005).
    """

    def __init__(
        self,
        config: ExperimentConfig,
        test_case: TestCase,
        output_dir: Path,
        cli_adapter: CliAdapter | None = None,
    ) -> None:
        """Initialize the trial runner.

        Args:
        ----
            config: Experiment configuration.
            test_case: The test case to run.
            output_dir: Root output directory.
            cli_adapter: The resolved ``CliAdapter`` to use for every trial
                run through this instance. When omitted, it is resolved
                from ``config.cli_template`` (defaults to the ``zrb``
                adapter) — callers that already resolved one adapter for
                the whole experiment (e.g. ``WorkSteward``) should pass it
                explicitly so resolution truly happens once per experiment.

        Raises:
        ------
            ValueError: If ``cli_adapter`` is omitted and ``config.cli_template``
                cannot be resolved to a valid ``CliAdapter`` (REQ-038).

        """
        self._config = config
        self._test_case = test_case
        self._output_dir = output_dir
        self._cli_adapter = (
            cli_adapter if cli_adapter is not None else resolve_cli_adapter(config.cli_template)
        )

    # @sdlc EXPERIMENT-RUNNER:REQ-001, EXPERIMENT-RUNNER:REQ-005, EXPERIMENT-RUNNER:REQ-016,
    # @sdlc EXPERIMENT-RUNNER:REQ-018, EXPERIMENT-RUNNER:REQ-019, EXPERIMENT-RUNNER:REQ-020,
    # @sdlc EXPERIMENT-RUNNER:REQ-021, EXPERIMENT-RUNNER:REQ-022, EXPERIMENT-RUNNER:REQ-023,
    # @sdlc EXPERIMENT-RUNNER:REQ-024
    async def run(self, model: str, trial_index: int) -> TrialResult:
        """Run a single trial.

        Args:
        ----
            model: Model identifier (provider:name).
            trial_index: Trial number (1-based).

        Returns:
        -------
            A ``TrialResult`` with the outcome.

        """
        safe_model = make_safe_name(model)
        cell_dir = self._output_dir / safe_model / self._test_case.name / f"trial-{trial_index}"
        # @sdlc EXPERIMENT-RUNNER:REQ-049: with isolation on, the cell's real
        # directory has a name that says nothing, and the readable path is a
        # link to it. The agent's cwd resolves through the link, so it never
        # sees the test case's name — a name like `stale-notes` tells the agent
        # what is being measured.
        real_cell_dir = (
            self._output_dir
            / ".cells"
            / _opaque_cell_name(model, self._test_case.name, trial_index)
            if self._config.isolate_home
            else cell_dir
        )

        # If cell_dir survived a prior incomplete attempt (interrupted before
        # the result was appended), wipe it so the retry starts from a pristine
        # staged workdir rather than overlaying onto stale LLM artifacts.
        # @sdlc EXPERIMENT-RUNNER:REQ-031
        if cell_dir.is_symlink():
            cell_dir.unlink()
        if cell_dir.exists():
            shutil.rmtree(cell_dir)
        if real_cell_dir.exists():
            shutil.rmtree(real_cell_dir)
        real_cell_dir.mkdir(parents=True, exist_ok=True)
        if real_cell_dir != cell_dir:
            cell_dir.parent.mkdir(parents=True, exist_ok=True)
            cell_dir.symlink_to(real_cell_dir.resolve(), target_is_directory=True)

        # Nested workdir is the subprocess cwd; evaluation artifacts
        # (stdout.log, history/) live as siblings in cell_dir and are
        # invisible to the LLM (per ADR-7 / EXPERIMENT-RUNNER:REQ-020 / EXPERIMENT-RUNNER:REQ-021).
        nested_workdir = real_cell_dir / "workdir"
        nested_workdir.mkdir(parents=True, exist_ok=True)

        # Stage the test case's workdir contents into the nested workdir
        # only when the source directory actually exists. Loader always sets
        # ``self._test_case.workdir`` to ``{test_case_dir}/workdir``; when
        # that's absent we keep nested_workdir empty (EXPERIMENT-RUNNER:REQ-022). The source
        # is by construction never the test_case_dir itself, so validator.py
        # and instruction.txt can never be staged (EXPERIMENT-RUNNER:REQ-024).
        if self._test_case.workdir.is_dir():
            shutil.copytree(
                self._test_case.workdir, nested_workdir, dirs_exist_ok=True,
            )

        session_name = (
            real_cell_dir.name
            if real_cell_dir != cell_dir
            else make_session_name(model, self._test_case.name, trial_index)
        )
        history_dir = real_cell_dir / "history"
        history_dir.mkdir(parents=True, exist_ok=True)

        # @sdlc EXPERIMENT-RUNNER:REQ-016: per-trial state isolation. Sibling of
        # workdir/ and history/ inside cell_dir; an adapter that can keep its
        # CLI's own state out of the operator's home points it here. For zrb
        # that is the usage log (`{env_prefix}_LLM_USAGE_DIR`), whose rows carry
        # the session name the trial's token counts are read back by. The
        # directory keeps its old `notes` name so existing cell layouts match.
        state_dir = real_cell_dir / "notes"
        state_dir.mkdir(parents=True, exist_ok=True)

        log_path = real_cell_dir / "stdout.log"
        # @sdlc EXPERIMENT-RUNNER:REQ-035, EXPERIMENT-RUNNER:REQ-040: argv, env, and the
        # history file location are entirely adapter-owned — no CLI-specific
        # logic lives in the runner itself (RULE-005).
        history_log_path = self._cli_adapter.history_log_path(history_dir, session_name)
        env = self._cli_adapter.build_env(
            os.environ.copy(), history_dir, state_dir, self._config.env_prefix,
        )
        # @sdlc EXPERIMENT-RUNNER:REQ-046: an empty HOME per cell, a sibling of
        # workdir/ like the other evaluation artifacts. Set after the adapter so
        # it holds whatever the adapter built.
        if self._config.isolate_home:
            home_dir = real_cell_dir / "home"
            home_dir.mkdir(parents=True, exist_ok=True)
            env["HOME"] = str(home_dir)
        argv = self._cli_adapter.build_argv(
            self._config.cli_name, model, self._test_case.instruction, session_name,
        )

        # @sdlc EXPERIMENT-RUNNER:REQ-050: resume a seeded conversation. Only
        # what is stamped after this moment is the trial's own work.
        if self._test_case.seed_history is not None:
            shutil.copyfile(self._test_case.seed_history, history_log_path)
        trace_since = datetime.now(timezone.utc)

        # @sdlc EXPERIMENT-RUNNER:REQ-047: a fixture that failed to build is not
        # the agent's failure, so the trial is ERROR and the agent never runs.
        setup_error = await self._run_setup(nested_workdir, env, real_cell_dir / "setup.log")
        if setup_error:
            return TrialResult(
                model=model,
                test_case=self._test_case.name,
                trial_index=trial_index,
                status="ERROR",
                duration=0.0,
                exit_code=-1,
                log_path=str(history_log_path),
                stdout_log_path=str(real_cell_dir / "setup.log"),
                verification_result=ValidationResult(
                    status="FAIL",
                    score=0.0,
                    details=[
                        ValidationCheck(
                            name="setup", passed=False, message=setup_error,
                        ),
                    ],
                ),
            )

        start = time.monotonic()
        # Stream subprocess stdout/stderr directly to disk so partial output
        # survives a timeout (the runner kills the subprocess on timeout, and
        # buffered PIPE bytes would otherwise be lost).
        try:
            with open(log_path, "wb") as log_file:
                proc = await asyncio.create_subprocess_exec(
                    *argv,
                    cwd=str(nested_workdir),
                    env=env,
                    stdout=log_file,
                    stderr=asyncio.subprocess.STDOUT,
                    start_new_session=True,
                )

                # @sdlc EXPERIMENT-RUNNER:REQ-044: waiting in poll steps rather
                # than one `wait_for` lets the runner watch the log grow, which
                # is what separates a hung provider request from a runaway agent
                # loop after the fact. Timeout semantics are unchanged.
                timed_out, idle_seconds = await self._wait_tracking_output(
                    proc, log_path, self._config.timeout,
                )
                if timed_out:
                    # @sdlc EXPERIMENT-RUNNER:REQ-005: kill the entire descendant process group,
                    # not just the direct child. `zrb chat` spawns LLM HTTP
                    # workers that survive a SIGKILL to the leader alone.
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    await proc.wait()
                    log_file.write(
                        f"\n[TIMEOUT after {self._config.timeout}s]\n".encode(
                            "utf-8",
                        ),
                    )
                    log_file.flush()
                    duration = time.monotonic() - start
                    # @sdlc EXPERIMENT-RUNNER:REQ-008, EXPERIMENT-RUNNER:REQ-040: preserve
                    # partial history on disk even for adapters that don't
                    # write it out-of-band (e.g. Claude Code, opencode).
                    self._snapshot_history_if_missing(history_log_path, log_path)
                    tool_calls, tool_call_count = self._new_tool_calls(history_log_path)
                    # Forensic validation: the agent may have finished the
                    # actual work before hanging, so record what the
                    # validator thinks of the on-disk state. The status
                    # stays TIMEOUT regardless — this only makes "timed out
                    # but complete" distinguishable from "timed out with
                    # nothing done" in the results.
                    timeout_verification = self._validate_after_timeout(
                        nested_workdir, log_path, history_log_path, trace_since,
                    )
                    return TrialResult(
                        model=model,
                        test_case=self._test_case.name,
                        trial_index=trial_index,
                        status="TIMEOUT",
                        duration=duration,
                        exit_code=-1,
                        log_path=str(history_log_path),
                        stdout_log_path=str(log_path),
                        verification_result=timeout_verification,
                        tool_calls=tool_calls,
                        tool_call_count=tool_call_count,
                        stdout_idle_seconds=idle_seconds,
                        provider_error=detect_provider_error(
                            log_path.read_text(encoding="utf-8", errors="replace"),
                        ),
                    )

            duration = time.monotonic() - start
            full_output = log_path.read_text(encoding="utf-8", errors="replace")
            stdout = full_output  # combined stdout+stderr stream

            exit_code = proc.returncode or 0
            status: Literal["EXCELLENT", "PASS", "FAIL", "TIMEOUT", "ERROR"]
            # @sdlc EXPERIMENT-RUNNER:REQ-039: usage is exclusively adapter-derived.
            usage = self._cli_adapter.parse_usage(
                stdout, usage_dir=state_dir, session=session_name,
            )

            # Determine status based on exit code and verification markers
            # @sdlc EXPERIMENT-RUNNER:REQ-007: verification marker overrides exit code,
            # but only when the experiment explicitly opts in — otherwise any
            # agent that prints "VERIFICATION_RESULT: EXCELLENT" would grade
            # itself past the validator.
            verification_marker = (
                _extract_verification_marker(stdout)
                if self._config.honor_verification_marker
                else None
            )
            if verification_marker is not None:
                status = verification_marker
            elif exit_code != 0:
                status = "ERROR"
            else:
                # Default: non-ERROR status (will be determined by validator)
                status = "PASS"

            self._snapshot_history_if_missing(history_log_path, log_path)

            # @sdlc EXPERIMENT-RUNNER:REQ-009: invoke validator if exit was clean
            verification_result: ValidationResult | None = None
            if status not in ("TIMEOUT", "ERROR") and self._test_case.validator is not None:
                try:
                    # @sdlc EXPERIMENT-RUNNER:REQ-009
                    trace = build_trial_trace(history_log_path, since=trace_since)
                    verification_result = self._test_case.validator.validate(
                        output_dir=nested_workdir,
                        log_content=full_output,
                        trace=trace,
                    )
                    # Validator result determines final status for clean exits
                    if verification_marker is None:
                        status = verification_result.status
                except Exception as exc:
                    # @sdlc EXPERIMENT-RUNNER:REQ-011
                    status = "ERROR"
                    verification_result = ValidationResult(
                        status="FAIL",
                        score=0.0,
                        details=[
                            ValidationCheck(
                                name="validator_error",
                                passed=False,
                                message=str(exc),
                            ),
                        ],
                    )

            tool_calls, tool_call_count = self._new_tool_calls(history_log_path)
            return TrialResult(
                model=model,
                test_case=self._test_case.name,
                trial_index=trial_index,
                status=status,
                duration=duration,
                exit_code=exit_code,
                log_path=str(history_log_path),
                stdout_log_path=str(log_path),
                verification_result=verification_result,
                total_tokens=usage.total_tokens,
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                cache_read_tokens=usage.cache_read_tokens,
                tool_calls=tool_calls,
                tool_call_count=tool_call_count,
                stdout_idle_seconds=idle_seconds,
                provider_error=detect_provider_error(stdout),
            )

        except Exception as exc:
            duration = time.monotonic() - start
            log_path.write_text(f"[ERROR: {exc}]\n", encoding="utf-8")
            self._snapshot_history_if_missing(history_log_path, log_path)
            tool_calls, tool_call_count = self._new_tool_calls(history_log_path)
            return TrialResult(
                model=model,
                test_case=self._test_case.name,
                trial_index=trial_index,
                status="ERROR",
                duration=duration,
                exit_code=-1,
                log_path=str(history_log_path),
                stdout_log_path=str(log_path),
                tool_calls=tool_calls,
                tool_call_count=tool_call_count,
            )

    # @sdlc EXPERIMENT-RUNNER:REQ-044
    async def _wait_tracking_output(
        self,
        proc: asyncio.subprocess.Process,
        log_path: Path,
        timeout: int,
        poll_interval: float = 2.0,
    ) -> tuple[bool, float]:
        """Await ``proc``, sampling the log's size to measure output silence.

        Returns ``(timed_out, stdout_idle_seconds)``. ``stdout_idle_seconds`` is
        the gap between the log's last growth and this call returning, which is
        what makes the two causes of a timeout distinguishable afterwards: a
        value near ``timeout`` means the process stopped emitting output (a hung
        provider request), while one near zero means it was still working when
        the deadline hit (a non-terminating loop).

        Sampling size is deliberate rather than mtime: a filesystem with coarse
        mtime granularity would understate short gaps, and size is monotonic for
        an append-only stream. The final sample is taken after the wait ends so
        output written during the last interval still counts.
        """
        deadline = time.monotonic() + timeout
        last_size = self._log_size(log_path)
        last_growth = time.monotonic()
        waiter = asyncio.ensure_future(proc.wait())
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return True, max(0.0, time.monotonic() - last_growth)
                done, _ = await asyncio.wait(
                    {waiter}, timeout=min(poll_interval, remaining),
                )
                size = self._log_size(log_path)
                if size > last_size:
                    last_size = size
                    last_growth = time.monotonic()
                if done:
                    # Surface a crash in the child the same way `wait()` would.
                    await waiter
                    return False, max(0.0, time.monotonic() - last_growth)
        finally:
            if not waiter.done():
                waiter.cancel()

    @staticmethod
    def _log_size(log_path: Path) -> int:
        """Return the streamed log's size, or 0 if it cannot be read yet."""
        try:
            return log_path.stat().st_size
        except OSError:
            return 0

    # @sdlc EXPERIMENT-RUNNER:REQ-050
    def _new_tool_calls(self, history_log_path: Path) -> tuple[list[str], int]:
        """Return the adapter's tool calls, minus those a seeded history already held."""
        names, count = self._cli_adapter.extract_tool_calls(history_log_path)
        seeded = self._test_case.seed_tool_call_count
        if seeded and count >= seeded:
            return names[seeded:], count - seeded
        return names, count

    # @sdlc EXPERIMENT-RUNNER:REQ-047
    async def _run_setup(
        self, workdir: Path, env: dict[str, str], setup_log: Path,
    ) -> str:
        """Run the test case's ``setup.sh`` in ``workdir``; return an error or ``""``.

        Output goes to ``setup.log`` beside ``stdout.log``. The script gets the
        trial's own environment, so an isolated HOME (REQ-046) applies to it too.
        """
        script = self._test_case.setup_script
        if script is None:
            return ""
        with open(setup_log, "wb") as log_file:
            proc = await asyncio.create_subprocess_exec(
                "bash", str(script),
                cwd=str(workdir),
                env=env,
                stdout=log_file,
                stderr=asyncio.subprocess.STDOUT,
            )
            try:
                await asyncio.wait_for(proc.wait(), timeout=self._config.timeout)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                return f"setup.sh timed out after {self._config.timeout}s"
        if proc.returncode:
            return f"setup.sh exited {proc.returncode}; see {setup_log.name}"
        return ""

    # @sdlc EXPERIMENT-RUNNER:REQ-008, EXPERIMENT-RUNNER:REQ-040
    @staticmethod
    def _snapshot_history_if_missing(history_log_path: Path, stdout_log_path: Path) -> None:
        """Ensure some content exists at ``history_log_path``.

        The zrb adapter's history file is written externally by zrb itself
        (via the ``{prefix}_LLM_HISTORY_DIR`` env var), so this is normally
        a no-op for ``cli_template="zrb"``. Adapters that don't manage
        history capture out-of-band (Claude Code, opencode) never populate
        that path themselves, so the runner falls back to snapshotting the
        captured stdout log there — this is what makes REQ-040's "write (or
        point the runner to) conversation history" and REQ-008's "partial
        history preserved on disk" guarantees hold regardless of adapter.
        Best-effort: any filesystem error here is swallowed rather than
        failing the trial.
        """
        if history_log_path.is_file():
            return
        try:
            history_log_path.parent.mkdir(parents=True, exist_ok=True)
            content = (
                stdout_log_path.read_text(encoding="utf-8", errors="replace")
                if stdout_log_path.is_file()
                else ""
            )
            history_log_path.write_text(content, encoding="utf-8")
        except OSError:
            pass

    def _validate_after_timeout(
        self,
        nested_workdir: Path,
        log_path: Path,
        history_log_path: Path,
        since: datetime | None = None,
    ) -> ValidationResult | None:
        """Run the validator over a timed-out trial's on-disk state.

        Purely forensic (the trial status stays ``TIMEOUT``), so this is
        best-effort: any validator failure returns ``None`` instead of
        propagating.
        """
        if self._test_case.validator is None:
            return None
        try:
            log_content = (
                log_path.read_text(encoding="utf-8", errors="replace")
                if log_path.is_file()
                else ""
            )
            trace = build_trial_trace(history_log_path, since=since)
            return self._test_case.validator.validate(
                output_dir=nested_workdir,
                log_content=log_content,
                trace=trace,
            )
        except Exception:
            return None


# ---------------------------------------------------------------------------
# Work Steward — orchestrates concurrent trial execution
# ---------------------------------------------------------------------------

# @sdlc EXPERIMENT-RUNNER:REQ-002, EXPERIMENT-RUNNER:REQ-010, RULE-012
class WorkSteward:
    """Schedules trial tasks with a concurrency semaphore.

    Resolves the experiment's ``CliAdapter`` exactly once, in
    ``__init__`` — before ``run_all`` schedules any cell — so a bad
    ``cli_template`` fails fast (REQ-038) and every ``TrialRunner`` it
    creates shares the same adapter instance (REQ-035).
    """

    def __init__(
        self,
        config: ExperimentConfig,
        test_cases: list[TestCase],
        output_dir: Path,
        resume_mgr: ResumeManager,
        cli_adapter: CliAdapter | None = None,
    ) -> None:
        """Initialize the work steward.

        Args:
        ----
            config: Experiment configuration.
            test_cases: Loaded test cases.
            output_dir: Root output directory.
            resume_mgr: Resume manager for persisting results.
            cli_adapter: The resolved ``CliAdapter`` shared by every trial.
                When omitted, it is resolved from ``config.cli_template``.

        Raises:
        ------
            ValueError: If ``cli_adapter`` is omitted and ``config.cli_template``
                cannot be resolved (REQ-038).

        """
        self._config = config
        self._test_cases = test_cases
        self._output_dir = output_dir
        self._resume_mgr = resume_mgr
        # @sdlc EXPERIMENT-RUNNER:REQ-035, EXPERIMENT-RUNNER:REQ-038: resolved once,
        # before any cell is scheduled.
        self._cli_adapter = (
            cli_adapter if cli_adapter is not None else resolve_cli_adapter(config.cli_template)
        )
        self._semaphore = asyncio.Semaphore(config.parallelism)

    # @sdlc EXPERIMENT-RUNNER:REQ-002, EXPERIMENT-RUNNER:REQ-004, EXPERIMENT-RUNNER:REQ-006,
    # @sdlc EXPERIMENT-RUNNER:REQ-010
    async def run_all(self) -> list[TrialResult]:
        """Run all cells in the experiment grid.

        Returns
        -------
            All ``TrialResult`` instances.

        """
        # Build a lookup from test_case name to TestCase
        case_map = {tc.name: tc for tc in self._test_cases}

        cells = build_cell_plan(self._config)

        # @sdlc EXPERIMENT-RUNNER:REQ-006: filter out completed cells
        pending_cells = [
            c for c in cells
            if not self._resume_mgr.is_completed(c.model, c.test_case, c.trial_index)
        ]

        total = len(pending_cells)
        skipped = len(cells) - total
        if skipped:
            logger.info(
                "Resuming: %d cell(s) already completed, %d pending", skipped, total,
            )
        else:
            logger.info(
                "Planned: %d trial(s) across %d cell(s)", total, len(cells),
            )

        completed_count = 0
        count_lock = asyncio.Lock()

        async def _run_one(cell: Cell) -> None:
            nonlocal completed_count
            async with self._semaphore:
                logger.info(
                    "START  %s / %s / trial-%d",
                    cell.model, cell.test_case, cell.trial_index,
                )
                test_case = case_map[cell.test_case]
                runner = TrialRunner(
                    self._config, test_case, self._output_dir, self._cli_adapter,
                )
                result = await runner.run(cell.model, cell.trial_index)
                # @sdlc EXPERIMENT-RUNNER:REQ-003, EXPERIMENT-RUNNER:REQ-017
                self._resume_mgr.append(result)
                async with count_lock:
                    completed_count += 1
                    done = completed_count
                logger.info(
                    "DONE   %s / %s / trial-%d status=%s duration=%.1fs (%d/%d)",
                    cell.model,
                    cell.test_case,
                    cell.trial_index,
                    result.status,
                    result.duration,
                    done,
                    total,
                )

        tasks = [asyncio.create_task(_run_one(c)) for c in pending_cells]
        if tasks:
            await asyncio.gather(*tasks)

        return self._resume_mgr.results


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# @sdlc EXPERIMENT-RUNNER:REQ-007
def _extract_verification_marker(stdout: str) -> Literal["EXCELLENT", "PASS", "FAIL"] | None:
    """Check stdout for a ``VERIFICATION_RESULT:`` override marker.

    Args:
    ----
        stdout: Subprocess stdout text.

    Returns:
    -------
        The status if found, else ``None``.

    """
    for line in stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("VERIFICATION_RESULT:"):
            marker = stripped.split(":", 1)[1].strip().upper()
            if marker in ("EXCELLENT", "PASS", "FAIL"):
                return marker  # type: ignore[return-value]
    return None


# @sdlc EXPERIMENT-RUNNER:REQ-004, EXPERIMENT-RUNNER:REQ-006,
# @sdlc EXPERIMENT-RUNNER:REQ-035, EXPERIMENT-RUNNER:REQ-038
async def run_experiment(
    config: ExperimentConfig,
    test_cases: list[TestCase],
    output_dir: Path,
    cli_adapter: CliAdapter | None = None,
) -> Experiment:
    """Run a full experiment: all models x test cases x trials.

    Builds (or resumes) an ``Experiment`` envelope persisted as
    ``experiment.json`` in ``output_dir``.  On resume, the existing envelope's
    ``id`` and ``started_at`` are preserved so a single experiment can be
    rerun without losing its identity.

    When ``cli_adapter`` is omitted, ``config.cli_template`` is resolved
    once, inside ``WorkSteward.__init__`` below, before any cell is
    scheduled — an unresolvable template raises ``ValueError`` here, before
    any trial begins (REQ-038). Callers that already resolved an adapter
    (the CLI layer) pass it in so a custom adapter is constructed exactly
    once per experiment.

    Args:
    ----
        config: Experiment configuration.
        test_cases: Loaded test cases.
        output_dir: Root output directory for results.
        cli_adapter: Optional pre-resolved ``CliAdapter`` shared by every
            trial.

    Returns:
    -------
        The completed ``Experiment`` envelope.

    Raises:
    ------
        ValueError: If ``config.cli_template`` cannot be resolved to a valid
            ``CliAdapter`` (REQ-038).

    """
    output_dir.mkdir(parents=True, exist_ok=True)
    results_path = output_dir / "results.json"
    experiment_path = output_dir / "experiment.json"

    resume_mgr = ResumeManager(results_path)
    resume_mgr.load()

    experiment = _load_or_init_experiment(experiment_path, config)

    steward = WorkSteward(config, test_cases, output_dir, resume_mgr, cli_adapter)
    results = await steward.run_all()

    experiment.results = results
    experiment.completed_at = datetime.now(timezone.utc)
    _persist_experiment(experiment, experiment_path)

    return experiment


# @sdlc EXPERIMENT-RUNNER:REQ-030
def _load_or_init_experiment(
    experiment_path: Path, config: ExperimentConfig,
) -> Experiment:
    """Load an existing experiment envelope or create a fresh one.

    On resume, ``id`` and ``started_at`` are preserved; ``config`` is taken
    from the current invocation (the most recent caller wins, matching how
    ``ResumeManager`` already treats CLI args as authoritative).
    """
    if experiment_path.is_file():
        try:
            data = json.loads(experiment_path.read_text(encoding="utf-8"))
            existing = Experiment.model_validate(data)
            existing.config = config
            return existing
        except (json.JSONDecodeError, ValueError):
            # Corrupt envelope — fall through to creating a fresh one.
            pass
    return Experiment(
        config=config,
        started_at=datetime.now(timezone.utc),
    )


def _persist_experiment(experiment: Experiment, experiment_path: Path) -> None:
    """Atomically write the experiment envelope to disk."""
    parent = experiment_path.parent
    parent.mkdir(parents=True, exist_ok=True)
    tmp: Path | None = None
    try:
        fd, tmp_path = tempfile.mkstemp(
            dir=str(parent),
            prefix=".experiment_tmp_",
            suffix=".json",
        )
        os.close(fd)
        tmp = Path(tmp_path)
        tmp.write_text(
            json.dumps(experiment.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )
        os.replace(str(tmp), str(experiment_path))
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink(missing_ok=True)
