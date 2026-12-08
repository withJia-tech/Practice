import json
def decode(body):
    if type(body) is not str:
        raise ValueError("text required")
    obj = json.loads(body)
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
