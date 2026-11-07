"""Numeric answers for L4-L5 and L6: batches, optimizers, dropout, data size.

Convention: 1 GB = 2^30 bytes.
"""

import math


def iterations_per_epoch(n, batch):
    return math.ceil(n / batch)


def dataset_gb(images, h, w, channels, copies):
    """Uncompressed size, one byte per channel."""
    return images * copies * h * w * channels / 2**30


def adam_first_step(dx, lr, b1=0.9, b2=0.999, eps=1e-7, unbias=True):
    """Size of the first Adam step, L5 p25."""
    first = (1 - b1) * dx
    second = (1 - b2) * dx * dx
    if unbias:
        first /= 1 - b1
        second /= 1 - b2
    return lr * first / (math.sqrt(second) + eps)


def adagrad_step(dx, lr, t, eps=0.0):
    """Size of step t with a constant gradient, L5 p21."""
    return lr * dx / (math.sqrt(t * dx * dx) + eps)


def momentum_x2(x, lr, rho):
    """Two SGD + Momentum steps on f(x) = x^2 from v = 0, L5 p12."""
    v = 0.0
    for _ in range(2):
        v = rho * v + 2 * x
        x -= lr * v
    return x


def cosine_lr(a0, t, big_t):
    """alpha_t = a0 (1 + cos(t pi / T)) / 2, L5 p34."""
    return 0.5 * a0 * (1 + math.cos(t * math.pi / big_t))


def dropout_mean(w1, x, w2, y):
    """E[a] over the four masks at drop rate 0.5, L5 p45."""
    masks = [(1, 1), (1, 0), (0, 1), (0, 0)]
    return sum(w1 * x * a + w2 * y * b for a, b in masks) / len(masks)


def weights_gb(params, bytes_each):
    return params * bytes_each / 2**30


def dropout_masks_exp(neurons):
    return f"10^{{{math.floor(neurons * math.log10(2))}}}"


CASES = {
    "dl-orig-01": iterations_per_epoch(60000, 64),
    "dl-orig-21": dataset_gb(10000, 224, 224, 3, 5),
    "dl-hard-13": 2 * 64,
    "dl-hard-14": adam_first_step(2, 1e-3),
    "dl-hard-15": adagrad_step(2, 0.1, 4),
    "dl-hard-16": momentum_x2(1, 0.1, 0.9),
    "dl-hard-17": dropout_masks_exp(1024),
    "dl-hard-19": dropout_mean(2, 3, 4, 1),
    "dl-hard-21": (f"{weights_gb(140e6, 4):.2f} GB → {weights_gb(140e6, 1):.2f} GB"),
    "dl-mix-16": cosine_lr(0.1, 25, 100),
}
