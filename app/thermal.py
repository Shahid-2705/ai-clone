"""Local workload policy, independent of driver or firmware thresholds."""

import subprocess

STOP_C = 82
PAUSE_C = 73
RESUME_C = 72
MAX_WAIT = 45
REST_SECONDS = 8


def temperature():
    try:
        result = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            timeout=4,
            creationflags=subprocess.CREATE_NO_WINDOW,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return max(map(float, result.splitlines()))
    except (ValueError, subprocess.SubprocessError, OSError):
        return None


def cooling(temp, paused):
    return temp is not None and (temp > RESUME_C if paused else temp >= PAUSE_C)
