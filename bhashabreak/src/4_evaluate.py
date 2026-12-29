"""Compute offline metrics from the saved labels and judge results. No API keys needed."""
import argparse
import json
from pathlib import Path
from bhasha import DATA
from metrics import evaluate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reproduce", action="store_true", help="Evaluate the committed data files")
    parser.add_argument("--data-dir", type=Path, default=DATA)
    args = parser.parse_args()
    results = evaluate(DATA if args.reproduce else args.data_dir)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
