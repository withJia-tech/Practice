# Challenge 10: can the evaluator spot a valid but unsuitable recommendation?

Files: `evaluation.py` (corrected evaluator), `check.py` (public checks, verbatim),
`counterexample.py` (first attempt), `check_strict.py` (extra checks),
`mutants.py` (runs the check suites against deliberately broken evaluators).

## Where I disagree with the brief

1. **The public checks cannot see three parts of the contract.** Three of nine
   broken evaluators pass `check.py`:
   - one that sends every case the first brief (the scripted model ignores the brief);
   - one that returns failures sorted rather than in fixture order (no expected
     result has more than one failure);
   - one that quietly repairs `" Concert"` to `concert` (the contract says unknown
     IDs fail).

   `check_strict.py` catches all three.
2. **The reference solution falls short of "Python 3.10+".** On 3.10,
   `asyncio.TimeoutError` and `concurrent.futures.TimeoutError` are not the
   built-in `TimeoutError`. A model wrapper that uses either one crashed the whole
   run, which breaks contract items 3 and 4. From 3.11 on they are the same class.
   Fixed by catching all three. With the fix reverted, the new strict check fails
   on 3.10.
3. **The suggested follow-up can't run on today's interface.** It proposes
   changing the audience facts but keeping the IDs. But `model(brief)` never sees
   the audience table, so a model can only answer from memorised labels. If the
   facts in `CASES` change and the model isn't told, a correct model gets marked
   wrong. The follow-up needs the facts passed in, for example
   `model(brief, opportunities)`. In CheckList terms that is a directional test:
   change the facts, and the answer should change with them.

## First attempt (written before running)

**What a pass claims.** `evaluate(model) == []` means that each of the three
fixture briefs was asked once, in order. Each time, the model returned an exact
opportunity ID from that case's human-written acceptable set, without timing out.
It does **not** show live-model quality, correct audience labels, robustness to
reworded briefs, or anything about the performer's decision. It is also only as
strong as the evaluator.

**Two ways an unsuitable recommendation could pass.**

- **H1 (evaluator logic):** it checks whether the ID is a real opportunity, not
  whether it fits the brief.
- **H2 (fixture spec):** the logic is right, but a human wrote a set too wide,
  for example `seniors` copied from `either`.

**Counterexample.** Two mirrored models, always "workshop" and always "concert",
each run on the real fixture and on a fixture with a widened `seniors` set.

| Result | always-workshop | always-concert |
|---|---|---|
| Predicted for H1 | `[]` on both fixtures | `[]` on both fixtures |
| Predicted for H2 | `[]` | `['youth']` |
| Predicted for a correct evaluator | `['seniors']` | `['youth']` |
| **Observed, starter** | `[]` on both fixtures | `[]` on both fixtures |
| **Observed, corrected** | `['seniors']`; `[]` when widened | `['youth']`; `['youth']` when widened |

The starter matched H1, as predicted: its verdict never changed when the fixture
changed. It matched 5 of 7 public expectations, missing exactly the two
wrong-audience cases.

## Evaluator mutation results (`python3 mutants.py`)

| Broken evaluator | Public `check.py` | `check_strict.py` |
|---|---|---|
| Starter: any known ID passes | caught (output) | caught |
| Fixture: `seniors` copied from `either` | caught (output) | caught |
| Fixture: tie forced to `workshop` | caught (output) | caught |
| Stops after the first timeout | caught **only by the call count** | caught |
| Retries once on timeout | caught (crash) | caught |
| Membership checked before type | caught (crash, `TypeError`) | caught |
| Sends every case the first brief | **passes** | caught |
| Returns failures sorted | **passes** | caught |
| Normalises output (strip, lower) | **passes** | caught |

The call-count assertion, which the tutor's record lists as not yet run, now has
been run. It is the only thing in `check.py` that catches the stop-after-timeout bug.

## Reflection: why forcing one tie answer would mislead

When the performer values both audiences equally, "concert" follows the brief
exactly as well as "workshop". A forced answer would mark a correct
recommendation as a failure, so the score would measure agreement with the
fixture author's tie-break rather than audience fit. It would reward a model that
happens to share the author's hidden preference, or always picks the first
option, and penalise one that respects the stated tie. Rankings between models
would then partly reflect a coin flip. It would also hand the benchmark a choice
the performer owns. The "tie forced to workshop" mutant shows this: public check 2
marks a correct model as failing `either`.

## Handoff (three sentences)

The starter evaluator accepted real but wrong opportunities ("workshop" for the
seniors brief, "concert" for the youth brief). It checked the catalogue instead of
each case's acceptable set and matched 5 of 7 public expectations; the corrected
evaluator matches 7 of 7, call counts included, on Python 3.10 to 3.13. No release
argument should rest on a starter pass, and the corrected evaluator supports only
a narrow claim: on three fictional fixtures it rejects wrong-audience picks,
accepts both tie answers, and counts malformed, unknown and timed-out outputs as
failures. Still missing are real outputs from the actual Getai workflow, cases
where the audience facts change (which first needs the facts passed to the model),
confirmation that the human labels are correct, and the observed human usage
behind the 200-user milestone.

## Evidence record

- **Run in this session:**
  - `counterexample.py`, before and after the fix;
  - `check.py` on the starter (fails at the always-workshop check; 5 of 7 when
    tallied in full);
  - `check.py`, `check_strict.py` and `mutants.py` on CPython 3.10.20, 3.11.18,
    3.12.3 and 3.13.18, all passing;
  - the 3.10 library-timeout crash, and the strict check failing with the fix
    reverted.
- **Not established:** behaviour of a real model, the actual workflow, whether the
  labels are correct, third-party client timeouts (which the wrapper must convert),
  a model that hangs, exceptions other than timeouts, reworded briefs, and whether
  three fixtures cover enough.
