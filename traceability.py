"""Mutation-based traceability for carbon_api.estimate.

Each acceptance criterion is traced to the code that implements it by
breaking that code (one mutant at a time) and recording which test suites
notice. A mutant that every suite survives marks a criterion with no
working test behind it.

    python3 traceability.py                    # check.py + test_carbon_api.py
    python3 traceability.py label=path/to/test_x.py ...   # add suites to compare
"""

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = (HERE / "carbon_api.py").read_text()

CRITERIA = {
    "C1": "200 with energy_kwh and carbon_g in their declared units",
    "C2": "exactly four finite numeric fields; reject bool/str/missing/extra/out of range",
    "C3": "legitimate zeros preserved",
    "C4": "request unchanged; non-finite results rejected",
}

# (criterion, id, what the mutant breaks, exact old text, replacement)
MUTANTS = [
    ("C1", "U1", "seconds not converted to hours (original bug)",
     '* (body["duration_s"] / 3600)', '* body["duration_s"]'),
    ("C1", "U2", "watts not converted to kW",
     'body["power_w"] / 1000', 'body["power_w"]'),
    ("C1", "U3", "power_w ignored",
     'body["power_w"] / 1000', '1'),
    ("C1", "U4", "PUE ignored",
     '\n        * body["pue"]\n    )', '\n    )'),
    ("C1", "U5", "intensity ignored (hard-coded 400)",
     'energy * body["intensity_g_kwh"]', 'energy * 400'),
    ("C1", "U6", "carbon reported in kg",
     'energy * body["intensity_g_kwh"]', 'energy * body["intensity_g_kwh"] / 1000'),
    ("C1", "U7", "energy reported in Wh",
     '{"energy_kwh": energy,', '{"energy_kwh": energy * 1000,'),
    ("C1", "U8", "response key renamed",
     '"carbon_g": carbon}', '"carbon": carbon}'),
    ("C2", "V1", "non-dict body not rejected",
     'type(body) is not dict or ', ''),
    ("C2", "V2", "field set not checked",
     ' or set(body) != fields', ''),
    ("C2", "V3", "extra fields allowed",
     'set(body) != fields', 'not fields <= set(body)'),
    ("C2", "V4", "bool accepted as a number",
     'type(v) not in (int, float)', 'not isinstance(v, (int, float))'),
    ("C2", "V5", "value type not checked",
     'type(v) not in (int, float) or ', ''),
    ("C2", "V6", "input finiteness not checked",
     'or not math.isfinite(v)\n               or v < 0', 'or v < 0'),
    ("C2", "V7", "negative values accepted",
     '\n               or v < 0 for', ' for'),
    ("C2", "V8", "OverflowError (huge int) not caught",
     'except OverflowError:', 'except ZeroDivisionError:'),
    ("C2", "V9", "PUE below 1 accepted",
     'if body["pue"] < 1:', 'if False:'),
    ("C3", "Z1", "zero inputs rejected",
     'or v < 0 for', 'or v <= 0 for'),
    ("C3", "Z2", "PUE of exactly 1 rejected",
     'body["pue"] < 1:', 'body["pue"] <= 1:'),
    ("C3", "Z3", "zero carbon rejected",
     'or not math.isfinite(carbon):', 'or not math.isfinite(carbon) or carbon == 0:'),
    ("C4", "R1", "duration_s converted in place (mutates request)",
     '    energy = (\n        body["power_w"] / 1000\n        * (body["duration_s"] / 3600)',
     '    body["duration_s"] /= 3600\n    energy = (\n        body["power_w"] / 1000\n'
     '        * body["duration_s"]'),
    ("C4", "R2", "power_w converted in place (mutates request)",
     '    energy = (\n        body["power_w"] / 1000',
     '    body["power_w"] /= 1000\n    energy = (\n        body["power_w"]'),
    ("C4", "F1", "no result finiteness check",
     'if not math.isfinite(energy) or not math.isfinite(carbon):', 'if False:'),
    ("C4", "F2", "only energy finiteness checked",
     ' or not math.isfinite(carbon):', ':'),
]


def mutate(old, new):
    count = SOURCE.count(old)
    if count != 1:
        raise SystemExit(f"mutant anchor found {count} times, expected 1: {old!r}")
    return SOURCE.replace(old, new)


def run_suite(source, suite):
    """Return None if the suite passes, else the failing test names (or 'fails')."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        (tmp / "carbon_api.py").write_text(source)
        shutil.copy(suite, tmp / suite.name)
        if suite.name.startswith("test_"):
            cmd = [sys.executable, "-m", "unittest", "-v", suite.stem]
        else:
            cmd = [sys.executable, suite.name]
        proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=60)
    if proc.returncode == 0:
        return None
    names = re.findall(r"^(?:FAIL|ERROR): (test_\w+)", proc.stderr, re.M)
    return list(dict.fromkeys(names)) or ["fails (script)"]


def main(argv):
    suites = {"check.py": HERE / "check.py",
              "test_carbon_api.py": HERE / "test_carbon_api.py"}
    for arg in argv:
        label, _, path = arg.partition("=")
        suites[label] = pathlib.Path(path).resolve()

    for label, suite in suites.items():
        if run_suite(SOURCE, suite) is not None:
            raise SystemExit(f"baseline: {label} fails on the unmutated handler")

    print("| Criterion | Mutant | " + " | ".join(suites) + " |")
    print("|---|---|" + "---|" * len(suites))
    survivors = {label: [] for label in suites}
    killers = {}
    for crit, mid, what, old, new in MUTANTS:
        source = mutate(old, new)
        cells = []
        for label, suite in suites.items():
            result = run_suite(source, suite)
            if result is None:
                survivors[label].append(mid)
                cells.append("**missed**")
            else:
                cells.append("caught")
                killers.setdefault(mid, {})[label] = result
        print(f"| {crit} | {mid} {what} | " + " | ".join(cells) + " |")

    print("\nTests that caught each mutant (unittest suites):")
    for crit, mid, *_ in MUTANTS:
        for label, names in killers.get(mid, {}).items():
            if label.endswith(".py") and not label.startswith("test_"):
                continue
            print(f"  {mid} [{label}]: {', '.join(names)}")

    print("\nMissed per suite:")
    for label, ids in survivors.items():
        print(f"  {label}: {len(ids)}/{len(MUTANTS)} missed {' '.join(ids)}")
    for crit, text in CRITERIA.items():
        ids = [m for c, m, *_ in MUTANTS if c == crit]
        unguarded = [m for m in ids if all(m in s for s in survivors.values())]
        print(f"  {crit} ({text}): {len(ids)} mutants, missed by every suite: "
              f"{' '.join(unguarded) or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1:])
