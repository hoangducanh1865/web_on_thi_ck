"""Numeric answers for L9 (RNN, LSTM, GRU).

n = input size, m = hidden size. Every W maps [x_t; h_{t-1}] to R^m, so one W has
m * (n + m) entries. Equations: RNN L9 p19, p22; LSTM L9 p44-47; GRU L9 p55-57.
"""


def one_w(n, m):
    return m * (n + m)


def rnn_params(n, m, n_out):
    """W plus the output layer W_y of y_t = softmax(W_y h_t), L9 p22."""
    return one_w(n, m) + n_out * m


def lstm_params(n, m):
    """W_g, W_i, W_f, W_o and b_i, b_f, b_o; g_t has no bias, L9 p44-46."""
    return 4 * one_w(n, m) + 3 * m


def gru_params(n, m):
    """W_r, W, W_z and the biases of r_t and z_t, L9 p55-57."""
    return 3 * one_w(n, m) + 2 * m


def gru_step(z, h_prev, h_new):
    """h_t = (1 - z_t) h_{t-1} + z_t h'_t, L9 p57."""
    return (1 - z) * h_prev + z * h_new


CASES = {
    "dl-orig-06a": rnn_params(31, 100, 31),
    "dl-orig-06b": lstm_params(31, 100),
    "dl-orig-06c": gru_params(28, 400),
    "dl-orig-07": 2,
    "dl-hard-32": 2 * one_w(50, 200),
    "dl-hard-33": round(1 - 0.99**2, 6),
    "dl-mix-32": gru_step(0.25, 4, 8),
}
