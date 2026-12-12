"""Answers for the KTCT calculation questions (four problem types of the CLB HTHT 20252 sheet).

Method per type, materials/ktct/KTCT_Bai_tap_20252.pdf:
  1. absolute surplus value p1-3: t (necessary time) fixed, V fixed, m' = t'/t.
  2. relative surplus value p4-7: C fixed, V falls with consumer prices, C+V+M fixed.
  3. accumulation and unemployment p8-11: C1+V1 = C0+V0+a*M0, P' unchanged, workers ~ V.
  4. accumulation + absolute surplus p12-16: V fixed, m' from hours, C1+V1+M1 = (1+g)(C0+V0+M0).
All arithmetic is exact (Fraction). CASES maps a question id to the text its key option must
contain, e.g. "= 220%": the validator matches it against "$m'_{sau}$ = 220%".
"""

from fractions import Fraction as F


def absolute(m0, hours0, hours1, new_value=None, new_value_after=None):
    """Type 1. new_value = V+M before, or new_value_after = V+M after (reverse problems)."""
    m0 = F(m0)
    t = F(hours0) / (1 + m0)
    m1 = (F(hours1) - t) / t
    v = F(new_value) / (1 + m0) if new_value is not None else F(new_value_after) / (1 + m1)
    return {"t": t, "t1_surplus": F(hours1) - t, "m1": m1, "V": v, "M0": m0 * v, "M1": m1 * v}


def relative(m0, ratio, drop, capital=None, m_after=None):
    """Type 2. capital = C+V before, or m_after = M after (reverse problems)."""
    m0, ratio, drop = F(m0), F(ratio), F(drop)
    v0 = F(capital) / (ratio + 1) if capital is not None else F(m_after) / (m0 + drop)
    c = ratio * v0
    m_0 = m0 * v0
    v1 = (1 - drop) * v0
    m_1 = m_0 + v0 - v1  # total value C+V+M unchanged
    return {
        "V0": v0, "C": c, "M0": m_0, "V1": v1, "M1": m_1, "m1": m_1 / v1,
        "P0": m_0 / (c + v0), "P1": m_1 / (c + v1),
    }


def accumulation(m0, share, ratio0, ratio1, workers=None, value_per_worker=None, m_after=None):
    """Type 3. Forward: workers and new value per worker. Reverse: m_after = M after."""
    m0, share, ratio0, ratio1 = F(m0), F(share), F(ratio0), F(ratio1)
    p0 = m0 / (ratio0 + 1)
    if m_after is not None:
        v0 = F(m_after) / (p0 * (ratio0 + 1 + share * m0))
    else:
        v0 = F(workers * value_per_worker) / (1 + m0)
    capital1 = (ratio0 + 1 + share * m0) * v0
    v1 = capital1 / (ratio1 + 1)
    m_1 = p0 * capital1
    out = {
        "V0": v0, "M0": m0 * v0, "C0": ratio0 * v0, "K1": capital1, "V1": v1,
        "C1": capital1 - v1, "M1": m_1, "m1": m_1 / v1, "P0": p0, "fired_rate": 1 - v1 / v0,
    }
    if workers is not None:
        out["fired"] = workers * out["fired_rate"]
    return out


def combined(m0, ratio0, hours0, growth, new_value=None, capital_after=None):
    """Type 4. Hours and output both grow by `growth`; productivity and wages fixed."""
    m0, ratio0, growth = F(m0), F(ratio0), F(growth)
    t = F(hours0) / (1 + m0)
    m1 = (F(hours0) * (1 + growth) - t) / t
    total0_per_v = ratio0 + 1 + m0
    if capital_after is not None:  # C1+V1 + m1*V = (1+g)(C0+V0+M0)
        v = F(capital_after) / ((1 + growth) * total0_per_v - m1)
    else:
        v = F(new_value) / (1 + m0)
    c0, m_0, m_1 = ratio0 * v, m0 * v, m1 * v
    c1 = (1 + growth) * (c0 + v + m_0) - v - m_1
    accumulated = (c1 + v) - (c0 + v)
    return {
        "t": t, "m1": m1, "V": v, "C0": c0, "M0": m_0, "M1": m_1, "C1": c1,
        "P0": m_0 / (c0 + v), "P1": m_1 / (c1 + v), "acc": accumulated, "acc_rate": accumulated / m_0,
    }


def money(x):
    x = F(x)
    assert x.denominator == 1, x
    return f"{int(x):,}".replace(",", ".") + " USD"


def pct(x, places=2):
    value = round(float(F(x) * 100), places)
    text = f"{value:.{places}f}".rstrip("0").rstrip(".")
    return text.replace(".", ",") + "%"


def hours(x):
    return f"{float(x):g}".replace(".", ",") + " giờ"


def count(x, unit="công nhân"):
    x = F(x)
    assert x.denominator == 1, x
    return f"{int(x)} {unit}"


# (question id, solver, kwargs, quantity asked, formatter)
PROBLEMS = [
    # Type 1, absolute surplus value. d1-01 is Bai 11 (p1), d1-02 is Bai 18 (p2).
    ("ktct-d1-01", absolute, dict(m0=F(3, 2), hours0=F(15, 2), hours1=9, new_value=250000), "m1", pct),
    ("ktct-d1-02", absolute, dict(m0=3, hours0=8, hours1=9, new_value_after=45000), "M0", money),
    ("ktct-d1-03", absolute, dict(m0=1, hours0=8, hours1=10, new_value=400000), "M1", money),
    ("ktct-d1-04", absolute, dict(m0=2, hours0=6, hours1=8, new_value=300000), "M1", money),
    ("ktct-d1-05", absolute, dict(m0=F(3, 2), hours0=10, hours1=12, new_value_after=600000), "M0", money),
    ("ktct-d1-06", absolute, dict(m0=3, hours0=8, hours1=10, new_value=80000), "m1", pct),
    ("ktct-d1-07", absolute, dict(m0=1, hours0=8, hours1=9, new_value_after=900000), "M1", money),
    ("ktct-d1-08", absolute, dict(m0=F(5, 2), hours0=7, hours1=8, new_value=70000), "t1_surplus", hours),
    ("ktct-d1-09", absolute, dict(m0=4, hours0=10, hours1=12, new_value_after=240000), "m1", pct),
    # Type 2, relative surplus value. d2-01 is Bai 24 (p4), d2-02 is Bai 27 (p5).
    ("ktct-d2-01", relative, dict(m0=F(188, 100), ratio=9, drop=F(1, 10), capital=4000000), "m1", pct),
    ("ktct-d2-02", relative, dict(m0=F(116, 100), ratio=F(27, 2), drop=F(1, 10), m_after=1260000), "P1", pct),
    ("ktct-d2-03", relative, dict(m0=1, ratio=4, drop=F(1, 5), capital=2000000), "P1", pct),
    ("ktct-d2-04", relative, dict(m0=2, ratio=3, drop=F(1, 5), capital=1000000), "m1", pct),
    ("ktct-d2-05", relative, dict(m0=F(6, 5), ratio=5, drop=F(1, 5), capital=6000000), "M1", money),
    ("ktct-d2-06", relative, dict(m0=F(7, 5), ratio=4, drop=F(1, 5), m_after=800000), "M0", money),
    ("ktct-d2-07", relative, dict(m0=F(5, 4), ratio=9, drop=F(1, 4), m_after=600000), "P0", pct),
    ("ktct-d2-08", relative, dict(m0=F(17, 10), ratio=2, drop=F(1, 10), capital=3000000), "M1", money),
    ("ktct-d2-09", relative, dict(m0=1, ratio=4, drop=F(1, 5), capital=5000000), "m1", pct),
    # Type 3, accumulation and unemployment. d3-01 is Bai 46 (p8), d3-02 is Bai 47 (p10).
    ("ktct-d3-01", accumulation, dict(m0=4, share=F(945, 1000), ratio0=15, ratio1=F(41, 2), workers=100, value_per_worker=1600), "fired", count),
    ("ktct-d3-02", accumulation, dict(m0=3, share=F(2, 3), ratio0=9, ratio1=14, m_after=360000), "fired_rate", pct),
    ("ktct-d3-03", accumulation, dict(m0=1, share=F(1, 2), ratio0=4, ratio1=10, workers=200, value_per_worker=1000), "m1", pct),
    ("ktct-d3-04", accumulation, dict(m0=2, share=F(3, 5), ratio0=3, ratio1=12, workers=50, value_per_worker=3000), "fired", count),
    ("ktct-d3-05", accumulation, dict(m0=F(3, 2), share=1, ratio0=4, ratio1=12, workers=400, value_per_worker=500), "M1", money),
    ("ktct-d3-06", accumulation, dict(m0=2, share=F(1, 2), ratio0=4, ratio1=9, m_after=240000), "m1", pct),
    ("ktct-d3-07", accumulation, dict(m0=1, share=F(3, 5), ratio0=3, ratio1=7, m_after=230000), "fired_rate", pct),
    ("ktct-d3-08", accumulation, dict(m0=3, share=F(4, 5), ratio0=5, ratio1=20, workers=150, value_per_worker=2000), "K1", money),
    ("ktct-d3-09", accumulation, dict(m0=F(5, 2), share=F(2, 5), ratio0=4, ratio1=11, m_after=450000), "M0", money),
    # Type 4, accumulation + absolute surplus value. d4-01 is Bai 75 (p12), d4-02 is Bai 76 (p14).
    ("ktct-d4-01", combined, dict(m0=2, ratio0=9, hours0=9, growth=F(1, 5), new_value=900000), "acc_rate", pct),
    ("ktct-d4-02", combined, dict(m0=3, ratio0=7, hours0=8, growth=F(33, 100), capital_after=1031000), "acc_rate", pct),
    ("ktct-d4-03", combined, dict(m0=1, ratio0=4, hours0=8, growth=F(1, 4), new_value=400000), "P1", pct),
    ("ktct-d4-04", combined, dict(m0=2, ratio0=4, hours0=9, growth=F(1, 5), new_value=600000), "acc_rate", pct),
    ("ktct-d4-05", combined, dict(m0=3, ratio0=9, hours0=8, growth=F(1, 4), new_value=800000), "M1", money),
    ("ktct-d4-06", combined, dict(m0=2, ratio0=5, hours0=6, growth=F(1, 4), capital_after=725000), "acc_rate", pct),
    ("ktct-d4-07", combined, dict(m0=1, ratio0=3, hours0=8, growth=F(1, 5), capital_after=460000), "M1", money),
    ("ktct-d4-08", combined, dict(m0=F(3, 2), ratio0=4, hours0=10, growth=F(1, 5), new_value=500000), "P1", pct),
    ("ktct-d4-09", combined, dict(m0=F(5, 2), ratio0=6, hours0=7, growth=F(1, 5), new_value=350000), "m1", pct),
]

RESULTS = {qid: solver(**kwargs) for qid, solver, kwargs, _, _ in PROBLEMS}
CASES = {qid: "= " + fmt(RESULTS[qid][key]) for qid, _, _, key, fmt in PROBLEMS}

# The sheet's own answers for its eight worked problems.
assert RESULTS["ktct-d1-01"]["M1"] == 200000 and RESULTS["ktct-d1-02"]["M1"] == 35000
assert RESULTS["ktct-d2-01"]["M1"] == 792000 and RESULTS["ktct-d2-01"]["P1"] == F(1, 5)
assert RESULTS["ktct-d2-02"]["m1"] == F(7, 5) and RESULTS["ktct-d2-02"]["V0"] == 1000000
assert RESULTS["ktct-d3-01"]["M1"] == 158240 and RESULTS["ktct-d3-01"]["fired"] == 8
assert RESULTS["ktct-d3-02"]["m1"] == F(9, 2) and RESULTS["ktct-d3-02"]["M0"] == 300000
assert RESULTS["ktct-d4-01"]["m1"] == F(13, 5) and RESULTS["ktct-d4-01"]["C1"] == 3240000
assert RESULTS["ktct-d4-02"]["V"] == 100000 and RESULTS["ktct-d4-02"]["acc"] == 231000
# Accumulation never exceeds the surplus value it comes from.
for _qid, _r in RESULTS.items():
    assert "acc_rate" not in _r or 0 < _r["acc_rate"] <= 1, _qid
    assert "fired_rate" not in _r or 0 < _r["fired_rate"] < 1, _qid

if __name__ == "__main__":
    for _qid, _value in CASES.items():
        print(_qid, _value)
