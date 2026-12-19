"""Re-score the recorded replies without a model server or access to the internet."""
import ast
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
NOTEBOOK = HERE.parents[2]
sys.path[:0] = [str(NOTEBOOK.parent / "src"), str(NOTEBOOK)]
from benchmark_support.evaluation import build_cases, grade


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    cases = json.loads(json.dumps(build_cases()))
    scored = [c for c in cases if c["kind"] != "qualitative"]
    check(len(scored) == 56, "Unexpected test size")
    with (HERE.parent / "english.csv").open(encoding="utf-8", newline="") as file:
        table = list(csv.DictReader(file))

    for name in ("gemma", "qwen", "gemma_hybrid"):
        log = json.loads((HERE / (name + ".json")).read_bytes())
        check(log["label"] == name, name)
        rows = {r["id"]: r for r in log["rows"]}
        check(len(rows) == len(log["rows"]) == len(cases), name + " log length")
        subset = [r for r in table if r["model"] == name]
        saved = {r["id"]: r for r in subset}
        check(len(saved) == len(subset) == len(scored), name + " CSV length")
        total = errors = 0
        for case in cases:
            key = case["id"]
            row = rows[key]
            for field, value in case.items():
                check(row[field] == value, f"{name} {key} {field}")
            if case["kind"] == "qualitative":
                continue
            record = saved[key]
            for field in ("reply", "status", "group"):
                check(row[field] == record[field], f"{name} {key} {field}")
            check(ast.literal_eval(record["turns"]) == case["turns"], key + " turns")
            check(record["expected"] == ("" if case["expected"] is None else str(case["expected"])), key + " target")
            correct = grade(case, row["reply"], row["status"])
            check(correct == row["correct"] and str(correct) == record["correct"], key + " grade")
            error = bool(row.get("error"))
            check(str(error) == record["error"], key + " error flag")
            total += correct
            errors += error
        print(f"{name}: {total}/{len(scored)} correct, {errors} technical errors")
        print("Recorded revision:", log["revision"])
    print("All 168 scored records match. No inference was run.")


if __name__ == "__main__":
    verify()
