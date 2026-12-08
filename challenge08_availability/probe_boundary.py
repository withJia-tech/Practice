"""H1 vs H2 probe: call the API directly (no adapter), so only H1 can act."""
from variants import starter, reference, shipped

PROBES = [
    # label, clear, busy, honest answer
    ("control: full cover",          [(10, 20)],           [], "feasible"),
    ("H1 probe: gap at minute 14",   [(10, 14), (15, 20)], [], "unknown"),
    ("probe 2: no evidence [19.5,20)", [(10, 19.5)],       [], "unknown"),
]
impls = [("starter", starter), ("reference", reference), ("shipped", shipped)]
print(f"{'probe':34}{'honest':10}" + "".join(f"{n:12}" for n, _ in impls))
for label, clear, busy, honest in PROBES:
    cells = []
    for _, f in impls:
        r = f(10, 20, clear, busy)
        cells.append(f"{r + ('!' if r != honest else ''):12}")
    print(f"{label:34}{honest:10}" + "".join(cells))
print("! = differs from the honest answer")
