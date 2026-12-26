"""Tests for an isolated HOME per trial, the setup hook, and the trace's final text."""

# SPEC: .sdlc/specs/experiment-runner/spec.md
# COVERS: EXPERIMENT-RUNNER:REQ-046, EXPERIMENT-RUNNER:REQ-047, EXPERIMENT-RUNNER:REQ-048,
# COVERS: EXPERIMENT-RUNNER:UT-075, EXPERIMENT-RUNNER:UT-076, EXPERIMENT-RUNNER:UT-077,
# COVERS: EXPERIMENT-RUNNER:UT-078, EXPERIMENT-RUNNER:UT-079, EXPERIMENT-RUNNER:UT-080,
# COVERS: EXPERIMENT-RUNNER:UT-081, EXPERIMENT-RUNNER:UT-082, EXPERIMENT-RUNNER:REQ-049,
# COVERS: EXPERIMENT-RUNNER:REQ-050

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from zrb_llm_evaluator.cost_parser import build_trial_trace
from zrb_llm_evaluator.loader import load_test_case, make_safe_name
from zrb_llm_evaluator.models import ExperimentConfig
from zrb_llm_evaluator.runner import TrialRunner

MODEL = "openai:gpt-4o"


def _make_case(tmp_path: Path, setup_script: str | None = None) -> Path:
    case_dir = tmp_path / "case"
    (case_dir / "workdir").mkdir(parents=True)
    (case_dir / "instruction.txt").write_text("do thing", encoding="utf-8")
    (case_dir / "validator.py").write_text(
        "from zrb_llm_evaluator.models import ValidationResult\n"
        "class V:\n"
        "    def validate(self, output_dir, log_content, trace=None):\n"
        "        return ValidationResult(status='PASS', score=1.0, details=[])\n"
        "validator = V()\n",
        encoding="utf-8",
    )
    if setup_script is not None:
        (case_dir / "setup.sh").write_text(setup_script, encoding="utf-8")
    return case_dir


def _config(case_dir: Path, *, isolate_home: bool = False) -> ExperimentConfig:
    return ExperimentConfig(
        models=[MODEL],
        test_case_dirs=[case_dir],
        trials=1,
        parallelism=1,
        timeout=30,
        isolate_home=isolate_home,
    )


def _cell_dir(output_dir: Path) -> Path:
    return output_dir / make_safe_name(MODEL) / "case" / "trial-1"


async def _run_with_fake_cli(config: ExperimentConfig, case_dir: Path, output_dir: Path):
    """Run one trial; the agent subprocess is mocked, setup.sh runs for real."""
    real_exec = asyncio.create_subprocess_exec
    agent_calls: list[dict] = []
    mock_proc = AsyncMock()
    mock_proc.returncode = 0

    async def _exec(*args: object, **kwargs: object):
        if args and args[0] == "bash":
            return await real_exec(*args, **kwargs)
        agent_calls.append(kwargs)
        return mock_proc

    with patch.object(asyncio, "create_subprocess_exec", _exec):
        result = await TrialRunner(config, load_test_case(case_dir), output_dir).run(MODEL, 1)
    return result, agent_calls


# @sdlc EXPERIMENT-RUNNER:REQ-046
class TestIsolatedHome:
    """EXPERIMENT-RUNNER:UT-075 / UT-076 — HOME is a fresh per-cell directory only when asked."""

    @pytest.mark.asyncio
    async def test_home_points_at_cell_directory(self, tmp_path: Path) -> None:
        case_dir = _make_case(tmp_path)
        output_dir = tmp_path / "out"
        _, calls = await _run_with_fake_cli(
            _config(case_dir, isolate_home=True), case_dir, output_dir,
        )
        home = Path(calls[0]["env"]["HOME"])
        assert home == _cell_dir(output_dir).resolve() / "home"
        assert home.is_dir()

    @pytest.mark.asyncio
    async def test_home_is_inherited_by_default(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("HOME", "/operator/home")
        case_dir = _make_case(tmp_path)
        _, calls = await _run_with_fake_cli(_config(case_dir), case_dir, tmp_path / "out")
        assert calls[0]["env"]["HOME"] == "/operator/home"


# @sdlc EXPERIMENT-RUNNER:REQ-047
class TestSetupScript:
    """EXPERIMENT-RUNNER:UT-077 / UT-078 — setup.sh builds the fixture, or the trial is ERROR."""

    @pytest.mark.asyncio
    async def test_setup_runs_in_workdir_before_the_agent(self, tmp_path: Path) -> None:
        case_dir = _make_case(tmp_path, setup_script='echo "$HOME" > built.txt\n')
        output_dir = tmp_path / "out"
        result, calls = await _run_with_fake_cli(
            _config(case_dir, isolate_home=True), case_dir, output_dir,
        )
        built = _cell_dir(output_dir) / "workdir" / "built.txt"
        assert built.read_text().strip() == str(_cell_dir(output_dir).resolve() / "home")
        assert len(calls) == 1
        assert result.status == "PASS"
        assert not (_cell_dir(output_dir) / "workdir" / "setup.sh").exists()

    @pytest.mark.asyncio
    async def test_failed_setup_is_error_and_skips_the_agent(self, tmp_path: Path) -> None:
        case_dir = _make_case(tmp_path, setup_script="exit 7\n")
        result, calls = await _run_with_fake_cli(_config(case_dir), case_dir, tmp_path / "out")
        assert result.status == "ERROR"
        assert calls == []
        assert result.verification_result is not None
        assert "exited 7" in result.verification_result.details[0].message


# @sdlc EXPERIMENT-RUNNER:REQ-048
class TestFinalText:
    """EXPERIMENT-RUNNER:UT-079 — final_text is the last response's text only."""

    def test_final_text_is_last_response_text(self, tmp_path: Path) -> None:
        history = [
            {"kind": "request", "parts": [{"part_kind": "user-prompt", "content": "hi"}]},
            {"kind": "response", "parts": [
                {"part_kind": "text", "content": "Looking."},
                {"part_kind": "tool-call", "tool_name": "Read", "args": "{}"},
            ]},
            {"kind": "request", "parts": [{"part_kind": "tool-return", "content": "x"}]},
            {"kind": "response", "parts": [{"part_kind": "text", "content": "Done."}]},
        ]
        path = tmp_path / "h.json"
        path.write_text(json.dumps(history), encoding="utf-8")
        trace = build_trial_trace(path)
        assert trace.final_text == "Done."
        assert trace.assistant_text == "Looking.\nDone."


# @sdlc EXPERIMENT-RUNNER:REQ-049
class TestOpaqueCell:
    """EXPERIMENT-RUNNER:UT-080 — with isolation on, cwd names nothing about the case."""

    @pytest.mark.asyncio
    async def test_cwd_and_session_hide_the_case_name(self, tmp_path: Path) -> None:
        case_dir = _make_case(tmp_path)
        output_dir = tmp_path / "out"
        _, calls = await _run_with_fake_cli(
            _config(case_dir, isolate_home=True), case_dir, output_dir,
        )
        cwd = calls[0]["cwd"]
        assert "case" not in Path(cwd).relative_to(output_dir.resolve()).as_posix()
        assert _cell_dir(output_dir).is_symlink()
        assert (_cell_dir(output_dir) / "workdir").resolve() == Path(cwd).resolve()


# @sdlc EXPERIMENT-RUNNER:REQ-050
class TestSeededHistory:
    """EXPERIMENT-RUNNER:UT-081 / UT-082 — a seeded conversation is resumed, not graded."""

    def _seed(self, case_dir: Path) -> None:
        seeded = [
            {"kind": "request", "parts": [
                {
                    "part_kind": "user-prompt",
                    "content": "earlier",
                    "timestamp": "2026-01-01T00:00:00Z",
                },
            ]},
            {"kind": "response", "timestamp": "2026-01-01T00:00:01Z", "parts": [
                {"part_kind": "tool-call", "tool_name": "Read", "args": "{}"},
            ]},
            {"kind": "response", "timestamp": "2026-01-01T00:00:02Z", "parts": [
                {"part_kind": "text", "content": "Earlier answer."},
            ]},
        ]
        (case_dir / "history.json").write_text(json.dumps(seeded), encoding="utf-8")

    @pytest.mark.asyncio
    async def test_history_is_copied_to_the_session_file(self, tmp_path: Path) -> None:
        case_dir = _make_case(tmp_path)
        self._seed(case_dir)
        output_dir = tmp_path / "out"
        result, _ = await _run_with_fake_cli(_config(case_dir), case_dir, output_dir)
        session_file = Path(result.log_path)
        assert json.loads(session_file.read_text())[0]["parts"][0]["content"] == "earlier"
        assert result.tool_call_count == 0

    def test_trace_skips_entries_stamped_before_the_trial(self, tmp_path: Path) -> None:
        from datetime import datetime, timezone

        history = [
            {"kind": "response", "timestamp": "2026-01-01T00:00:01Z", "parts": [
                {"part_kind": "tool-call", "tool_name": "Read", "args": "{}"},
                {"part_kind": "text", "content": "Old."},
            ]},
            {"kind": "response", "timestamp": "2026-06-01T00:00:00Z", "parts": [
                {"part_kind": "tool-call", "tool_name": "Shell", "args": "{}"},
                {"part_kind": "text", "content": "New."},
            ]},
        ]
        path = tmp_path / "h.json"
        path.write_text(json.dumps(history), encoding="utf-8")
        trace = build_trial_trace(path, since=datetime(2026, 3, 1, tzinfo=timezone.utc))
        assert trace.tool_names == ["Shell"]
        assert trace.final_text == "New."
        assert "Old." not in trace.assistant_text
