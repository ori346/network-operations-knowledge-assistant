"""Promotion gate CLI: combine lm-eval + RAGAS results, exit 1 below threshold.

Usage:
    evals-gate --lm-eval eval-results/lm-eval/results.json --ragas eval-results/ragas.json
"""

import argparse
import json
import sys

from evals.composite import composite_score, load_lm_eval_accuracy, load_ragas_scores


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lm-eval", required=True, help="lm-eval results JSON path")
    parser.add_argument("--ragas", required=True, help="RAGAS scores JSON path")
    parser.add_argument("--output", default=None, help="Optional report JSON path")
    args = parser.parse_args(argv)

    report = composite_score(
        lm_eval_accuracy=load_lm_eval_accuracy(args.lm_eval),
        ragas_scores=load_ragas_scores(args.ragas),
    )
    print(json.dumps(report, indent=2))
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
