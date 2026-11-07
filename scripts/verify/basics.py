"""Numeric answers for L1 (losses) and L2 (MLP size, ReLU approximation)."""

import itertools
import math


def svm_loss(scores, y):
    """Multiclass SVM loss, L1 p26: sum over j != y of max(0, s_j - s_y + 1)."""
    return sum(max(0.0, s - scores[y] + 1) for j, s in enumerate(scores) if j != y)


def softmax_loss(scores, y):
    """Softmax cross-entropy with the natural log, L1 p29-30."""
    exps = [math.exp(s) for s in scores]
    return -math.log(exps[y] / sum(exps))


def mlp_params(sizes):
    """Fully connected layers with one bias per output neuron, L2 p48."""
    return sum(a * b + b for a, b in itertools.pairwise(sizes))


def relu(x):
    return max(0.0, x)


def z1(x):
    """The six-ReLU approximation built step by step on L2 p26-39."""
    n1 = relu(-5 * x - 7.7)
    n2 = relu(-1.2 * x - 1.3)
    n3 = relu(1.2 * x + 1)
    n4 = relu(1.2 * x - 0.2)
    n5 = relu(2 * x - 1.1)
    n6 = relu(5 * x - 5)
    return -n1 - n2 - n3 + n4 + n5 + n6


CASES = {
    "dl-hard-01": round(svm_loss([2.2, 2.5, -3.1], 2), 6),
    "dl-hard-02": softmax_loss([3.2, 5.1, -1.7], 0),
    "dl-hard-03": mlp_params([784, 30, 10]),
    "dl-hard-04": round(z1(2), 6),
}
