import math


def pair_loss(logit, label):
    """Sigmoid pair loss L(s, y) = log(1 + exp(-y*s)), computed stably.

    Uses the identity log(1+e^x) = max(x, 0) + log1p(e^-|x|), which never
    exponentiates a positive number (no overflow) and keeps tiny losses
    (e.g. ~e^-40) instead of rounding 1 + e^x to 1. No clipping.
    """
    if (type(logit) not in (int, float) or not -1000 <= logit <= 1000
        or type(label) is not int or label not in (-1, 1)):
        raise ValueError("invalid logit or label")
    x = -label * logit
    return max(x, 0) + math.log1p(math.exp(-abs(x)))
