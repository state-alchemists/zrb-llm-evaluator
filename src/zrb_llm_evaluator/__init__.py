"""The zrb-llm-evaluator package — multi-trial experiment runner."""

# SPEC: .sdlc/specs/experiment-runner/spec.md
# IMPLEMENTS: EXPERIMENT-RUNNER:REQ-004, EXPERIMENT-RUNNER:REQ-015, EXPERIMENT-RUNNER:REQ-017

from zrb_llm_evaluator.models import (
    Experiment,
    ExperimentConfig,
    Report,
    TrialResult,
    ValidationCheck,
    ValidationResult,
)
from zrb_llm_evaluator.protocols import ValidatorProtocol

__all__ = [
    "Experiment",
    "ExperimentConfig",
    "Report",
    "TrialResult",
    "ValidationCheck",
    "ValidationResult",
    "ValidatorProtocol",
]
