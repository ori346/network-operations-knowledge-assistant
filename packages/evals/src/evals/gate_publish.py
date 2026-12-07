"""Publish a comparison report before KFP branches on its verdict."""

import argparse
import json
import os
import sys
from pathlib import Path

from common.mlflow import MlflowEvalsClient, MlflowResultsError

from evals import gate

EXIT_BY_VERDICT = {"pass": 0, "reject": 1, "error": 1}


def _log_report(report: dict) -> None:
    experiment = os.environ.get("MLFLOW_EXPERIMENT")
    run_id = report.get("run_id")
    if not (experiment and run_id and os.environ.get("MLFLOW_TRACKING_URI")):
        return
    metrics = {"gate.passed": float(report["passed"])}
    if report.get("composite") is not None:
        metrics["gate.composite"] = report["composite"]
    for leg, values in report["legs"].items():
        for metric_group in ("judge", "mcq", "ragas"):
            metrics.update(
                {
                    f"{leg}.{metric_group}.{key}": value
                    for key, value in values.get(metric_group, {}).items()
                }
            )
    tags = {
        "noka.run_id": run_id,
        "noka.gate.policy": report["policy"],
        "noka.gate.status": report["status"],
        "noka.candidate.sha256": report.get("candidate_manifest_sha256") or "",
    }
    try:
        with MlflowEvalsClient.from_env() as client:
            client.log_finished_run(experiment, metrics, run_name=f"evals-{run_id}", run_tags=tags)
    except (MlflowResultsError, OSError, ValueError):
        print("The comparison report was saved. MLflow tracking failed.", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison-dir", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verdict-output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.unlink(missing_ok=True)
        status = gate.main(["--comparison-dir", args.comparison_dir, "--output", str(args.output)])
        report = json.loads(args.output.read_bytes())
        verdict = report["status"]
        if EXIT_BY_VERDICT.get(verdict) != status or report["passed"] is not (verdict == "pass"):
            raise ValueError("comparison exit code and report verdict disagree")
        args.verdict_output.parent.mkdir(parents=True, exist_ok=True)
        args.verdict_output.write_text(verdict, encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        print(f"Could not publish comparison verdict: {error}", file=sys.stderr)
        return 1
    _log_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
