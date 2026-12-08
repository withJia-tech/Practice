import json
from submission import submit
def check(submit):
    fixtures = [
        ("", 17), ("A", 18), ("你", 20), ("🙂", 21),
        ('"', 19), ("\n", 19), ("é", 20), ("é", 19),
    ]
    for text, size in fixtures:
        sent = []
        assert submit(text, size, sent.append) == 200
        assert len(sent) == 1 and type(sent[0]) is bytes
        assert len(sent[0]) == size
        assert json.loads(sent[0].decode("utf-8")) == {"commitment": text}
        sent = []
        result = submit(text, size - 1, sent.append)
        assert (result, sent) == (413, []), (text, result, sent)
    for text, limit in [
        (None, 30), ("A", True), ("A", -1),
        ("A", 4097), ("\ud800", 30), ("A", 1.5),
    ]:
        sent = []
        assert submit(text, limit, sent.append) == 400
        assert sent == []
    sent = []
    assert submit("你", 19, sent.append) == 413
    assert submit("你", 20, sent.append) == 200
    assert len(sent) == 1
    assert json.loads(sent[0]) == {"commitment": "你"}
    print("16 boundary checks + 6 invalid inputs + recovery passed")
check(submit)
