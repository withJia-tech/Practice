# Evaluation roadmap

Each phase's claim is written here **before** it is built. A claim chosen after
the results are seen can be bent to fit them. Changing a claim after a phase
has started is a new evaluation and is stated as one (see `CLAUDE.md`).

Status: phase 1 done. Phase 3 built; D1 to D4 approved by the project owner on 10 Dec 2026.

## The rule every phase follows

State the claim, then choose the split that tests it:

- A claim about **unseen** groups keeps each group whole on one side.
- A claim about **seen** groups splits each group by time: earlier for training,
  later for testing.
- A random split within a group matches neither and is never used.

## Phases

| Phase | Claim | Group | Split | Mirrors (public example) | Data needed | Status |
|---|---|---|---|---|---|---|
| 1 | Works on new shopping sessions | Session | Whole sessions held out | n/a | session ID | Done: `data/test_sessions.txt`, `docs/evaluation-claim.md` |
| 3 | Given the first *k* turns of an unseen session, predicts later intents | Session | Held-out sessions; first *k* turns revealed, the rest predicted | Spotify Sequential Skip Prediction (first half of a listening session given, second half predicted) | turn order | Built: `phase3.py`, `test_phase3.py`; results in `docs/evaluation-claim.md` |
| 2 | Personalises for new users from little data | User | Held-out users; first *k* sessions revealed, the rest predicted; *k* = 0 is cold start | Spotify Million Playlist Dataset (playlist continuation from seed tracks, some title only) | user ID, order across sessions | Needs timestamps |
| 4 | Improves for returning users over time | User, seen allowed | Each user's latest session held out; repeated across time windows to see drift | Netflix Prize (held-out ratings were each user's most recent) | timestamps | Needs timestamps |
| 5 | Stays reliable when retrained on its own traffic | Traffic slice | A slice of traffic the model does not influence is the test set | General recommender practice for feedback loops | real traffic | Not possible in the prototype |

Phase 3 comes before phase 2 on purpose. It builds the reveal-first-*k* split
and its checks on data we already have; phase 2 reuses them with the group key
changed from session to user.

Details of the public examples are recalled, not checked against their official
pages. Check before citing them.

## Phase 3: decisions

| ID | Decision | Proposal | Approved by |
|---|---|---|---|
| D1 | What is predicted | The intent of each later turn in the session | Project owner, 10 Dec 2026 |
| D2 | Values of *k* | 1 and 2 turns revealed | Project owner, 10 Dec 2026 |
| D3 | Claim wording | "Given the first *k* turns of an unseen session, predicts later intents; sessions disjoint, users may overlap." | Project owner, 10 Dec 2026 |
| D4 | Intent never changes within a synthetic session (resolved) | Let intent change within a session with some probability, and reveal only the text of revealed turns, not their labels | Project owner, 10 Dec 2026 |

**Why D4 was needed.** In `leakage_demo.make_cases`, every turn in a session
has the same intent. If revealed turns carry their labels, copying the last
revealed intent scores 100% and the phase measures nothing. Real visits can
contain more than one intent; the synthetic data cannot.

**Sample size at the frozen test sessions** (12 sessions). The estimate was
made on phase 1 data before the build; the actual phase 3 data has its own
session lengths:

| *k* | Estimate (`make_cases`) | Actual (`phase3.make_turns`) |
|---|---|---|
| 1 | 31 turns from 12 sessions | 23 turns from 12 sessions |
| 2 | 19 turns from 9 sessions | 11 turns from 7 sessions |

Sessions with *k* or fewer turns drop out at that *k*. Numbers this small give
wide uncertainty, so results are reported with session-level confidence
intervals.

## Checks every phase must add

1. **Contract tests** for its split: no group on both sides when the claim says
   unseen; nothing from turn or session *k* onward appears in what is revealed.
2. **Baselines reported beside the model:** most-popular answer, and for phases
   2 to 4, copy-the-last-revealed answer. A model that cannot beat these has
   learned nothing useful.
3. **Results by segment,** not only the average: users or sessions with little
   history, and rare products (the long tail).
4. **Group counts beside every score:** sessions or users, not only cases.
5. **A written claim beside every result,** updated in `docs/evaluation-claim.md`.

## Who decides what

- An agent may propose claims, splits, checks and segments, and point out gaps.
- A person approves each phase's claim and group unit, signs the table above,
  and approves any change to frozen test membership.
- No model chooses which users or sessions go in a test set.

## Limits that apply to every phase

- **Synthetic data shows that the testing setup is rigorous, not that
  personalisation works.** Any pattern in it was put there by the generator.
- **Session and user IDs are taken on trust.**
- **Retraining on the model's own traffic** (phase 5) makes later data depend on
  the model, so earlier test sets stop being independent of it.
