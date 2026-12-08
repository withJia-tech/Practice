def apply_batch(store, body):
    if type(body) is not list or not body:
        return 400
    seen = set()
    for item in body:
        if (type(item) is not dict or set(item) != {"id", "decision"}
            or type(item["id"]) is not str or not item["id"]
            or type(item["decision"]) is not str
            or item["decision"] not in {"accept", "override", "decline"}
            or item["id"] in seen):
            return 400
        key = item["id"]
        if key not in store:
            return 404
        seen.add(key)
        store[key] = item["decision"]
    return 200
