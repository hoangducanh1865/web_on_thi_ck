"""Answers for the Physical AI / sEMG questions on EMG-JEPA, Re-JEPA, EgoLAM and DOLA.

Counts (tokens, masked patches, spectrum bins) are found by brute force instead of the closed
formulas that the lessons teach, so a wrong formula cannot confirm itself. Table values come
from the papers in materials/semg/papers/. CASES maps a question id to its number, or to the
text the key option must contain; "<id>:<name>" holds a value used in a model solution.
"""

import cmath
import math
from itertools import product
from statistics import mean, median, pstdev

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


def hann_sum(patch):
    return sum(0.5 - 0.5 * math.cos(2 * math.pi * n / patch) for n in range(patch))


def offset_bins():
    """Frequencies where a constant offset shows up after a Hann window."""
    found = []
    for k in range(101):
        z = sum(w * cmath.exp(-2j * math.pi * k * n / 200) for n, w in enumerate(hann))
        if abs(z) > 1e-6:
            found.append(k * 10)
    return found


def still_visible(first, last, target):
    """Samples of the target patch that some unmasked patch still contains."""
    seen = set()
    for s in starts(1800, 200, 80):
        if not (s <= last and s + 199 >= first):
            seen |= set(range(s, s + 200))
    return len(seen & set(range(target, target + 200)))


def hit_rate(step):
    """Chance that one 4-channel, 400-sample rectangle masks the token at this time step."""
    hits = [a for a in range(1401) if a <= 80 * step + 199 and a + 399 >= 80 * step]
    return 4 / 16 * len(hits) / 1401


def neighbour_r2(width, r=0.8):
    """R2 of the middle hidden channel from its two nearest visible ones, by elimination."""
    m = (width + 1) // 2
    c, d = r**m, r ** (2 * m)
    b1 = (c - d * c) / (1 - d * d)
    b2 = c - d * b1
    return b1 * c + b2 * c


def riccati(q, r):
    """Steady Kalman gain of a random walk, by iterating the filter."""
    p = 1.0
    for _ in range(2000):
        gain = (p + q) / (p + q + r)
        p = (1 - gain) * (p + q)
    return gain


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    centre = (p + z * z / (2 * n)) / d
    return centre - half, centre + half


def binomial_var(p):
    return p * (1 - p)


def geodesic(a, b):
    """Angle between two rotations about one axis, from the trace."""
    relative = [apply(transpose(rot_z(a)), column) for column in transpose(rot_z(b))]
    return math.degrees(math.acos((sum(relative[i][i] for i in range(3)) - 1) / 2))


def drop(old, new):
    return 100 * (old - new) / old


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

effective = 1500 / (1 + 49 * 0.02)
gap_se = math.sqrt((binomial_var(0.814) + binomial_var(0.7433)) / effective)
hand_moved = [round(p + t - q, 6) + 0.0 for p, t, q in zip((0.2, 0.1, 0.4), (0, 0, 0.1), (0.2, 0, 0.5))]
crossing = next(k for k in range(1, 10_000) if 0.02 * k >= 0.2 * math.sqrt(k) - 1e-12)
windows = 99_200 // 400 * 4608
low, high = wilson(21, 25)
flicker = [1 if step % 2 == 0 else -1 for step in range(100)]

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
    # second batch, 1. signal and tokens
    "semg-d1-11": tokens(110, 2000, 200, 200),
    "semg-d1-12": next(
        f"{'Không chồng' if step == 200 else f'Chồng {(200 - step) / 2:g} ms'}, {144 // 16} mốc"
        for step in range(200, 0, -20)
        if tokens(16, 1800, 200, step) == 144 and span(3, 200, step) == 600
    ),
    "semg-d1-13": len(starts(11_790, 1791, 80)),
    "semg-d1-14": "Không, hằng số chỉ rò sang bin 10 Hz" if offset_bins() == [0, 10] else "Có",
    "semg-d1-15": f"cộng {math.log(2):.2f}, pha và trọng số pha giữ nguyên",
    "semg-d1-16": f"chỉ có {2 * bins(200, FS, 20, 850)[1]} bậc tự do",
    "semg-d1-17": f"{(tokens(16, 1800, 200, 80) / 144) ** 2:.1f} lần",
    "semg-d1-20": f"{40 * 124 / 249:.2f} ms",
    "semg-d1-t3:full": tokens(110, 2000, 200, 200) ** 2,
    "semg-d1-t3:axial": 110 * 10**2 + 10 * 110**2,
    "semg-d1-t3:ratio": 1100**2 / (110 * 10**2 + 10 * 110**2),
    "semg-d1-t4:short": bins(100, FS, 20, 850)[1],
    "semg-d1-t4:long": bins(400, FS, 20, 850)[1],
    "semg-d1-t4:steps": len(starts(1800, 400, 80)),
    "semg-d1-t5:shift": math.log((2 / hann_sum(200)) / (1 / 200)),
    # 2. masking and leakage
    "semg-d2-11": f"{100 * 6 * 4 * 400 / (16 * 1800):.0f}% và {100 * 6 * 4 * 7 / 336:.0f}%",
    "semg-d2-12": ", ".join(str((14 + i) % 16 + 1) for i in range(4)),
    "semg-d2-13": 4 * masked(1400, 1799, 200, 80),
    "semg-d2-14": f"{100 * 0.5 * 0.5:.0f}% và {100 * 3 * 0.3 * 0.3:.0f}%",
    "semg-d2-15": 3 * (9 // 2),
    "semg-d2-16": f"{100 * 275**2 / 1100**2:.2f}%",
    "semg-d2-18": f"{still_visible(640, 1039, 480)} mẫu",
    "semg-d2-20": f"{100 * (8.38 - 8.01) / (8.38 - 7.94):.0f}%",
    "semg-d2-t3:edge": 1 - (1 - hit_rate(0)) ** 6,
    "semg-d2-t3:middle": 1 - (1 - hit_rate(10)) ** 6,
    "semg-d2-t4:one": neighbour_r2(1),
    "semg-d2-t4:three": neighbour_r2(3),
    "semg-d2-t4:five": neighbour_r2(5),
    "semg-d2-t5:mean": 1800 * 0.1 / 400,
    "semg-d2-t5:sd": math.sqrt((1800 * (1.2**2 + 0.1**2) - 1400) / 400 - 0.45**2),
    # 3. collapse
    "semg-d3-12": 1 / (1 - (0.996 + 0.75 * 0.004)),
    "semg-d3-14": f"{1 - 0.579275:.2f}",
    "semg-d3-16": f"{sum((6, 2, 1, 1)) ** 2 / sum(x * x for x in (6, 2, 1, 1)):.1f} chiều",
    "semg-d3-17": f"{pstdev(flicker):g} và {pstdev([flicker[0]] * 8):g}",
    "semg-d3-20": pairwise_bound([0, 3, 6]),
    "semg-d3-t4:rate": 2 * (1 - 0.8**2),
    # 4. latent actions
    "semg-d4-11": sum(s <= 50 and s + 7 >= 51 for s in range(100)),
    "semg-d4-12": f"{sum(1 if i == j else 0.5 for i in range(7) for j in range(7)) / 49:.2f}",
    "semg-d4-13": 8**4,
    "semg-d4-15": f"{100 * (0.85 - 0.20) / (0.90 - 0.20):.0f}%",
    "semg-d4-18": 128 - 2,
    "semg-d4-t4:dx": 5 - 2,
    # 5. head motion
    "semg-d5-11": "(" + ", ".join(f"{x:g}" for x in hand_moved) + ")",
    "semg-d5-12": f"{100 * (1 - 0.70):.0f}%",
    "semg-d5-15": f"{geodesic(179, -178):.0f}°",
    "semg-d5-16": f"Tăng {-drop(0.7673, 1.1276):.0f}%, bóp méo",
    "semg-d5-20": 64 - 16,
    "semg-d5-t4:threshold": 1 + 0.1,
    "semg-d5-t5:share": 100 * 433 / 7547,
    # 6. decoding with state
    "semg-d6-11": f"{math.degrees(0.01) * 50:.1f}°/s",
    "semg-d6-12": f"{100 * (1 - sigmoid(-1)) ** 5:.0f}%",
    "semg-d6-13": riccati(1, 2),
    "semg-d6-15": f"{crossing / 50:g} giây",
    "semg-d6-19": f"{44 / 1.29:.0f} bước",
    "semg-d6-20": f"{100 * (1 - 0.05) ** 60:.1f}%",
    "semg-d6-t4:fast": riccati(1, 2),
    "semg-d6-t4:slow": riccati(0.1, 2),
    "semg-d6-t5:full": len(list(product((0, 1), repeat=3))) * 3,
    "semg-d6-t5:single": (1 + 3) * 3,
    # 7. grounding, probes, policies
    "semg-d7-11": 1 - 0.84 / 1.10,
    "semg-d7-13": f"{0.05 * 1000:.0f} và {0.9 * 1000:.0f}",
    "semg-d7-15": f"{100 * low:.0f}% đến {100 * high:.0f}%",
    "semg-d7-16": f"{0.08 / math.sqrt((binomial_var(0.72) + binomial_var(0.64)) / 100):.1f} lần",
    "semg-d7-18": 2 * (3 + 3),
    "semg-d7-t3:mean": 64 * 0.05,
    "semg-d7-t3:empty": 0.95**64,
    "semg-d7-t3:weight": 0.05,
    "semg-d7-t4:neff": effective,
    "semg-d7-t4:se": gap_se,
    "semg-d7-t4:ratio": (0.814 - 0.7433) / gap_se,
    "semg-d7-t5:grip": 0.87**2,
    "semg-d7-t5:yaw": 0.97**2,
    # 8. ablations
    "semg-d8-11": f"16 kênh: {15.21 - 14.67:.2f}° so với {8.37 - 7.94:.2f}°",
    "semg-d8-12": f"{drop(7.867, 7.268):.1f}% và {drop(7.227, 6.909):.1f}%",
    "semg-d8-13": mean(b - a for a, b in zip((0.01, 0.10, 0.17, 0.39), (0.18, 0.21, 0.23, 0.43))),
    "semg-d8-15": f"{100 * (1 - 0.95**8):.0f}%",
    "semg-d8-17": mean(a - b for a, b in zip((81.40, 77.33, 79.40), (74.33, 65.87, 67.47))),
    "semg-d8-19": f"{drop(7.65, 6.9093):.1f}% đến {drop(7.75, 6.9093):.1f}%",
    "semg-d8-t4:t_ind": 0.36 / math.sqrt((0.83**2 + 0.87**2) / 20),
    "semg-d8-t4:t_pair": 0.36 / (0.30 / math.sqrt(20)),
    "semg-d8-t4:corr": (0.83**2 + 0.87**2 - 0.30**2) / (2 * 0.83 * 0.87),
    "semg-d8-t4:n": math.ceil((1.96 + 0.84) ** 2 * 0.30**2 / 0.10**2),
    "semg-d8-t5:steps": 99_200 / 400,
    "semg-d8-t5:windows": windows,
    "semg-d8-t5:hours": windows * 0.9 / 3600,
    "semg-d8-t5:days": windows / 96 * 400 * 0.1 / 86_400,
}
