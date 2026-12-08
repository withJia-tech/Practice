CASES = [
    ("youth", "Prioritise reaching young performers.",
     frozenset({"workshop"})),
    ("seniors", "Prioritise reaching senior residents.",
     frozenset({"concert"})),
    ("either", "Either audience fits equally well.",
     frozenset({"workshop", "concert"})),
]
def evaluate(model):
    failures = []
    for case_id, brief, allowed in CASES:
        try:
            choice = model(brief)
        except TimeoutError:
            failures.append(case_id)
            continue
        if type(choice) is not str or choice not in {"workshop", "concert"}:
            failures.append(case_id)
    return failures
