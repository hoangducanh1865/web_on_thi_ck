"""Numeric answers for L3 (ConvNet). Convention: ops = 2 x MAC.

Formulas: conv summary L3 p27, pooling summary L3 p32, worked conv1 L3 p47.
"""


def conv_out(size, k, p=0, s=1):
    """Rounds down, as the AlexNet table does: (56 - 3) / 2 + 1 gives 27, L3 p46."""
    return (size - k + 2 * p) // s + 1


def pool_out(size, k, s):
    return conv_out(size, k, 0, s)


def conv_params(c_in, c_out, k, bias=True):
    return c_out * c_in * k * k + (c_out if bias else 0)


def conv_macs(c_in, c_out, k, h_out, w_out):
    """Output elements times the MACs needed for each one, L3 p47."""
    return (c_out * h_out * w_out) * (c_in * k * k)


def ops(macs):
    return 2 * macs


def shape(*dims):
    return "x".join(str(d) for d in dims)


def fc_params(n_in, n_out, bias=True):
    return n_in * n_out + (n_out if bias else 0)


def same_padding(k):
    """'Same' padding for stride 1, L3 p28."""
    return (k - 1) // 2


def lenet_total():
    """Layer table of Bai tap 2, L3 p36, with a 1 x 28 x 28 input."""
    h = pool_out(conv_out(28, 5, 2, 1), 2, 2)
    h = pool_out(conv_out(h, 5, 2, 1), 2, 2)
    assert 50 * h * h == 2450
    return (
        conv_params(1, 20, 5)
        + conv_params(20, 50, 5)
        + fc_params(2450, 500)
        + fc_params(500, 10)
    )


def alexnet_shapes():
    """conv1 ... pool5 of Bai tap 3, L3 p46; returns H after each layer."""
    h = conv_out(227, 11, 2, 4)  # conv1
    h1 = h
    h = pool_out(h, 3, 2)  # pool1
    h = conv_out(h, 5, 2, 1)  # conv2
    h2 = h
    h = pool_out(h, 3, 2)  # pool2
    for _ in range(3):
        h = conv_out(h, 3, 1, 1)  # conv3, conv4, conv5
    return h1, h2, pool_out(h, 3, 2)  # pool5


H_CONV1, H_CONV2, H_POOL5 = alexnet_shapes()
assert (H_CONV1, H_CONV2, H_POOL5) == (56, 27, 6)
FC_VGG_IN = 7 * 7 * 512
NAIVE_INCEPTION = sum(
    conv_macs(256, c, k, 28, 28) for c, k in ((128, 1), (192, 3), (96, 5))
)

CASES = {
    "dl-orig-10a": shape(10, conv_out(32, 5, 2, 1), conv_out(32, 5, 2, 1)),
    "dl-orig-10b": conv_params(3, 10, 5),
    "dl-orig-10c": ops(conv_macs(3, 10, 5, 32, 32)),
    "dl-orig-10d": ops(conv_macs(3, 64, 11, H_CONV1, H_CONV1)),
    "dl-orig-10e": shape(64, pool_out(56, 3, 2), pool_out(56, 3, 2)) + "; 0 tham số",
    "dl-orig-10f": conv_params(20, 50, 5),
    "dl-orig-10g": conv_params(64, 32, 1),
    "dl-easy-05": shape(conv_out(7, 3), conv_out(7, 3)),
    "dl-easy-06": same_padding(5),
    "dl-easy-07": 0,
    "dl-med-06": shape(16, conv_out(128, 4, 1, 2), conv_out(128, 4, 1, 2)),
    "dl-med-07": conv_params(16, 32, 3),
    "dl-hard-05": ops(conv_macs(64, 192, 5, H_CONV2, H_CONV2)),
    "dl-hard-06": lenet_total(),
    "dl-hard-07": conv_params(3, 64, 3, False) + conv_params(64, 64, 3, False),
    "dl-hard-08": conv_params(256, 256, 7, False) - 3 * conv_params(256, 256, 3, False),
    "dl-hard-09": NAIVE_INCEPTION,
    "dl-hard-10": fc_params(256 * H_POOL5 * H_POOL5, 4096),
    "dl-mix-06": shape(pool_out(pool_out(28, 2, 2), 2, 2), pool_out(14, 2, 2)),
    "dl-mix-07": 192 * H_CONV2 * H_CONV2 * 4 / 1024,
    "dl-mix-10": fc_params(FC_VGG_IN, 4096, False),
}
