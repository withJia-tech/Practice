"""Checks built to disprove the claim "the shipped API never says feasible
without evidence for every instant". Run: python3 adversarial_check.py

Stdlib only. Deterministic (fixed seeds). Asserts on the shipped API; reports
the starter and the brief's reference fix for comparison.
"""
import random

from variants import reference, shipped, starter

IMPLS = [("starter", starter), ("reference", reference), ("shipped", shipped)]


# --- Independent oracle -------------------------------------------------------
# A different algorithm from the sweep: split [start, end) at every evidence
# endpoint. Coverage is constant on each open piece, so testing one midpoint
# per piece is exact for any real endpoints (and a covered open piece (p, q)
# implies p itself is covered, because no interval endpoint lies inside it).
def oracle(start, end, clear, busy):
    if any(a < end and start < b for a, b in busy):
        return "conflict"
    cuts = sorted({start, end, *(x for iv in clear for x in iv if start < x < end)})
    for p, q in zip(cuts, cuts[1:]):
        mid = (p + q) / 2
        if not any(a <= mid < b for a, b in clear):
            return "unknown"
    return "feasible"


# --- 1. Public labels, every implementation -----------------------------------
PUBLIC = [
    ("one response",       [(10, 20)],           [],         "feasible"),
    ("one minute missing", [(10, 14), (15, 20)], [],         "unknown"),
    ("split response",     [(15, 20), (10, 15)], [],         "feasible"),
    ("busy overrides gap", [],                   [(19, 21)], "conflict"),
    ("busy touches end",   [(10, 20)],           [(20, 25)], "feasible"),
    ("retrieval failed",   [],                   [],         "unknown"),
    ("duplicate evidence", [(10, 15)] * 2,       [],         "unknown"),
]
print("1. Public labels (matched / 7)")
for name, f in IMPLS:
    ok = sum(f(10, 20, c, b) == e for _, c, b, e in PUBLIC)
    print(f"   {name:10} {ok}/7")
assert all(shipped(10, 20, c, b) == e for _, c, b, e in PUBLIC)
assert all(oracle(10, 20, c, b) == e for _, c, b, e in PUBLIC)   # oracle sanity


# --- 2. Differential test against the oracle ----------------------------------
def random_case(rng, step):
    start = rng.randrange(0, 30)
    end = start + rng.randrange(1, 16)
    def interval():
        a = rng.randrange(-4, 100) * step
        return (a, a + rng.randrange(1, 40) * step)
    clear = [interval() for _ in range(rng.randrange(0, 5))]
    busy = [interval() for _ in range(rng.random() < 0.2)]
    return start, end, clear, busy

print("\n2. Differential vs oracle, 20,000 random cases per regime")
print(f"   {'regime':24}" + "".join(f"{n:>16}" for n, _ in IMPLS) + "   (wrong / of which false feasible)")
for regime, step, seed in [("integer endpoints", 1, 8), ("half-minute endpoints", 0.5, 9)]:
    rng = random.Random(seed)
    cases = [random_case(rng, step) for _ in range(20_000)]
    truth = [oracle(*c) for c in cases]
    cells = []
    for name, f in IMPLS:
        got = [f(*c) for c in cases]
        wrong = sum(g != t for g, t in zip(got, truth))
        false_ok = sum(g == "feasible" != t for g, t in zip(got, truth))
        cells.append(f"{wrong:>9} / {false_ok:<4}")
        if name == "shipped":
            assert wrong == 0, f"shipped disagrees with oracle ({regime})"
    print(f"   {regime:24}" + "".join(cells))
    print(f"   {'':24}oracle: feasible={truth.count('feasible')} unknown={truth.count('unknown')}"
          f" conflict={truth.count('conflict')}")


# --- 3. Metamorphic: equivalent evidence must not change the answer ----------
def split_reorder_duplicate(rng, clear):
    out = []
    for a, b in clear:                       # split at a random interior point
        if b - a >= 1:
            m = a + rng.randrange(1, int((b - a) * 2) + 1) / 2
            out += [(a, m), (m, b)] if m < b else [(a, b)]
        else:
            out.append((a, b))
    if out:
        out.append(rng.choice(out))          # duplicate one piece
    rng.shuffle(out)                         # reorder
    return out

rng = random.Random(10)
n = 20_000
for _ in range(n):
    start, end, clear, busy = random_case(rng, rng.choice([1, 0.5]))
    before = shipped(start, end, clear, busy)
    after = shipped(start, end, split_reorder_duplicate(rng, clear), busy)
    assert before == after, (start, end, clear, busy, before, after)
print(f"\n3. Metamorphic: split + duplicate + shuffle left the shipped answer"
      f" unchanged in {n:,}/{n:,} cases")


# --- 4. Proposal validation (contract row 1) ---------------------------------
bad = [(10, 10), (20, 10), (-1, 5), (0, 1441), (True, 20), (10, True),
       (False, True), (10.0, 20), ("10", 20), (None, 20)]
for s, e in bad:
    try:
        shipped(s, e, [(0, 1440)], [])
    except ValueError:
        continue
    raise AssertionError(f"accepted invalid proposal {(s, e)!r}")
assert shipped(0, 1440, [(0, 1440)], []) == "feasible"          # full-day edge
print(f"\n4. Validation: {len(bad)}/{len(bad)} invalid proposals raised ValueError;"
      " [0, 1440) accepted")


# --- 5. Paged provider: page 1 ok, page 2 fails (prediction in PREDICTION.md) --
EVENTS, WINDOW, PAGE = [(30, 40), (60, 70), (100, 110), (130, 140)], (0, 200), 2

def fetch(token, fail_token):
    if token == fail_token:
        raise ConnectionError("page fetch failed")
    nxt = token + 1 if (token + 1) * PAGE < len(EVENTS) else None
    return EVENTS[token * PAGE:(token + 1) * PAGE], nxt

def complement(busy, lo, hi):
    out, cursor = [], lo
    for a, b in sorted(busy):
        if a > cursor:
            out.append((cursor, min(a, hi)))
        cursor = max(cursor, b)
    return out + ([(cursor, hi)] if cursor < hi else [])

def naive_adapter(fail_token):
    busy, token = [], 0
    while token is not None:
        try:
            page, token = fetch(token, fail_token)
        except ConnectionError:
            break                                   # mistaken for "no more results"
        busy += page
    return complement(busy, *WINDOW), busy

def careful_adapter(fail_token):
    busy, token = [], 0
    while token is not None:
        try:
            page, token = fetch(token, fail_token)
        except ConnectionError:                     # later events start >= last seen start
            horizon = busy[-1][0] if busy else WINDOW[0]
            return complement(busy, WINDOW[0], horizon), busy
        busy += page
    return complement(busy, *WINDOW), busy

PROPOSALS = [((100, 110), "conflict"), ((115, 125), "feasible"),
             ((45, 55), "feasible"), ((65, 75), "conflict")]
print("\n5. Paged provider, page 2 fails  (truth | naive adapter | careful adapter)")
for fail_token, label in [(1, "page 2 fails"), (None, "no failure (control)")]:
    for (s, e), truth in PROPOSALS:
        n_clear, n_busy = naive_adapter(fail_token)
        c_clear, c_busy = careful_adapter(fail_token)
        naive = {name: f(s, e, n_clear, n_busy) for name, f in IMPLS}
        careful = shipped(s, e, c_clear, c_busy)
        assert len(set(naive.values())) == 1          # API choice is irrelevant here
        nv = naive["shipped"]
        mark = "  <-- FALSE feasible (H2)" if nv == "feasible" != truth else ""
        if fail_token is None:
            assert nv == careful == truth
        else:
            assert careful in (truth, "unknown")      # careful never overclaims
        print(f"   {label:22}[{s:>3},{e:>3})  {truth:9}| {nv:9}| {careful:9}{mark}")
print("   starter, reference and shipped APIs agreed on every naive-adapter row")

print("\nAdversarial checks passed")
