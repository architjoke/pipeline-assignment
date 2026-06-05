"""Bridge to run the real pipeline from tests with correct import paths."""

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_ROOT, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)


def run_pipeline(user_input: str) -> dict:
    from stages.refinement_layer import PipelineOrchestrator
    return PipelineOrchestrator.generate(user_input)
