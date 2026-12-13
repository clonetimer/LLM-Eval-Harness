"""Negative controls for the independent Gold-first board verifier."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run_verifier(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(Path(__file__).with_name("verify_board.py")), str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def copy_board(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source / "per_item.csv", destination / "per_item.csv")
    shutil.copy2(source / "board.json", destination / "board.json")


def main() -> int:
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "examples/run1").resolve()
    if run_verifier(source).returncode != 0:
        raise SystemExit("positive control failed: untouched board was rejected")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "row-tamper"
        copy_board(source, root)
        csv_path = root / "per_item.csv"
        with csv_path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
            fields = list(rows[0])
        rows[0]["S"] = str(float(rows[0]["S"]) + 0.123)
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        result = run_verifier(root)
        if result.returncode != 1 or "SELF-INCONSISTENT" not in result.stderr:
            raise SystemExit("negative control failed: per-item S tampering was not rejected")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "aggregate-tamper"
        copy_board(source, root)
        board_path = root / "board.json"
        board = json.loads(board_path.read_text(encoding="utf-8"))
        model = next(iter(board["models"]))
        board["models"][model]["mean_s"] = float(board["models"][model]["mean_s"]) + 0.123
        board_path.write_text(json.dumps(board, indent=2), encoding="utf-8")
        result = run_verifier(root)
        if result.returncode != 1 or "MISMATCH" not in result.stderr:
            raise SystemExit("negative control failed: aggregate tampering was not rejected")

    print("PASS: original board accepted; row and aggregate tampering both rejected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
