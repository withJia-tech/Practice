def assess(predicted, actual):
    if (type(predicted) is not list or type(actual) is not list
        or not predicted or len(predicted) != len(actual)
        or any(type(x) is not int or not 0 <= x <= 1000
               for x in predicted + actual)):
        raise ValueError("invalid cost vectors")
    chosen = min(range(len(predicted)), key=predicted.__getitem__)
    realized = actual[chosen]  # consequence comes from outcome data, not the estimate
    return chosen, realized, realized - min(actual)
