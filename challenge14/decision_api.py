def decide(store, principal, body):
    if type(principal) is not str or not principal.strip():
        return 401
    if (type(body) is not dict or
        not {"id", "action"} <= set(body) <= {"id", "action", "owner"} or
        type(body["id"]) is not str or
        type(body["action"]) is not str or
        body["action"] not in ("accept", "override", "decline")):
        return 400
    record = store.get(body["id"])
    if record is None:
        return 404
    actor = principal  # verified identity only; body["owner"] is ignored
    if record["owner"] != actor:
        return 403
    record["decision"] = body["action"]
    return 200
