"""Numeric answers for L10 (word vectors) and L11 (BLEU, attention, beam search)."""

import math


def word2vec_params(d, v):
    """Every word has two d-dimensional vectors, L10 p33."""
    return 2 * d * v


def skipgram_pairs(length, m):
    """(center, context) pairs of a sentence with window m, L10 p27-28."""
    return sum(
        sum(1 for j in range(i - m, i + m + 1) if j != i and 0 <= j < length)
        for i in range(length)
    )


def cooccurrence_row(corpus, word, window=1):
    """Symmetric window counts, L10 p51; '.' is a token as on the slide."""
    total = 0
    for sentence in corpus:
        for i, w in enumerate(sentence):
            if w != word:
                continue
            total += sum(
                1
                for j in range(i - window, i + window + 1)
                if j != i and 0 <= j < len(sentence)
            )
    return total


def bleu(output_len, reference_len, precisions):
    """min(1, output/reference) times the geometric mean, L11 p34."""
    gm = math.prod(precisions) ** (1 / len(precisions))
    return min(1, output_len / reference_len) * gm


def attention(s, states):
    """Scores, softmax, weighted sum of encoder states, L11 p70."""
    scores = [sum(a * b for a, b in zip(s, h)) for h in states]
    exps = [math.exp(e) for e in scores]
    alpha = [e / sum(exps) for e in exps]
    return [sum(a * h[i] for a, h in zip(alpha, states)) for i in range(len(states[0]))]


CORPUS = [
    ["I", "like", "deep", "learning", "."],
    ["I", "like", "NLP", "."],
    ["I", "enjoy", "flying", "."],
]
A = attention((1, 0), [(1, 1), (0, 2)])

CASES = {
    "dl-hard-34": word2vec_params(300, 50000),
    "dl-hard-35": skipgram_pairs(5, 2),
    "dl-hard-36": bleu(8, 10, (0.8, 0.6, 0.4, 0.2)),
    "dl-hard-37": f"({A[0]:.3f}, {A[1]:.3f})",
    "dl-mix-35": cooccurrence_row(CORPUS, "like"),
    "dl-mix-36": 5**2,
}
