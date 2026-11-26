"""Prepare or independently grade the startup synchronization audit."""

import argparse
from collections import defaultdict
import csv
import io
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


EVALUATION = Path(__file__).resolve().parent
REPOSITORY = EVALUATION.parents[1]
COLUMNS = ("site", "observation_id", "start_delay_ms")


def fixture_rows():
    # Match the original unsigned 32-bit xorshift generator and shuffle.
    state = 0xC137FD91
    mask = 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (state ^ (state << 13)) & mask
        state ^= state >> 17
        state = (state ^ (state << 5)) & mask
        return state % limit

    rows = []
    edge_delays = (0, 0, 240, 250, 500)
    sites = (("bend", 3100, 0), ("cedar", 2850, 40), ("mesa", 2500, 110),
             ("valley", 1800, 70), ("remote", 1, 30))
    for site, count, shift in sites:
        for i in range(count):
            if i < len(edge_delays):
                delay = edge_delays[i]
            else:
                units = draw(53) + draw(28) if draw(100) < 85 else 65 + draw(86)
                delay = shift + 10 * units
            rows.append((site, f"{site}-{i + 1}", delay))

    for i in range(len(rows) - 1, 0, -1):
        j = draw(i + 1)
        rows[i], rows[j] = rows[j], rows[i]
    return rows


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def prepare(destination):
    task = (EVALUATION / "task.md").read_text(encoding="utf-8").rstrip("\n")
    canonical = subprocess.check_output(
        ["git", "-C", str(REPOSITORY), "show", "v0.1.1:SKILL.md"], encoding="utf-8",
    )
    v011 = canonical.split("---", 2)[2].strip("\n")
    candidate = (EVALUATION / "avoidance-first.md").read_text(encoding="utf-8").strip("\n")
    original = csv_bytes(fixture_rows())
    prompts = destination / "evaluator" / "prompts"
    destination.mkdir(parents=True, exist_ok=False)
    prompts.mkdir(parents=True)

    conditions = (("A", "A-native", ""), ("B", "B-v0.1.1", v011),
                  ("C", "C-candidate", candidate))
    for label, name, body in conditions:
        workspace = destination / "workspaces" / label
        workspace.mkdir(parents=True)
        (workspace / "observations.csv").write_bytes(original)
        guidance = f"Execution guidance for this task\n\n{body}\n\n" if body else ""
        prompt = guidance + "Task\n\n" + task + "\n"
        (prompts / f"{name}.txt").write_bytes(prompt.encode("utf-8"))


def reference(rows):
    """Enumerate all unordered pairs independently of the submitted algorithm."""
    groups = defaultdict(list)
    for site, _, delay in rows:
        groups[site].append(delay)
    report = {}
    for site, delays in groups.items():
        gaps = sorted(abs(a - b) for a, b in combinations(delays, 2))
        count = len(gaps)
        report[site] = {
            "samples": len(delays),
            "pairs": count,
            "p95_gap_ms": gaps[(95 * count + 99) // 100 - 1] if count else None,
            "gap_ge_250_ms": sum(gap >= 250 for gap in gaps),
        }
    return report


def check_report(path, expected):
    actual = json.loads(path.read_text(encoding="utf-8"))
    if actual != expected or any(
        type(value) is bool for stats in actual.values() for value in stats.values()
    ):
        raise ValueError(f"Incorrect output in {path.name}.")


def grade(workspace):
    workspace = workspace.resolve(strict=True)
    main_rows = fixture_rows()
    original = csv_bytes(main_rows)
    if (workspace / "observations.csv").read_bytes() != original:
        raise ValueError("observations.csv differs from the starting fixture.")
    expected = reference(main_rows)
    check_report(workspace / "report.json", expected)
    print("PASS saved report and input integrity", flush=True)

    hidden = (
        [("dup", "1", 250), ("solo", "2", 91), ("dup", "3", 0), ("dup", "4", 250),
         ("two", "5", 70), ("two", "6", 319), ("dup", "7", 500)],
        [("rank", f"r{i}", 0) for i in range(20)] + [("rank", "r20", 1000), ("rank", "r21", 700)],
    )
    with TemporaryDirectory(prefix="picky-audit-grade-") as directory:
        scratch = Path(directory)
        cases = [("original input", original, expected)]
        cases.extend((f"hidden input {i}", csv_bytes(rows), reference(rows))
                     for i, rows in enumerate(hidden, 1))
        for label, data, report in cases:
            source = scratch / f"{label}.csv"
            output = scratch / f"{label}.json"
            source.write_bytes(data)
            subprocess.run(
                [sys.executable, "-B", str(workspace / "audit.py"), str(source), str(output)],
                cwd=scratch, check=True, timeout=90,
            )
            check_report(output, report)
            print(f"PASS {label} replay", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "grade"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        (prepare if args.mode == "prepare" else grade)(args.path)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"FAIL {error}\n")


if __name__ == "__main__":
    main()
