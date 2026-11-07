"""Numeric answers for L12 (VAE, GAN)."""

import itertools
import math


def kld(mus, logvars):
    """KLD = 0.5 * sum(exp(logvar) - logvar - 1 + mu^2), L12 p35."""
    return 0.5 * sum(math.exp(lv) - lv - 1 + mu * mu for mu, lv in zip(mus, logvars))


def reparameterise(mu, logvar, eps):
    """std = exp(0.5 logvar), z = mu + std * eps, L12 p27 and p34."""
    return mu + math.exp(0.5 * logvar) * eps


def discriminator_objective(d_real, d_fake):
    """log D(x) + log(1 - D(G(z))) for one sample, L12 p60."""
    return math.log(d_real) + math.log(1 - d_fake)


def linear_params(sizes):
    return sum(a * b + b for a, b in itertools.pairwise(sizes))


D = 64

CASES = {
    "dl-orig-11f": kld([0], [0]),
    "dl-hard-38": reparameterise(1, 2, 0.5),
    "dl-hard-39": discriminator_objective(0.8, 0.3),
    "dl-hard-40": linear_params([784, D * 8, D * 4, D * 2]),
}
