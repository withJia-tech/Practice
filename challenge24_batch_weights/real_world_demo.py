"""Three real-world patterns, shown with the same softmax as weights.py.

1. TRAINING with in-batch negatives (Spotify podcast search; CLIP):
   a query's loss DEPENDS on who else is in the batch -- by design.
2. SERVING a ranking (Spotify home shelves; Netflix artwork pick):
   a member's weights must NOT depend on who else is in the batch.
3. SAMPLED / EXPANDED candidate sets (Netflix foundation model's sampled
   softmax): adding candidates legitimately shrinks every weight, but the
   ratios between existing candidates stay fixed.
"""
import math
from weights import weights, softmax

def show(title, value):
    print(f"{title:58} {value}")

# 1. In-batch negatives: similarity matrix S[q][e], row q's positive is e == q.
#    The loss for query 0 is -log softmax(row 0)[0], over the episodes in the batch.
def in_batch_loss(sim, q):
    return -math.log(softmax(sim[q])[q])

small = [[2.0, 0.0],
         [0.0, 2.0]]
bigger = [[2.0, 0.0, 1.9],          # a third pair joins; its episode looks
          [0.0, 2.0, 0.0],          # a lot like query 0's -> a hard negative
          [1.9, 0.0, 2.0]]
print("1) training, in-batch negatives (coupling is intended)")
show("   loss for query 0, batch of 2", round(in_batch_loss(small, 0), 4))
show("   loss for query 0, batch of 3 (hard negative joins)", round(in_batch_loss(bigger, 0), 4))

# 2. Serving: each member's row is that member's candidates. Batch must not matter.
alice = [math.log(3), 0]            # e.g. two artworks for one title
batch = [alice, [1000, 0], [0, 0]]
print("\n2) serving (coupling is a bug)")
show("   alice alone", weights([alice])[0])
show("   alice batched with two other members", weights(batch)[0])

# 3. Adding a candidate changes the question: weights shrink, ratios hold.
two = weights([[math.log(3), 0]])[0]
three = weights([[math.log(3), 0, 0]])[0]
print("\n3) candidate set grows (coupling is legitimate, ratios hold)")
show("   2 candidates", [round(x, 4) for x in two])
show("   3 candidates", [round(x, 4) for x in three])
show("   ratio cand0/cand1, before -> after", f"{two[0]/two[1]:.4f} -> {three[0]/three[1]:.4f}")
