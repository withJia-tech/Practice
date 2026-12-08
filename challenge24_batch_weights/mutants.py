"""Run the public checker (byte-for-byte unchanged) and my extra checks
against the fix and several deliberately wrong implementations.
Each variant is written as weights.py into its own temp dir, so
check_weights.py imports it exactly as it would the real module."""
import pathlib, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
starter = (HERE / "weights_starter.py").read_text()
HEAD = starter.split("def weights(scores):")[0]   # imports, validate, softmax

BODIES = {
    "fix (row softmax)": """
def weights(scores):
    validate(scores)
    return [softmax(row) for row in scores]
""",
    "starter (column softmax)": None,   # use the starter file verbatim
    "uniform": """
def weights(scores):
    validate(scores)
    return [[1 / len(row)] * len(row) for row in scores]
""",
    "global_max shift": """
def weights(scores):
    validate(scores)
    top = max(max(r) for r in scores)
    out = []
    for row in scores:
        terms = [math.exp(x - top) for x in row]
        out.append([t / sum(terms) for t in terms])
    return out
""",
    "shift_by_min": """
def weights(scores):
    validate(scores)
    out = []
    for row in scores:
        lo = min(row)
        terms = [math.exp(x - lo) for x in row]
        out.append([t / sum(terms) for t in terms])
    return out
""",
    "no_shift": """
def weights(scores):
    validate(scores)
    out = []
    for row in scores:
        terms = [math.exp(x) for x in row]
        out.append([t / sum(terms) for t in terms])
    return out
""",
}

def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode == 0:
        return "PASS"
    last = (p.stderr.strip().splitlines() or ["?"])[-1]
    return "FAIL  " + last[:60]

print(f"{'variant':26} {'public check_weights.py':40} extra checks")
for name, body in BODIES.items():
    with tempfile.TemporaryDirectory() as d:
        src = starter if body is None else HEAD + body
        pathlib.Path(d, "weights.py").write_text(src)
        for f in ("check_weights.py", "check_weights_extra.py"):
            shutil.copy(HERE / f, d)
        pub = run([sys.executable, "check_weights.py"], d)
        ext = run([sys.executable, "check_weights_extra.py"], d)
    print(f"{name:26} {pub:40} {ext}")
