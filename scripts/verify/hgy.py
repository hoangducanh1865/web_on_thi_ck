"""Numeric answers for the Hệ gợi ý (IT4613) bank. Tables are copied from the slides.

Decks: materials/hgy/slides/L2 (neighbourhood CF, MF), L3 (WMF, BPR, LightGCN), L5 (knowledge
based), L6 (association rules), L7 (hybrids), L8 (evaluation), L9 (news), L10 (contrastive).
"""

import math
from itertools import combinations

# L2 p12: ratings for Item1..Item5; Alice has not rated Item5.
RATINGS = {
    "Alice": [5, 3, 4, 4, None],
    "User1": [3, 1, 2, 3, 3],
    "User2": [4, 3, 4, 3, 5],
    "User3": [3, 3, 1, 5, 4],
    "User4": [1, 5, 5, 2, 1],
}


def mean(xs):
    return sum(xs) / len(xs)


def pearson(a, b):
    """L2 p14, with each user's mean taken over the co-rated items (gives the slide's 0.85)."""
    both = [i for i in range(5) if RATINGS[a][i] is not None and RATINGS[b][i] is not None]
    ra, rb = [RATINGS[a][i] for i in both], [RATINGS[b][i] for i in both]
    ma, mb = mean(ra), mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra)) * math.sqrt(sum((y - mb) ** 2 for y in rb))
    return num / den


def user_mean(u):
    return mean([r for r in RATINGS[u] if r is not None])


def user_based(a, item, sims):
    """L2 p17: mean(a) + sum sim * (r_b,p - mean(b)) / sum sim, neighbour means over all ratings."""
    num = sum(s * (RATINGS[b][item] - user_mean(b)) for b, s in sims.items())
    return user_mean(a) + num / sum(sims.values())


def adjusted_cosine(i, j):
    """L2 p21: users who rated both items, ratings centred by each user's mean rating."""
    users = [u for u, r in RATINGS.items() if r[i] is not None and r[j] is not None]
    di = [RATINGS[u][i] - user_mean(u) for u in users]
    dj = [RATINGS[u][j] - user_mean(u) for u in users]
    num = sum(x * y for x, y in zip(di, dj))
    return num / (math.sqrt(sum(x * x for x in di)) * math.sqrt(sum(y * y for y in dj)))


def item_based(pairs):
    """L2 p22: sum sim(i, p) * r_u,i / sum sim(i, p) over the items u rated."""
    return sum(s * r for s, r in pairs) / sum(s for s, _ in pairs)


def sigmoid(x):
    return 1 / (1 + math.exp(-x))


# L5 p11 camera catalogue and p20-21 utility table: (quality sum, economy sum) per product.
CAMERAS = {
    "P1": dict(price=148, mpix=8.0, zoom=4, lcd=2.5, movies=False, sound=False, waterproof=True),
    "P2": dict(price=182, mpix=8.0, zoom=5, lcd=2.7, movies=True, sound=True, waterproof=False),
    "P3": dict(price=189, mpix=8.0, zoom=10, lcd=2.5, movies=True, sound=True, waterproof=False),
    "P4": dict(price=196, mpix=10.0, zoom=12, lcd=2.7, movies=True, sound=False, waterproof=True),
    "P5": dict(price=151, mpix=7.1, zoom=3, lcd=3.0, movies=True, sound=True, waterproof=False),
    "P6": dict(price=199, mpix=9.0, zoom=3, lcd=3.0, movies=True, sound=True, waterproof=False),
    "P7": dict(price=259, mpix=10.0, zoom=3, lcd=3.0, movies=True, sound=True, waterproof=False),
    "P8": dict(price=278, mpix=9.1, zoom=10, lcd=3.0, movies=True, sound=True, waterproof=True),
}
SCORES = {
    "price": (lambda v: v <= 250, (5, 10), (10, 5)),
    "mpix": (lambda v: v <= 8, (4, 10), (10, 6)),
    "zoom": (lambda v: v <= 9, (6, 9), (10, 6)),
    "lcd": (lambda v: v <= 2.7, (6, 10), (9, 5)),
    "movies": (lambda v: v, (10, 7), (3, 10)),
    "sound": (lambda v: v, (10, 8), (7, 10)),
    "waterproof": (lambda v: v, (10, 6), (8, 10)),
}


def dimension_sums(product):
    quality = economy = 0
    for attr, (low, yes, no) in SCORES.items():
        q, e = yes if low(CAMERAS[product][attr]) else no
        quality, economy = quality + q, economy + e
    return quality, economy


def utility(product, w_quality, w_economy):
    q, e = dimension_sums(product)
    return w_quality * q + w_economy * e


def select(**criteria):
    return [p for p, a in CAMERAS.items() if all(test(a[k]) for k, test in criteria.items())]


# L6 p9: market-basket transactions.
BASKETS = [
    {"Bread", "Milk"},
    {"Bread", "Diaper", "Beer", "Eggs"},
    {"Milk", "Diaper", "Beer", "Coke"},
    {"Bread", "Milk", "Diaper", "Beer"},
    {"Bread", "Milk", "Diaper", "Coke"},
]


def count(itemset):
    return sum(1 for t in BASKETS if set(itemset) <= t)


def support(itemset):
    return count(itemset) / len(BASKETS)


def confidence(lhs, rhs):
    return count(set(lhs) | set(rhs)) / count(lhs)


def frequent(k, minsup_count):
    items = sorted(set().union(*BASKETS))
    return [c for c in combinations(items, k) if count(c) >= minsup_count]


# L7 p11 and p13: two recommenders' scores for Item1..Item5; Alice bought Item1 and Item4.
REC1 = [0.5, 0, 0.3, 0.1, 0]
REC2 = [0.8, 0.9, 0.4, 0, 0]


def weighted(b1, b2):
    return [b1 * x + b2 * y for x, y in zip(REC1, REC2)]


def weighted_mae(b1, b2, bought=(0, 3)):
    scores = weighted(b1, b2)
    return mean([abs(scores[i] - 1) for i in bought])


# L8 metrics.
def f1(p, r):
    return 2 * p * r / (p + r)


def recall_at_k(users):
    """L8 p12: mean over users of TP_u / min(P_u, K)."""
    return mean([tp / min(p, k) for tp, p, k in users])


def mrr(first_hits):
    return mean([1 / k for k in first_hits])


def ndcg(hits, k):
    """L8 p21: binary relevance; IDCG puts the h hits at the top."""
    dcg = sum(1 / math.log2(r + 1) for r in hits if r <= k)
    idcg = sum(1 / math.log2(i + 1) for i in range(1, len(hits) + 1))
    return dcg / idcg


def average_precision(hits):
    """L8 p24: mean of the precision after each hit."""
    return mean([(n + 1) / r for n, r in enumerate(sorted(hits))])


def rankscore(hits, relevant, alpha):
    """L8 p19: sum 2^-(rank-1)/alpha over hits, divided by the best value for |T| items."""
    got = sum(2 ** (-(r - 1) / alpha) for r in hits)
    best = sum(2 ** (-(i - 1) / alpha) for i in range(1, relevant + 1))
    return got / best


def mae(pred, real):
    return mean([abs(p - r) for p, r in zip(pred, real)])


def rmse(pred, real):
    return math.sqrt(mean([(p - r) ** 2 for p, r in zip(pred, real)]))


def news_click_prob(pos, negs):
    """L9 p25: softmax of the clicked news score over the K+1 sampled news."""
    return math.exp(pos) / (math.exp(pos) + sum(math.exp(s) for s in negs))


CASES = {
    "hgy-cf-01": round(pearson("Alice", "User1"), 6),
    "hgy-cf-02": round(pearson("Alice", "User4"), 6),
    "hgy-cf-03": user_based("Alice", 4, {"User1": 0.85, "User2": 0.71}),
    "hgy-cf-04": adjusted_cosine(0, 4),
    "hgy-cf-05": item_based([(0.80, 5), (0.40, 4)]),
    "hgy-cf-06": 1.2 * 2.0 + 0.5 * -1.0,
    "hgy-cfadv-01": 1 + 40 * 0.7,
    "hgy-cfadv-02": sigmoid(2.0 - 0.5),
    "hgy-cfadv-03": 1 / (math.sqrt(4) * math.sqrt(9)),
    "hgy-kb-01": ", ".join(select(price=lambda v: v < 200, waterproof=lambda v: v)),
    "hgy-kb-02": max(CAMERAS, key=lambda p: utility(p, 0.3, 0.7)),
    "hgy-kb-03": utility("P4", 0.3, 0.7),
    "hgy-session-01": support({"Bread", "Diaper"}),
    "hgy-session-02": confidence({"Diaper"}, {"Beer"}),
    "hgy-session-03": confidence({"Bread", "Milk"}, {"Diaper"}),
    "hgy-session-04": 2**5 - 2,
    "hgy-session-05": len(frequent(2, 3)),
    "hgy-session-06": 30 / (400**0.5 * 120),
    "hgy-hybrid-01": weighted(0.3, 0.7)[0],
    "hgy-hybrid-02": "Item" + str(1 + max(range(5), key=lambda i: weighted(0.1, 0.9)[i])),
    "hgy-hybrid-03": weighted_mae(0.2, 0.8),
    "hgy-eval-01": f1(4 / 10, 4 / 8),
    "hgy-eval-02": recall_at_k([(2, 3, 5), (3, 10, 5)]),
    "hgy-eval-03": mrr([2, 1, 4]),
    "hgy-eval-04": ndcg([1, 3], 5),
    "hgy-eval-05": average_precision([1, 3, 5]),
    "hgy-eval-06": rmse([3.5, 3, 4, 3], [4, 3, 5, 2]),
    "hgy-eval-07": 1 - 50_000 / (2_000 * 1_000),
    "hgy-eval-08": rankscore([1, 3], 2, 2),
    "hgy-eval-09": 20 / (140 + 20),
    "hgy-news-01": news_click_prob(2.0, [1.0, 0.0, 0.0]),
    "hgy-news-02": 236_344 / 5_843_444,  # L9 p10: positive share of MIND small training samples
    "hgy-cl-01": 2 * 128 - 2,
}

# The slides' own worked values.
assert round(pearson("Alice", "User1"), 2) == 0.85 and round(pearson("Alice", "User4"), 2) == -0.79
assert round(adjusted_cosine(0, 4), 2) == 0.80
assert round(user_based("Alice", 4, {"User1": pearson("Alice", "User1"), "User2": pearson("Alice", "User2")}), 2) == 4.87
assert [round(utility(p, 0.8, 0.2), 1) for p in ("P1", "P8")] == [45.8, 63.8]
assert round(utility("P1", 0.4, 0.6), 1) == 55.4 and dimension_sums("P8") == (69, 43)
assert select(mpix=lambda v: v >= 10, price=lambda v: v < 300) == ["P4", "P7"]
assert count({"Milk", "Bread", "Diaper"}) == 2 and round(confidence({"Milk", "Diaper"}, {"Beer"}), 2) == 0.67
# p20 prints count 3 for {Bread, Milk, Diaper}; the p9 table (and p10) give 2, so with minsup 3
# no 3-itemset is frequent. Questions use the table.
assert len(frequent(1, 3)) == 4 and frequent(3, 3) == []
assert [round(x, 2) for x in weighted(0.5, 0.5)] == [0.65, 0.45, 0.35, 0.05, 0.0]
assert round(weighted_mae(0.1, 0.9), 2) == 0.61 and round(weighted_mae(0.9, 0.1), 2) == 0.69
assert round(mrr([3, 2, 1]), 2) == 0.61
assert round(ndcg([2, 3, 4], 5), 2) == 0.73 and round(rankscore([2, 3, 4], 3, 2), 2) == 0.71
assert round(rankscore([2, 3, 4], 3, 1), 2) == 0.5
assert round(average_precision([2, 3, 4]), 3) == 0.639 and round(average_precision([1, 4, 5]), 1) == 0.7
_real = [5, 4, 5, 3, 5, 4, 4, 3, 4, 5]
_pred = [4.5, 5, 5, 5, 4.5, 4.1, 3.9, 3, 4.2, 4.8]
assert 236_344 + 5_607_100 == 5_843_444  # L9 p10 counts add up
assert round(mae(_pred, _real), 2) == 0.46 and round(rmse(_pred, _real), 2) == 0.75

if __name__ == "__main__":
    for _qid, _value in CASES.items():
        print(_qid, _value if isinstance(_value, str) else round(_value, 4))
