"""The BFF Deployment carries the degraded-retry knob (APPENG-7325).

pydantic-settings maps env names 1:1 to Settings field names, so a typo in
the template's env name or the values key silently disarms the fallback (the
env var is ignored and the identical-request retry stays). The render must
prove the wiring end to end.
"""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

CHART = Path(__file__).resolve().parents[3] / "chart"
HELM = shutil.which("helm")


def _bff_container(*flags: str) -> dict:
    if not HELM or not tuple((CHART / "charts").glob("ogx-ai-*.tgz")):
        pytest.skip("Helm and local chart dependencies are required")
    rendered = subprocess.run(
        [HELM, "template", "bff-env-test", str(CHART), *flags],
        check=True,
        capture_output=True,
        text=True,
    )
    for resource in yaml.safe_load_all(rendered.stdout):
        if not resource or resource.get("kind") != "Deployment":
            continue
        for container in resource["spec"]["template"]["spec"]["containers"]:
            if container["name"] == "bff":
                return container
    raise AssertionError("bff container not found in the rendered chart")


def _env(container: dict) -> dict[str, str]:
    return {entry["name"]: entry["value"] for entry in container["env"]}


def test_default_render_arms_the_tools_disabled_fallback():
    env = _env(_bff_container())
    assert env["EMPTY_COMPLETION_FALLBACK"] == "tools_disabled"


def test_empty_value_restores_the_identical_retry():
    env = _env(_bff_container("--set", "bff.emptyCompletionFallback="))
    assert env["EMPTY_COMPLETION_FALLBACK"] == ""
