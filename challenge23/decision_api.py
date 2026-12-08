import json

CONTRACT_VERSION = "decision-input-v1"

def unique_fields(pairs):
    # Runs on decoded key/value pairs *before* a dict collapses repeats,
    # so `choice` and `ch\u006fice` are both seen as the same name.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result

def decode(body):
    if type(body) is not str:
        raise ValueError("text required")
    try:
        obj = json.loads(body, object_pairs_hook=unique_fields)
    except RecursionError:
        # Deeply nested input is invalid, not a server fault: map to 400.
        raise ValueError("nesting too deep") from None
    if type(obj) is not dict or set(obj) != {"proposal_id", "choice"}:
        raise ValueError("wrong fields")
    if type(obj["proposal_id"]) is not str or not obj["proposal_id"].strip():
        raise ValueError("invalid proposal_id")
    if type(obj["choice"]) is not str or obj["choice"] not in {
        "accept", "override", "decline"
    }:
        raise ValueError("invalid choice")
    return obj
def handle(body, decisions, enabled=True):
    if not enabled:
        return 503
    try:
        item = decode(body)
    except ValueError:
        return 400
    decisions.append(item)
    return 201
if __name__ == "__main__":
    decisions = []
    body = '{"proposal_id":"p1","choice":"decline","choice":"accept"}'
    print(handle(body, decisions), decisions)
