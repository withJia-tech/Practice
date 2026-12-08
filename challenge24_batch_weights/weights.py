import math
def validate(scores):
    if type(scores) is not list or not scores:
        raise ValueError("nonempty matrix required")
    if any(type(row) is not list or not row for row in scores):
        raise ValueError("nonempty rows required")
    if any(len(row) != len(scores[0]) for row in scores):
        raise ValueError("ragged matrix")
    if any(type(x) not in (int, float) or not -1000 <= x <= 1000
           for row in scores for x in row):
        raise ValueError("finite scores in [-1000,1000] required")
def softmax(values):
    top = max(values)
    terms = [math.exp(x - top) for x in values]
    return [x / sum(terms) for x in terms]
def weights(scores):
    """request-weights-v1: softmax across each row (one request's candidate
    perspectives). Row i's output depends only on row i."""
    validate(scores)
    return [softmax(row) for row in scores]
if __name__ == "__main__":
    print(weights([[math.log(3), 0], [0, 0]]))
