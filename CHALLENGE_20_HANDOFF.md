# Challenge 20 — request-size contract (handoff)

**Invariant:** `send` is called only with the exact UTF-8 bytes of `{"commitment": text}`
(compact, `ensure_ascii=False`), and only when `len(those bytes) <= limit`.

| | Result (Python 3.13.18) |
|---|---|
| Before (`len(wire)`) | FAIL: `('你', 200, [b'{"commitment":"\xe4\xbd\xa0"}'])`. A 20-byte body was sent at limit 19 |
| After (`len(payload)`) | PASS: 16 boundary checks + 6 invalid inputs + recovery |
| Stretch `'Meet 明天 🙂"'` | Predicted 35 B by hand (17+4+1+6+1+4+2); limit 35 → 200, round-trip intact; 34 → 413, nothing sent |
| Truncate-to-fit repair | Fits the cap but rejected by the round-trip check (`"A"` sent as `""`) |

## Five-line handoff
1. **Failure:** the guard measured code points of the serialized string, not the bytes handed to the adapter.
2. **Evidence:** the starter returned 200 and sent 20 bytes for `你` at limit 19; after the one-line fix, all public checks pass, the 413 path records zero sends, and the corrected limit delivers one intact body.
3. **User implication:** non-ASCII commitments (CJK, emoji, accented text) could exceed the agreed byte budget downstream. The cap was off by up to 3 bytes per character.
4. **Decision:** RELEASE the local candidate (all contract checks pass). This is not a production change.
5. **Remaining uncertainty:** we haven't verified the real adapter's limit unit (bytes vs. tokens), how it handles headers or framing, or its live integration, authentication or retention behaviour. This was assistant-executed; no learner attempt has been assessed.
