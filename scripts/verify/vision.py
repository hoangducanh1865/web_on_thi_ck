"""Numeric answers for L7 (detection, YOLO) and L8 (segmentation)."""

import math


def iou(a, b):
    """Boxes are (x1, y1, x2, y2), L7 Object detection p37."""
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area_a + area_b - inter)


def rpn_outputs(w, h, k):
    """WHk anchors with 2k scores and 4k coordinates per location, p61-62."""
    return w * h * k, w * h * (2 * k + 4 * k)


def box_regression(p, d):
    """g_x = p_w d_x + p_x, g_w = p_w exp(d_w) and the same for y, h, p31."""
    return (
        p[2] * d[0] + p[0],
        p[3] * d[1] + p[1],
        p[2] * math.exp(d[2]),
        p[3] * math.exp(d[3]),
    )


def yolo_v1_depth(b, c):
    return b * 5 + c


def yolo_v2_depth(b, c):
    """B * (4 + 1 + C), YOLOv2 deck p30."""
    return b * (4 + 1 + c)


def yolo_v3_boxes(size, per_scale=3):
    """Strides 32, 16, 8, YOLOv3 deck p9 and p25."""
    return sum((size // s) ** 2 * per_scale for s in (32, 16, 8))


def reorg(h, c, factor=2):
    return f"{h // factor}x{h // factor}x{c * factor**2}"


def dice(tp, fp, fn):
    return 2 * tp / (2 * tp + fp + fn)


def jaccard(tp, fp, fn):
    return tp / (tp + fp + fn)


def focal(p, gamma):
    """FL(p_t) = -(1 - p_t)^gamma log(p_t), L8 p37."""
    return -((1 - p) ** gamma) * math.log(p)


def tversky_loss(tp, fp, fn, alpha, beta):
    """1 - TP / (TP + alpha FP + beta FN), L8 p39."""
    return 1 - tp / (tp + alpha * fp + beta * fn)


G = box_regression((50, 50, 20, 40), (0.5, -0.25, math.log(2), 0))
ANCHORS, RPN_OUT = rpn_outputs(14, 14, 9)

CASES = {
    "dl-easy-25": f"7x7x{yolo_v1_depth(2, 20)}",
    "dl-hard-22": iou((0, 0, 4, 4), (2, 2, 6, 6)),
    "dl-hard-23": f"{ANCHORS:,} anchor; {RPN_OUT:,} đầu ra",
    "dl-hard-24": "(" + ", ".join(f"{v:.0f}" for v in G) + ")",
    "dl-hard-25": 13 * 13 * yolo_v2_depth(5, 80),
    "dl-hard-26": yolo_v3_boxes(416),
    "dl-hard-27": f"b_x = {0.5 + 3}, b_w = {1.5 * math.exp(math.log(2)):.0f}",
    "dl-hard-28": f"Dice = {dice(40, 10, 10):.1f}, IoU ≈ {jaccard(40, 10, 10):.3f}",
    "dl-hard-29": focal(0.9, 2),
    "dl-hard-30": tversky_loss(30, 10, 20, 0.3, 0.7),
    "dl-mix-27": reorg(52, 256),
}
