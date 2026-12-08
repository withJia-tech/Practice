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
    validate(scores)
    columns = [softmax(list(col)) for col in zip(*scores)]
    return [list(row) for row in zip(*columns)]
if __name__ == "__main__":
    print(weights([[math.log(3), 0], [0, 0]]))
