"""Wheel-bound startup repair around the unchanged strict v4.9 checkpoint loader."""
import sys
import checkpoint_backend_v4_9 as previous
import startup_wheel_projection_v4_9_1 as projection

OLD_RELEASE = previous.OLD_RELEASE
Engine = previous.Engine
validate_model_plan = previous.validate_model_plan


def install_runtime_guard(report):
    # Exact same process/network policy and immutable write sandbox as v4.9.
    recorder = previous.FitProcessPolicy(report)
    sys.addaudithook(recorder)
    previous.original.sandbox(report)
    projection.install(report)
    return recorder
