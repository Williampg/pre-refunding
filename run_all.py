"""Run the whole project in order. Use --skip-download to reuse data already on disk."""
from __future__ import annotations

import argparse
import subprocess
import sys

DOWNLOADS = ["src.data.download_yields", "src.data.download_futures", "src.data.download_controls", "src.data.download_calendar"]
STEPS = ["src.analysis.analyse", "src.analysis.further_tests", "src.analysis.later_tests", "src.analysis.intraday", "src.report.make_tables", "src.report.make_figures", "src.report.build_report"]


def main() -> None:
    """Run every step in order, stopping at the first failure."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skip-download", action="store_true")
    args = p.parse_args()
    for module in ([] if args.skip_download else DOWNLOADS) + STEPS:
        print(f"\n=== {module}", flush=True)
        subprocess.run([sys.executable, "-m", module], check=True)


if __name__ == "__main__":
    main()
