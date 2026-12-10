"""Challenge 24 in the shopping assistant (Getai Arranger), run for real.

Synthetic scenarios, in the vocabulary of Challenge 4's shopping cases
(intents: compare_price, size_advice, ...). One ROW = one shopper's request.
Its COLUMNS = the candidate options the assistant is weighing for that request.
Scores are mock-scorer numbers, not real product data.
"""
import math
from weights import weights, softmax
from weights_starter import weights as starter

def r(row):
    return [round(x, 3) for x in row]

def top(row, names):
    return names[max(range(len(row)), key=row.__getitem__)]

print("1) A neighbour's request flips your pick (and leaks their taste)")
alice = [math.log(3), 0]   # compare_price: "best deal on a kettle" -> [Kettle A, Kettle B]
bob   = [3.0, 0]           # unrelated request: "noise-cancelling headphones" -> [Headphones X, Y]
kettles = ["Kettle A", "Kettle B"]
print("   fix,     Alice alone       ", r(weights([alice])[0]), "->", top(weights([alice])[0], kettles))
print("   fix,     Alice + Bob batch ", r(weights([alice, bob])[0]), "->", top(weights([alice, bob])[0], kettles))
print("   starter, Alice alone       ", r(starter([alice])[0]), "   (row sums to 2)")
print("   starter, Alice + Bob batch ", r(starter([alice, bob])[0]), "->", top(starter([alice, bob])[0], kettles))
print("   column 0 in the starter is just 'first slot': Alice's kettle vs Bob's headphones")

print("\n2) Peak load: a loud neighbour knocks out a quiet shopper (global-max mutant)")
def global_max(scores):
    t = max(max(row) for row in scores)
    out = []
    for row in scores:
        e = [math.exp(x - t) for x in row]
        out.append([x / sum(e) for x in e])
    return out
quiet, loud = [0, 0], [1000, 0]
print("   fix,        quiet shopper in batch ", r(weights([quiet, loud])[0]))
try:
    global_max([quiet, loud])
except ZeroDivisionError as e:
    print("   global_max, quiet shopper in batch  ZeroDivisionError -> 'ranking unavailable'")

print("\n3) One odd request fails the whole batch (v1 validation is batch-scoped)")
dan = [0.5, 1.2, 0.1]      # size_advice: [S, M, L] -- three candidates, not two
batch = [alice, bob, dan]
try:
    weights(batch)
except ValueError as e:
    print(f"   batched: ValueError: {e} -> Alice, Bob AND Dan all 'ranking unavailable'")
for name, req in (("Alice", alice), ("Bob", bob), ("Dan", dan)):
    print(f"   one-per-call, {name:5}", r(weights([req])[0]))

print("\n4) Stock changes: weights move, ratios hold")
two   = weights([[math.log(3), 0]])[0]
three = weights([[math.log(3), 0, 0]])[0]     # Kettle C comes into stock
one   = weights([[math.log(3)]])[0]           # Kettle B and C sell out
print("   2 kettles", r(two), "  A:B =", round(two[0] / two[1], 3))
print("   3 kettles", r(three), "A:B =", round(three[0] / three[1], 3))
print("   1 kettle ", r(one), "        a weight of 1.0 here means 'only option', not 'certain'")

print("\n5) Training (future retriever): in-batch negatives punish duplicate positives")
# Rows = shopper queries, columns = the product each shopper in the batch clicked.
def loss(sim, q):
    return -math.log(softmax(sim[q])[q])
distinct = [[4.0, 0.0],    # Alice -> Kettle A ; Bob -> Headphones X
            [0.0, 4.0]]
dup      = [[4.0, 4.0],    # Alice -> Kettle A ; Frank ("cheap kettle") -> Kettle A too
            [4.0, 4.0]]
print("   Alice's loss, distinct positives ", round(loss(distinct, 0), 4))
print("   Alice's loss, same kettle twice  ", round(loss(dup, 0), 4), "= ln 2: the floor, however good the model")
