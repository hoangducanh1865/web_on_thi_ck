"""Answers for the Physical AI / sEMG questions on EMG-JEPA, Re-JEPA, EgoLAM and DOLA.

Counts (tokens, masked patches, spectrum bins) are found by brute force instead of the closed
formulas that the lessons teach, so a wrong formula cannot confirm itself. Table values come
from the papers in materials/semg/papers/. CASES maps a question id to its number, or to the
text the key option must contain; "<id>:<name>" holds a value used in a model solution.
"""

import cmath
import math
from itertools import product
from statistics import mean, median

FS = 2000  # Hz, both sEMG papers


def starts(length, patch, stride):
    """First sample of every patch that fits in the window."""
    return range(0, length - patch + 1, stride)


def tokens(channels, length, patch, stride):
    return channels * len(starts(length, patch, stride))


def span(count, patch, stride):
    """Raw length covered by `count` consecutive patches."""
    return len({s for i in range(count) for s in range(i * stride, i * stride + patch)})


def bins(patch, fs, low, high):
    """Retained rFFT bins: spacing in Hz and how many lie in [low, high]."""
    freqs = [k * fs / patch for k in range(patch // 2 + 1)]
    return freqs[1], sum(low <= f <= high for f in freqs)


def masked(first, last, patch, stride, length=1800):
    """Patches that touch samples first..last."""
    return sum(s <= last and s + patch - 1 >= first for s in starts(length, patch, stride))


def hidden_alone(patch, stride):
    """Length still unseen when one patch is masked and both neighbours are visible."""
    seen = set(range(-stride, patch - stride)) | set(range(stride, patch + stride))
    return len(set(range(patch)) - seen)


def alias(freq, fs):
    return abs(freq - fs * round(freq / fs))


def smooth_l1(r):
    return r * r / 2 if abs(r) <= 1 else abs(r) - 0.5


def pairwise_bound(values):
    """B_A for a target spread evenly over `values`."""
    return mean(smooth_l1((a - b) / 2) for a, b in product(values, repeat=2))


def risk_floor(values):
    """Best risk of a constant prediction, on a fine grid."""
    low, high = min(values), max(values)
    grid = [low + (high - low) * i / 4000 for i in range(4001)]
    return min(mean(smooth_l1(a - b) for a in values) for b in grid)


def phase_weights(amplitudes):
    centre = mean(amplitudes)
    return [min(4, a / centre) for a in amplitudes]


def vicreg(cov, gamma=1.0):
    d = len(cov)
    var = mean(max(0, gamma - math.sqrt(cov[i][i] + 1e-4)) for i in range(d))
    off = sum(cov[i][j] ** 2 for i in range(d) for j in range(d) if i != j) / d
    return var, off


def apply(matrix, p):
    return [sum(m * x for m, x in zip(row, p)) for row in matrix]


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def transpose(matrix):
    return [list(row) for row in zip(*matrix)]


def norm(p):
    return math.sqrt(sum(x * x for x in p))


def lstm(inputs, hidden):
    """One PyTorch LSTM layer: four blocks, each with two bias vectors."""
    return 4 * (inputs * hidden + hidden * hidden + 2 * hidden)


def sigmoid(x):
    return 1 / (1 + math.exp(-x))


def simulate_drift(leak, bias, sigma, steps):
    """Mean and standard deviation of the accumulated error, by recursion."""
    mu = var = 0.0
    for _ in range(steps):
        mu = (1 - leak) * mu + bias
        var = (1 - leak) ** 2 * var + sigma**2
    return mu, math.sqrt(var)


def least_squares(z, a):
    mz, ma = mean(z), mean(a)
    szz = sum((x - mz) ** 2 for x in z)
    sza = sum((x - mz) * (y - ma) for x, y in zip(z, a))
    saa = sum((y - ma) ** 2 for y in a)
    w = sza / szz
    c = ma - w * mz
    mse = mean((w * x + c - y) ** 2 for x, y in zip(z, a))
    return {"w": w, "c": c, "mse": mse, "r2": 1 - mse / (saa / len(a)), "r": sza / math.sqrt(szz * saa)}


def text(x, digits):
    return f"{x:.{digits}f}"


# The papers' own numbers must come out of the same functions.
assert tokens(16, 1800, 200, 80) == 336
assert bins(200, FS, 20, 850) == (10, 84)
assert span(6, 200, 80) == 600
assert lstm(220, 512) + lstm(512, 512) + 512 * 20 + 20 == 3_614_740
assert abs(math.radians(6.9093) + 0.01 * 13.9651 - 0.260240) < 5e-5
assert abs(sigmoid(-1) - 0.269) < 5e-4

hann = [0.5 - 0.5 * math.cos(2 * math.pi * n / 200) for n in range(200)]
tone = [3 * math.cos(2 * math.pi * 17 * n / 200 + 0.7) for n in range(200)]
spectrum = [
    2 * abs(sum(x * w * cmath.exp(-2j * math.pi * k * n / 200) for n, (x, w) in enumerate(zip(tone, hann)))) / sum(hann)
    for k in (16, 17, 18, 19)
]
assert all(abs(got - want) < 1e-9 for got, want in zip(spectrum, (1.5, 3, 1.5, 0)))

noise = alias(1200, FS)
step_50, kept_50 = bins(100, FS, 20, 850)
new_step, new_bins = bins(100, 1000, 20, 450)
weights = phase_weights([1] * 9 + [91])
var_copy, cov_copy = vicreg([[1.44] * 4 for _ in range(4)])
vic_new = 0.1 * 0.579275 + 1e-4 * 1.382278
pre_new = 0.720783 - (1e-3 * 0.579275 + 1e-4 * 1.382278) + vic_new
moved = apply(rot_z(90), [0, -0.2, 0.4])
true_move = [round(m + t - p, 6) + 0.0 for m, t, p in zip(moved, (0.1, 0, 0), (0.2, 0, 0.4))]
seen_later = apply(transpose(rot_z(30)), [0.4 - 0.05, 0.1, 0])
bias_end, noise_end = simulate_drift(0, 0.02, 0.2, 250)
leaky_mean, leaky_sd = simulate_drift(0.05, 0.02, 0.2, 5000)
kalman = 4 / (4 + 12)
angle, tip = math.radians(6.9093), 0.01 * 13.9651
attention = (10 * 10 + 10 * 96) * 8 * 4
fit = least_squares([1, 2, 3, 4], [1.1, 1.9, 3.2, 3.8])
shift = [masked(a, a + 399, 200, 80) for a in range(400, 1200)]

CASES = {
    # 1. signal and tokens
    "semg-d1-01": f"{noise} Hz, " + ("không bỏ được" if 20 <= noise <= 850 else "bỏ được"),
    "semg-d1-02": tokens(16, 2400, 200, 80),
    "semg-d1-03": f"{step_50:g} Hz, {kept_50} bin",
    "semg-d1-04": span(4, 200, 80) / 2,
    "semg-d1-05": 1 - math.cos(math.radians(359 - 1)),
    "semg-d1-06": weights[-1] / weights[0],
    "semg-d1-08": (110 / 16) ** 2,
    "semg-d1-10": f"{1000 / 50:g} ms, {tokens(16, 1800, 200, 40)} token",
    "semg-d1-t1:bins": new_bins,
    "semg-d1-t1:tokens": tokens(8, 900, 100, 40),
    "semg-d1-t1:phase": 2 * new_bins,
    "semg-d1-t2:sum": sum(hann),
    # 2. masking and leakage
    "semg-d2-02": 3 * masked(500, 799, 200, 80),
    "semg-d2-03": 100 * (1 - 0.45) * 0.60,
    "semg-d2-08": f"60 ms, giấu {hidden_alone(100, 60)} ms",
    "semg-d2-09": 100 * 4 * 7 / tokens(16, 1800, 200, 80),
    "semg-d2-t1:mean": mean(shift),
    "semg-d2-t1:hidden": max(
        a - 1 - max(s + 199 for s in starts(1800, 200, 80) if s + 199 < a) for a in range(400, 1200)
    ),
    # 3. collapse
    "semg-d3-02": math.log(0.5) / math.log(0.996),
    "semg-d3-03": 100 * vic_new / pre_new,
    "semg-d3-04": f"{pairwise_bound([0, 6]):.2f}, "
    + ("không sụp hoàn toàn" if 1.1 < pairwise_bound([0, 6]) else "chưa kết luận được"),
    "semg-d3-09": f"{var_copy:g} và {cov_copy:.2f}",
    "semg-d3-t1:bound": pairwise_bound([-4, 0, 4]),
    "semg-d3-t1:floor": risk_floor([-4, 0, 4]),
    # 4. latent actions
    "semg-d4-03": mean([0.59 - 0.09, 0.82 - 0.38, 0.85 - 0.20, 0.99 - 1.00]),
    "semg-d4-t1:unknowns": 128 + 1,
    "semg-d4-t1:episodes": 0.05 * 206,
    # 5. head motion
    "semg-d5-01": norm([60 * math.sin(math.radians(15)), 60 * math.cos(math.radians(15)) - 60]),
    "semg-d5-02": "(" + ", ".join(f"{x:g}" for x in true_move) + ")",
    "semg-d5-03": -0.5 * 0.2 * 0.4,
    "semg-d5-04": math.degrees(math.acos((2.6 - 1) / 2)),
    "semg-d5-05": median([1, 2, 9]) / median([2, 4, 6]),
    "semg-d5-t1:true": norm([0, 0.1, 0]),
    "semg-d5-t1:wrong": norm([x - p for x, p in zip(seen_later, (0.4, 0, 0))]),
    "semg-d5-t2:r2": (1 - 0.6 * 0.6) ** 2 / (1 - 2 * 0.6 * 0.6 + 0.6**2),
    "semg-d5-t3:step": 360 / 16,
    # 6. decoding with state
    "semg-d6-01": f"{text(bias_end, 1)}° và {text(noise_end, 1)}°",
    "semg-d6-02": lstm(96, 128),
    "semg-d6-03": -1 / math.log(1 - sigmoid(-2)),
    "semg-d6-04": 10 + kalman * (16 - 10),
    "semg-d6-08": f"{100 * angle / (angle + tip):.0f}% lên {100 * 6.9093 / (6.9093 + tip):.0f}%",
    "semg-d6-t1:mean": leaky_mean,
    "semg-d6-t1:sd": leaky_sd,
    "semg-d6-t1:drift": bias_end,
    "semg-d6-t1:noise": noise_end,
    "semg-d6-t2:step": attention,
    "semg-d6-t2:total": attention * 250,
    "semg-d6-t2:full": (250 * 96) ** 2,
    # 7. grounding, probes, policies
    "semg-d7-01": 1 - 0.39 / 0.99,
    "semg-d7-03": f"LIBERO, {1 - 0.10 / 0.91:.2f} so với {1 - 0.17 / 1.21:.2f}",
    "semg-d7-04": 100 * 0.56 / 0.64,
    "semg-d7-05": 100 * math.sqrt((0.814 * 0.186 + 0.7433 * 0.2567) / 1500),
    **{f"semg-d7-t1:{key}": value for key, value in fit.items()},
    "semg-d7-t2:n": 2 * 0.8 * 0.2 * (1.96 + 0.84) ** 2 / 0.05**2,
    # 8. ablations
    "semg-d8-02": 0.5592 - 0.3502,
    "semg-d8-03": mean([0.42 - 0.01, 0.42 - 0.10, 0.48 - 0.17, 0.58 - 0.39]),
    "semg-d8-06": 100 * 25 / 327,
}
