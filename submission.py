import json
def submit(text, limit, send):
    if type(text) is not str or type(limit) is not int or not 0 <= limit <= 4096:
        return 400
    wire = json.dumps(
        {"commitment": text}, ensure_ascii=False, separators=(",", ":")
    )
    try:
        payload = wire.encode("utf-8")
    except UnicodeEncodeError:
        return 400
    if len(payload) > limit:
        return 413
    send(payload)
    return 200
