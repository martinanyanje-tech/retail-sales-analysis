"""Run the retail analysis stages in dependency order."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CORE = ["clean_data.py", "classify_transactions.py", "exploratory_analysis.py",
        "validate_reversals.py", "inspect_unmatched_merchandise.py",
        "diagnose_unmatched_merchandise.py", "investigate_probable_reissues.py",
        "build_reissue_review.py", "build_reissue_evidence_register.py",
        "build_analytical_report.py", "executive_analysis.py", "export_dashboard.py"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "data/online_retail_original.csv",
                        help="UCI Online Retail CSV or XLSX")
    args = parser.parse_args()
    source = args.input.resolve()
    if not source.is_file():
        parser.error(f"Source file not found: {source}")
    import pandas as pd
    target = ROOT / "data/online_retail_original.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    if source != target:
        if source.suffix.lower() == ".xlsx":
            pd.read_excel(source, dtype={"InvoiceNo": str, "StockCode": str}).to_csv(target, index=False)
        elif source.suffix.lower() == ".csv":
            import shutil
            shutil.copyfile(source, target)
        else:
            parser.error("Use a CSV or XLSX source")
    for stage in CORE:
        print(f"Running {stage}", flush=True)
        subprocess.run([sys.executable, str(ROOT / stage)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
