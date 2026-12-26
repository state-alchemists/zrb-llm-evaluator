"""Parse cost / token summary lines and tool calls from zrb output."""

# SPEC: .sdlc/specs/experiment-runner/spec.md
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-019, EXPERIMENT-RUNNER:REQ-043, EXPERIMENT-RUNNER:REQ-045

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from zrb_llm_evaluator.models import ToolCallRecord, TrialTrace

# @sdlc EXPERIMENT-RUNNER:REQ-019
# Matches a single 💸 token-summary line emitted by zrb
# (`zrb/llm/util/stream_response.py`). Example:
#   💸 (Requests: 4 | Tool Calls: 7 | Total: 1500) Input: 1000 |
#       Audio Input: 0 | Output: 500 | Audio Output: 0 |
#       Cache Read: 200 | Cache Write: 0 | Details: {...}
# Negative lookbehinds on ``Input:`` and ``Output:`` exclude
# ``Audio Input:`` / ``Audio Output:`` from bleeding into the
# ``input``/``output`` groups.
_COST_LINE_PATTERN = re.compile(
    r"💸\s*\([^)]*Total:\s*(?P<total>\d+)[^)]*\)"
    r".*?(?<!Audio\s)Input:\s*(?P<input>\d+)"
    r".*?(?<!Audio\s)Output:\s*(?P<output>\d+)"
    r".*?Cache Read:\s*(?P<cache>\d+)"
)

# 4.x replaced the line above with a short human summary, written every turn
# from the session's running totals:
#   💸 12.3k in · 4.5k out · 1.2k cached · 🧠 9.8k ctx
# The counts are abbreviated, so this is the fallback, not the source: a trial's
# exact totals come from the per-session rows in its usage log
# (`parse_usage_log`). The cached span is absent when nothing was cached.
_SHORT_COST_LINE_PATTERN = re.compile(
    r"💸\s*(?P<input>[\d.]+[kM]?)\s*in\s*·\s*(?P<output>[\d.]+[kM]?)\s*out"
    r"(?:\s*·\s*(?P<cache>[\d.]+[kM]?)\s*cached)?"
)

USAGE_LOG_GLOB = "usage-*.jsonl"


def _abbreviated_count(text: str) -> int:
    """Read a count zrb abbreviated, so ``12.3k`` becomes ``12300``."""
    suffix = text[-1]
    if suffix == "k":
        return int(round(float(text[:-1]) * 1_000))
    if suffix == "M":
        return int(round(float(text[:-1]) * 1_000_000))
    return int(round(float(text)))


def parse_usage_log(usage_dir: Path, session: str) -> dict[str, int]:
    """Sum one session's rows from zrb's ``usage-*.jsonl`` logs.

    zrb writes one JSON row per request, carrying the session it belongs to and
    the provider's own counts, so a trial's totals are read here rather than
    off a screen line: nothing is rounded and nothing depends on which UI
    printed. Rows from other sessions in the same file are skipped, and a line
    that does not parse is ignored the way zrb's own reader ignores it.

    Args:
    ----
        usage_dir: The trial's usage log directory.
        session: The trial's session name, as passed to `--session`.

    Returns:
    -------
        Dict with ``total_tokens``, ``input_tokens``, ``output_tokens`` and
        ``cache_read_tokens``; zeros when the directory or the session is
        absent. ``total_tokens`` is input plus output, the pair zrb's summary
        line reports.

    """
    result = {
        "total_tokens": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }
    if not usage_dir.is_dir():
        return result
    for path in sorted(usage_dir.glob(USAGE_LOG_GLOB)):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("session") != session:
                continue
            result["input_tokens"] += int(row.get("input_tokens", 0) or 0)
            result["output_tokens"] += int(row.get("output_tokens", 0) or 0)
            result["cache_read_tokens"] += int(row.get("cache_read_tokens", 0) or 0)
    result["total_tokens"] = result["input_tokens"] + result["output_tokens"]
    return result


# @sdlc EXPERIMENT-RUNNER:REQ-043
# Matches a tool invocation in zrb's console stream, which is the only record
# left when a trial is SIGKILLed before zrb can write its history JSON:
#   🧰 dkhjh1nc | LS {}
#   🧰 4104giut | Read {'path': '...'}
# The call id is opaque; the tool name is the identifier between "| " and " {".
_STDOUT_TOOL_CALL_PATTERN = re.compile(
    r"🧰\s+\S+\s*\|\s*(?P<tool>[A-Za-z_][A-Za-z0-9_]*)",
)

# @sdlc EXPERIMENT-RUNNER:REQ-045
# Provider-side failures (billing, quota, auth, throttling) look like model
# failures in the results: the trial exits non-zero or burns its whole budget
# on retries. Each entry is a literal substring or regex matched against the
# combined stdout/stderr stream, paired with the reason recorded on the trial.
_PROVIDER_ERROR_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"exceeded your current quota", re.IGNORECASE), "quota_exceeded"),
    (re.compile(r"insufficient_quota", re.IGNORECASE), "quota_exceeded"),
    (re.compile(r"RESOURCE_EXHAUSTED", re.IGNORECASE), "quota_exceeded"),
    (re.compile(r"\bRateLimitError\b"), "rate_limited"),
    # Anchored on the provider's own phrasing so a bare "429" in model output
    # (an HTTP example, a test fixture) cannot be mistaken for a real failure.
    (re.compile(r"(?:Error code|status(?:_code)?)[:=\s]*429"), "rate_limited"),
    (re.compile(r"\bToo Many Requests\b", re.IGNORECASE), "rate_limited"),
    (re.compile(r"\bAuthenticationError\b"), "auth_failed"),
    (re.compile(r"\binvalid_api_key\b", re.IGNORECASE), "auth_failed"),
    (re.compile(r"(?:Error code|status(?:_code)?)[:=\s]*401"), "auth_failed"),
)


# @sdlc EXPERIMENT-RUNNER:REQ-019
def parse_cost_summary(stdout: str) -> dict[str, int]:
    """Parse token counts from a zrb 💸 cost summary line in stdout.

    zrb emits one ``💸 (...) Input: A | Audio Input: B | Output: C |
    Audio Output: D | Cache Read: E | Cache Write: F | Details: {...}``
    line per turn; totals are cumulative. When multiple 💸 lines are
    present, only the LAST one is used so we don't double-count.

    Args:
    ----
        stdout: Full subprocess stdout text.

    Returns:
    -------
        Dict with keys ``total_tokens``, ``input_tokens``,
        ``output_tokens``, ``cache_read_tokens``.  Any field that
        cannot be parsed defaults to 0.

    """
    result: dict[str, int] = {
        "total_tokens": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }
    matches = list(_COST_LINE_PATTERN.finditer(stdout))
    if matches:
        last = matches[-1]
        result["total_tokens"] = int(last.group("total"))
        result["input_tokens"] = int(last.group("input"))
        result["output_tokens"] = int(last.group("output"))
        result["cache_read_tokens"] = int(last.group("cache"))
    else:
        short = list(_SHORT_COST_LINE_PATTERN.finditer(stdout))
        if short:
            last = short[-1]
            result["input_tokens"] = _abbreviated_count(last.group("input"))
            result["output_tokens"] = _abbreviated_count(last.group("output"))
            result["cache_read_tokens"] = _abbreviated_count(last.group("cache") or "0")
            result["total_tokens"] = result["input_tokens"] + result["output_tokens"]
    return result


# @sdlc EXPERIMENT-RUNNER:REQ-019
def extract_tool_calls_from_history(history_path: Path) -> list[str]:
    """Extract tool-call names from a zrb history JSON file.

    The zrb history JSON is a list of conversation entries; tool-use entries
    expose a ``tool_name`` (or nested ``tool_call.name``) field. This helper
    is defensive: any parse error or unexpected shape yields an empty list.

    Args:
    ----
        history_path: Path to the ``{session_name}.json`` history file.

    Returns:
    -------
        Ordered list of tool names invoked; empty list on any failure.

    """
    if not history_path.is_file():
        return []
    try:
        raw = history_path.read_text(encoding="utf-8")
    except OSError:
        return []
    try:
        data: Any = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        # @sdlc EXPERIMENT-RUNNER:REQ-043: not JSON — this is the console
        # stream the runner snapshots here when zrb never got to write its
        # history (a SIGKILLed timeout). The tool calls are still recorded in
        # it, so recover them rather than reporting a trial that did nothing.
        return extract_tool_calls_from_zrb_stdout(raw)

    names: list[str] = []
    try:
        entries = _iter_history_entries(data)
        for entry in entries:
            names.extend(_extract_tool_names(entry))
    except (TypeError, AttributeError, KeyError):
        return []
    if not names:
        # Valid JSON carrying no tool calls: either the trial genuinely made
        # none, or the payload is the console stream that happened to parse
        # (e.g. a lone JSON object logged to stdout). Falling back is safe —
        # a real empty history yields nothing from the console pattern either.
        return extract_tool_calls_from_zrb_stdout(raw)
    return names


# @sdlc EXPERIMENT-RUNNER:REQ-043
def extract_tool_calls_from_zrb_stdout(stdout: str) -> list[str]:
    """Extract tool-call names from zrb's console stream.

    Fallback for when no parseable history JSON exists — chiefly a trial that
    was SIGKILLed on timeout, where zrb's ``history_manager.save()`` never ran
    and the runner snapshotted stdout to the history path instead. Without this
    such a trial reports zero tool calls, which reads as "did nothing" when it
    may have made hundreds.

    Args:
    ----
        stdout: Combined stdout/stderr text, ANSI escapes included.

    Returns:
    -------
        Ordered list of tool names invoked; empty list when none are found.

    """
    return [m.group("tool") for m in _STDOUT_TOOL_CALL_PATTERN.finditer(stdout)]


# @sdlc EXPERIMENT-RUNNER:REQ-045
def detect_provider_error(stdout: str) -> str:
    """Return a short reason when the output shows a provider-side failure.

    Distinguishes infrastructure failures (billing, quota, auth, throttling)
    from model failures. Without it a depleted API key reads as a capability
    regression: the trial exits non-zero, or spends its whole budget on
    retries and is recorded as a timeout.

    Args:
    ----
        stdout: Combined stdout/stderr text.

    Returns:
    -------
        One of ``"quota_exceeded"``, ``"rate_limited"``, ``"auth_failed"``, or
        ``""`` when no provider failure is evident. The first matching pattern
        wins, so a run showing several reports the earliest in the list.

    """
    for pattern, reason in _PROVIDER_ERROR_PATTERNS:
        if pattern.search(stdout):
            return reason
    return ""


# @sdlc EXPERIMENT-RUNNER:REQ-019
def count_tool_calls_from_history(history_path: Path) -> tuple[list[str], int]:
    """Return ``(tool_call_names, count)`` for the given history file.

    Args:
    ----
        history_path: Path to the ``{session_name}.json`` history file.

    Returns:
    -------
        Tuple of the ordered tool-call name list and its length.

    """
    names = extract_tool_calls_from_history(history_path)
    return names, len(names)


def build_trial_trace(history_path: Path, since: datetime | None = None) -> TrialTrace:
    """Build a :class:`TrialTrace` from a recorded session history file.

    Tolerant of missing files and malformed JSON — returns an empty
    trace rather than raising so a damaged history never blocks
    validation.

    Args:
    ----
        history_path: Path to the ``{session_name}.json`` history file.
        since: When set, only entries stamped at or after it are read, so a
            seeded prior conversation (REQ-050) is not taken for the trial's
            own work. Entries with no timestamp are kept.

    Returns:
    -------
        A populated ``TrialTrace`` (or an empty one if the file cannot
        be read or parsed).

    """
    if not history_path.is_file():
        return TrialTrace()
    try:
        raw = history_path.read_text(encoding="utf-8")
        data: Any = json.loads(raw)
    except (OSError, json.JSONDecodeError, ValueError):
        return TrialTrace()

    entries = _iter_history_entries(data)
    tool_calls: list[ToolCallRecord] = []
    assistant_chunks: list[str] = []
    final_text = ""
    turn_count = 0

    for entry in entries:
        if since is not None and _stamped_before(entry, since):
            continue
        # pydantic-ai ModelResponse shape — parts list with mixed kinds.
        parts = entry.get("parts")
        if isinstance(parts, list):
            entry_texts: list[str] = []
            for part in parts:
                if not isinstance(part, dict):
                    continue
                kind = part.get("part_kind")
                if kind == "tool-call":
                    name = part.get("tool_name")
                    if isinstance(name, str) and name:
                        args = _coerce_tool_args(part.get("args"))
                        tool_calls.append(ToolCallRecord(name=name, args=args))
                elif kind == "text":
                    chunk = part.get("content")
                    if isinstance(chunk, str) and chunk:
                        assistant_chunks.append(chunk)
                        entry_texts.append(chunk)
            if entry_texts and entry.get("kind") == "response":
                final_text = "\n".join(entry_texts)
            if entry.get("kind") == "response" or any(
                isinstance(p, dict) and p.get("part_kind") == "text"
                for p in parts
            ):
                turn_count += 1
            continue

        # Legacy shapes — bare tool_name / tool_call dict / role=tool.
        direct = entry.get("tool_name")
        if isinstance(direct, str) and direct:
            args = _coerce_tool_args(entry.get("args"))
            tool_calls.append(ToolCallRecord(name=direct, args=args))
            continue
        tool_call = entry.get("tool_call")
        if isinstance(tool_call, dict):
            nested = tool_call.get("name")
            if isinstance(nested, str) and nested:
                args = _coerce_tool_args(tool_call.get("arguments") or tool_call.get("args"))
                tool_calls.append(ToolCallRecord(name=nested, args=args))
                continue
        role = entry.get("role")
        if role == "assistant":
            content = entry.get("content")
            if isinstance(content, str) and content:
                assistant_chunks.append(content)
                turn_count += 1
        elif role == "tool":
            name = entry.get("name")
            if isinstance(name, str) and name:
                tool_calls.append(ToolCallRecord(name=name, args={}))

    return TrialTrace(
        tool_calls=tool_calls,
        tool_names=[tc.name for tc in tool_calls],
        assistant_text="\n".join(assistant_chunks),
        final_text=final_text,
        turn_count=turn_count,
    )


def _stamped_before(entry: dict[str, Any], since: datetime) -> bool:
    """Whether every timestamp on *entry* (or its parts) is earlier than *since*."""
    stamps = [entry.get("timestamp")]
    parts = entry.get("parts")
    if isinstance(parts, list):
        stamps += [p.get("timestamp") for p in parts if isinstance(p, dict)]
    parsed = []
    for stamp in stamps:
        if isinstance(stamp, str):
            try:
                parsed.append(datetime.fromisoformat(stamp.replace("Z", "+00:00")))
            except ValueError:
                continue
    return bool(parsed) and max(parsed) < since


def _coerce_tool_args(raw: Any) -> dict[str, Any]:
    """Normalize a tool-call ``args`` field to a dict.

    pydantic-ai serializes args as either a JSON-encoded string or an
    already-decoded dict; both shapes are accepted. Anything else
    collapses to an empty dict.
    """
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            decoded = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            return {}
        return decoded if isinstance(decoded, dict) else {}
    return {}


def _iter_history_entries(data: Any) -> list[dict[str, Any]]:
    """Normalize the zrb history JSON into a flat list of dict entries.

    Handles both ``{"history": [...]}`` and bare-list shapes.
    """
    candidates: list[Any]
    if isinstance(data, list):
        candidates = data
    elif isinstance(data, dict):
        history = data.get("history")
        if isinstance(history, list):
            candidates = history
        else:
            candidates = [data]
    else:
        return []
    return [c for c in candidates if isinstance(c, dict)]


def _extract_tool_names(entry: dict[str, Any]) -> list[str]:
    """Return all tool-call names from a history entry.

    Handles three known shapes:
      * legacy bare-list entries with a top-level ``tool_name`` / ``tool_call``;
      * ``{"role": "tool", "name": ...}`` rows;
      * pydantic-ai ``ModelResponse`` shape, where tool calls are nested under
        ``parts[]`` with ``part_kind == "tool-call"`` and a ``tool_name`` field.
        A single message can contain multiple parallel tool calls — all are
        returned in order.
    """
    names: list[str] = []
    parts = entry.get("parts")
    if isinstance(parts, list):
        for part in parts:
            if not isinstance(part, dict):
                continue
            if part.get("part_kind") == "tool-call":
                name = part.get("tool_name")
                if isinstance(name, str) and name:
                    names.append(name)
    if names:
        return names

    direct = entry.get("tool_name")
    if isinstance(direct, str) and direct:
        names.append(direct)
        return names
    tool_call = entry.get("tool_call")
    if isinstance(tool_call, dict):
        nested = tool_call.get("name")
        if isinstance(nested, str) and nested:
            names.append(nested)
            return names
    role = entry.get("role")
    name = entry.get("name")
    if role == "tool" and isinstance(name, str) and name:
        names.append(name)
    return names
