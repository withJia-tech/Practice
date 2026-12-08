from decision_api import handle
VALID = [
    ('{"proposal_id":"p1","choice":"accept"}', "p1", "accept"),
    (' { "choice":"decline", "proposal_id":"p2" } ', "p2", "decline"),
    (r'{"proposal_id":"p3","choice":"override"}', "p3", "override"),
    ('{"proposal_id":"choice choice","choice":"accept"}',
     "choice choice", "accept"),
]
BAD = [
    '{"proposal_id":"p1","choice":"decline","choice":"accept"}',
    '{"proposal_id":"p1","choice":"accept","choice":"accept"}',
    r'{"proposal_id":"p1","choice":"decline","choice":"accept"}',
    '{"proposal_id":"p1","proposal_id":"p2","choice":"accept"}',
    '[]',
    '{',
    '{"proposal_id":"p1","choice":true}',
    '{"proposal_id":"p1","choice":"schedule"}',
    '{"proposal_id":" ","choice":"accept"}',
    '{"proposal_id":"p1","choice":"accept","extra":1}',
    None,
]
for body, pid, choice in VALID:
    state = []
    assert handle(body, state) == 201
    assert state == [{"proposal_id": pid, "choice": choice}]
for body in BAD:
    state = [{"proposal_id": "existing", "choice": "decline"}]
    before = list(state)
    assert handle(body, state) == 400, body
    assert state == before
state = []
assert handle(VALID[0][0], state, enabled=False) == 503
assert state == []
assert handle(VALID[0][0], state) == 201
assert state == [{"proposal_id": "p1", "choice": "accept"}]
print("PASS: valid alternatives, invalid inputs, state and recovery")
