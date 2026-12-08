# Challenge 11 — valid response, wrong carbon estimate

## First attempt (written before running anything)

**Claim about units.** `energy_kwh` must be kilowatt-hours:
kW × h × PUE (dimensionless). `carbon_g` must be grams CO2e:
kWh × g/kWh. So `carbon_g / energy_kwh` should always equal
`intensity_g_kwh`, and the reference case 1000 W × 3600 s × PUE 1
must give exactly 1 kWh and 400 g.

**Two explanations for a plausible-looking but wrong estimate**

- **H1, time not converted.** Seconds are multiplied in as if they
  were hours. Every result is 3600× too large.
- **H2, power not converted.** The `/1000` is really doing some other
  job, and watts are multiplied in as if they were kW. Every result
  is 1000× too large.

(If the carbon step itself were wrong, say g vs kg, energy would be
right and only `carbon_g` would be off. The carbon/energy ratio
separates that case from both H1 and H2.)

**Discriminating input and prediction.** Use the reference case
`power_w=1000, duration_s=3600, pue=1, intensity_g_kwh=400`
(the correct answer is 1 kWh / 400 g).

| Hypothesis | Predicted `energy_kwh` | Predicted `carbon_g` |
|---|---|---|
| H1, s treated as h | 3600.0 | 1 440 000.0 |
| H2, W treated as kW | 1000.0 | 400 000.0 |

My expectation from reading `power_w * duration_s * pue / 1000` is
H1: the `/1000` converts W to kW, and nothing converts s to h.

## Run against the starter

`python3 check.py` fails on the first assertion. Actual output for the
reference case: `(200, {'energy_kwh': 3600.0, 'carbon_g': 1440000.0})`.
That matches H1 exactly and rules out H2 (which predicts 1000.0).
`carbon_g / energy_kwh` = 400, so the carbon step is fine.

**Responsible expression:**
`body["power_w"] * body["duration_s"] * body["pue"] / 1000`.
This is W·s / 1000 = kW·s (kilojoules), labelled as kWh. The `/3600`
that turns seconds into hours is missing.

**Smallest correction:** convert each unit before multiplying.

```python
energy = (
    body["power_w"] / 1000          # W -> kW
    * (body["duration_s"] / 3600)   # s -> h
    * body["pue"]
)
```

After the fix, `check.py` passes, `test_carbon_api.py` passes
(12 tests), and the earlier challenge's tests still pass.

## What the public checks can't see

I ran each candidate test against three formulas: the starter, the
fix, and a variant that ignores `power_w`.

| Test | starter | fix | ignores power |
|---|---|---|---|
| public 1 kW × 1 h oracle | FAIL | pass | **pass** |
| public other valid cases | FAIL | pass | **pass** |
| doubling runtime doubles CO2 | **pass** | pass | **pass** |
| split 1000 s + 2600 s sums to 3600 s | **pass** | pass | **pass** |
| oracle 250 W × 2 h × PUE 1.2 × 500 g/kWh → 0.6 kWh / 300 g | FAIL | pass | FAIL |

1. **The suggested next test (split a run, check the parts sum) has
   the same blind spot as the doubling test.** The starter formula
   is linear in duration too, so splitting a run cancels the 3600×
   error in exactly the same way. It does catch a fixed per-call
   offset, but not a scale error.
2. **The public checks never use `power_w` for a valid result.** The
   reference case sets power to 1 kW and PUE to 1, and multiplying
   by 1 changes nothing. No valid case changes power. So a handler
   that drops `power_w` entirely passes every public check.
   `test_carbon_api.py` adds an absolute oracle where no input is 1
   (250 W, 2 h, PUE 1.2, 500 g/kWh), plus a 1 W × 1 s = 1 J anchor.

## Reflection

*Why can "doubling runtime doubles emissions" pass when every estimate
is wrong?* The bug multiplies every output by the same constant
(3600). A proportionality test compares two outputs from the same
handler, so that constant appears on both sides and cancels. Only a
test whose expected value comes from outside the code, such as a
physical definition worked by hand, pins down absolute magnitude and
units. Any check that compares outputs with each other (scaling,
additivity, carbon/energy ratio) can only confirm the *shape* of the
formula.

## Handoff

- **Failure.** `estimate()` returned well-formed 200 responses with
  `energy_kwh` and `carbon_g` 3600× too large. It multiplied W by s
  and divided by 1000, which gives kJ, but labelled the result kWh.
  The seconds-to-hours step was missing.
- **Evidence.** The prediction was written before the run and
  matched exactly (3600.0 kWh / 1 440 000 g for 1 kW × 1 h). After the
  fix, `check.py` passes, and `test_carbon_api.py` passes 12 of 12.
  The same tests fail against the starter (3 failures) and against a
  power-ignoring variant (5 failures).
- **Implication.** Any number this handler produced before the fix is
  3600× too high, and the scale-only checks passing gave false
  confidence. Comparisons between runs from the same handler kept
  the right ranking and ratios, but every absolute figure (a reported
  total, or a comparison with an outside benchmark) is wrong.
- **Local release decision.** Accept the bounded correction: a
  one-expression change, with all supplied checks plus the absolute
  oracles passing. Do **not** treat `check.py` alone as sufficient for
  future changes. It cannot detect a dropped `power_w`, so
  `test_carbon_api.py` should run alongside it.
- **Remaining uncertainty.** Inputs are caller-supplied assumptions.
  Real power attribution, provider PUE, grid intensity at run time,
  hardware manufacturing and network emissions are all outside this
  model and unverified. Floating-point results are exact for the
  public cases but compared with `isclose` elsewhere. Very small
  inputs can underflow to 0, which goes untested. The starter,
  checks and reference solution were supplied, so this run does not
  assess independent transfer.

Record: #11 · Green Algorithms (2021) · energy-to-carbon · failure:
seconds used as hours (×3600) · also found: public oracle blind to
`power_w`; split-additivity test blind to scale errors.
