"""Numeric results behind the XSTK reference solutions (Đề số 1, MI2020, 2025.2)."""

import math
from fractions import Fraction

# Cau 1
P_DEFECT, P_FLAG_DEFECT, P_FLAG_OK = 0.04, 0.9, 0.05
flagged = P_DEFECT * P_FLAG_DEFECT + (1 - P_DEFECT) * P_FLAG_OK
both = P_DEFECT * P_FLAG_DEFECT**2
defect_given_two = both / (both + (1 - P_DEFECT) * P_FLAG_OK**2)

# Cau 2: X ~ U[2, 8], Y = 2X + 5, CLT with n = 50 and the exam's Phi(2)
mean_x, var_x = (2 + 8) / 2, (8 - 2) ** 2 / 12
z2 = (5.4898 - mean_x) / math.sqrt(var_x / 50)
PHI_2 = 0.9772
clt_probability = 2 * PHI_2 - 1

# Cau 3: integral of k x^2 over 0 < y < x < 3 is k * 3^4 / 4
k = Fraction(4, 3**4)

# Cau 4: grouped sample
VALUES = (12, 14, 16, 18, 20, 22, 24)
COUNTS = (11, 12, 16, 20, 14, 18, 9)
n = sum(COUNTS)
xbar = sum(x * c for x, c in zip(VALUES, COUNTS)) / n
s2 = sum(c * (x - xbar) ** 2 for x, c in zip(VALUES, COUNTS)) / (n - 1)
s = math.sqrt(s2)
upper_bound = xbar + 1.645 * s / math.sqrt(n)
f_a = sum(c for x, c in zip(VALUES, COUNTS) if x > 20) / n
n_needed = math.ceil(1.96**2 * f_a * (1 - f_a) / 0.06**2)
z_mean = (xbar - 20) / (s / math.sqrt(n))
z_prop = (f_a - 0.2) / math.sqrt(0.2 * 0.8 / n)

assert n == 100
assert round(z2, 2) == 2.0  # the exam uses sigma rounded to 0.2449

CASES = {
    "xstk-de1-cau1:a": flagged,
    "xstk-de1-cau1:b": defect_given_two,
    "xstk-de1-cau2:ey": 2 * mean_x + 5,
    "xstk-de1-cau2:vy": 4 * var_x,
    "xstk-de1-cau2:b": clt_probability,
    "xstk-de1-cau3:k": float(k),
    "xstk-de1-cau4:xbar": xbar,
    "xstk-de1-cau4:s": s,
    "xstk-de1-cau4:a": upper_bound,
    "xstk-de1-cau4:f": f_a,
    "xstk-de1-cau4:n_needed": n_needed,
    "xstk-de1-cau4:n_more": n_needed - n,
    "xstk-de1-cau4:z_mean": z_mean,
    "xstk-de1-cau4:z_prop": z_prop,
}
