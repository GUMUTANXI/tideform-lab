"""Rebuild the conditional model on our authored design grammar. No pretrained model."""

import json

import numpy as np

from .latent import AXES, DATA, KINDS, MODS, forward

# Each row is an art director's vector for a family. The 12 dimensions are documented.
CENTERS = np.array(
    [
        [0.52, 0.59, 0.65, 0.46, 0.57, 0.43, 0.58, 0.62, 0.61, 0.49, 0.49, 0.44],
        [0.59, 0.67, 0.39, 0.48, 0.42, 0.38, 0.45, 0.64, 0.59, 0.53, 0.44, 0.55],
        [0.66, 0.57, 0.23, 0.50, 0.52, 0.51, 0.36, 0.70, 0.78, 0.65, 0.48, 0.68],
        [0.44, 0.57, 0.31, 0.46, 0.51, 0.55, 0.48, 0.67, 0.49, 0.29, 0.53, 0.45],
        [0.60, 0.61, 0.56, 0.55, 0.57, 0.41, 0.51, 0.62, 0.44, 0.42, 0.43, 0.53],
        [0.45, 0.52, 0.30, 0.50, 0.44, 0.55, 0.43, 0.59, 0.67, 0.32, 0.50, 0.38],
    ],
    dtype=float,
)
# Marginal observed changes from an authored style exercise, per concept group.
SHIFT = np.array(
    [
        [0.08, 0, 0, 0, 0.08, -0.26, -0.03, 0, -0.04, 0.08, 0, -0.1],
        [-0.09, 0.05, 0.02, 0, -0.08, 0.30, 0.10, 0, 0.10, -0.12, 0, 0.14],
        [-0.26, -0.06, -0.16, 0, 0.15, -0.06, 0.04, 0, -0.09, -0.28, 0, -0.25],
        [0.28, 0.04, 0.10, 0, -0.13, 0.03, -0.05, 0.08, 0.07, 0.2, 0, 0.15],
        [0.01, 0.14, 0.28, -0.2, 0.09, 0.04, -0.04, 0.1, 0.04, 0.12, 0.08, 0.05],
        [-0.06, -0.09, -0.23, 0.05, -0.03, 0, 0.01, -0.07, 0, -0.04, 0, -0.06],
        [0.01, 0.24, 0.04, 0, -0.10, 0.06, 0.03, -0.06, 0, 0.03, 0, 0.01],
        [0, -0.26, -0.03, 0, 0.05, 0, 0.02, 0.07, 0, 0, 0, -0.04],
        [-0.10, -0.05, -0.12, 0, 0.21, -0.09, 0.11, -0.09, -0.12, -0.08, 0, -0.14],
        [0, 0, 0, 0, 0, 0.06, 0, 0, 0.28, 0.06, 0, 0.13],
        [0, -0.08, -0.04, 0.03, 0.10, 0.04, 0.24, 0.05, 0.02, 0.05, -0.03, 0.01],
        [0.05, 0.02, 0.05, -0.05, -0.04, 0, -0.04, 0, 0.1, 0.35, 0, 0.08],
    ]
)
PROJECT = np.array(
    [
        [0.20, 0.04, 0.03, 0, 0.03, 0, -0.03, 0.10, 0.03, 0, 0.07, 0.13],
        [0, 0.16, -0.05, 0.03, 0.05, 0.02, 0.11, 0.04, 0, -0.08, 0.03, 0.02],
        [0.02, -0.03, 0.15, 0.16, -0.07, 0.10, 0, 0.04, 0.08, 0.03, 0.09, 0],
        [0.04, 0, 0, -0.18, 0, 0.08, 0.02, -0.01, 0.03, 0.10, 0.22, -0.05],
    ]
)


def generate(r, n):
    family = np.eye(len(KINDS))[r.integers(0, len(KINDS), size=n)]
    share = r.uniform(0, 0.4, (n, 1)) * (r.random((n, 1)) > 0.50)
    family = family * (1 - share) + np.eye(len(KINDS))[r.integers(0, len(KINDS), size=n)] * share
    mod = (r.random((n, len(MODS))) < 0.19) * r.uniform(0.55, 1, (n, len(MODS)))
    for a, b in [(0, 1), (2, 3), (4, 5), (6, 7)]:
        mod[mod[:, a] > 0, b] = 0
    style = r.random((n, 4)) * 2 - 1
    y = family @ CENTERS + mod @ SHIFT + style @ PROJECT
    y[:, 5] -= 0.19 * mod[:, 3] * y[:, 0]
    y[:, 1] += 0.12 * family[:, 0] * np.sin(np.pi * style[:, 0])
    y[:, 6] -= 0.09 * family[:, 2] * mod[:, 4]
    y[:, 4] += 0.16 * style[:, 1] * style[:, 2]
    return np.hstack([family, mod, style]), np.clip(y, 0.065, 0.94)


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Verify or rebuild the local synthetic motif model"
    )
    parser.add_argument("--write", action="store_true", help="replace the bundled parameters")
    cli = parser.parse_args()

    r = np.random.default_rng(46191)
    x, y = generate(r, 4096)
    a, b = generate(r, 640)
    params = [
        r.normal(0, 0.25, (x.shape[1], 40)),
        np.zeros(40),
        r.normal(0, 0.16, (40, len(AXES))),
        np.zeros(len(AXES)),
    ]
    m = [np.zeros_like(v) for v in params]
    v = [np.zeros_like(v) for v in params]
    for t in range(1, 2201):
        ix = r.choice(len(x), 128, replace=False)
        batch = x[ix]
        h = np.tanh(batch @ params[0] + params[1])
        z = forward(batch, params)
        d = (z - y[ix]) * z * (1 - z) / len(ix)
        dh = (d @ params[2].T) * (1 - h * h)
        g = [batch.T @ dh, dh.sum(0), h.T @ d, d.sum(0)]
        for j, p in enumerate(params):
            m[j] = 0.9 * m[j] + 0.1 * g[j]
            v[j] = 0.999 * v[j] + 0.001 * g[j] ** 2
            p -= 0.008 * (m[j] / (1 - 0.9**t)) / (np.sqrt(v[j] / (1 - 0.999**t)) + 1e-8)
    layers = [p.round(7).tolist() for p in params]
    pred = forward(a, [np.asarray(k) for k in layers])
    mae = float(np.abs(pred - b).mean())
    baseline = float(np.abs(y.mean(0) - b).mean())
    if not mae < baseline * 0.33:
        raise RuntimeError("Fit check failed")
    package = dict(
        version="tide-mlp-1",
        axes=list(AXES),
        themes=list(KINDS),
        modifiers=list(MODS),
        layers=layers,
        validation=dict(
            seed=46191,
            train=len(x),
            synthetic_holdout=len(a),
            mean_absolute_error=round(mae, 6),
            constant_error=round(baseline, 6),
        ),
    )
    if cli.write:
        (DATA / "model.json").write_text(json.dumps(package, separators=(",", ":")) + "\n")
    else:
        stored = json.loads((DATA / "model.json").read_text())
        y_hat = forward(a, [np.asarray(k) for k in stored["layers"]])
        stored_mae = float(np.abs(y_hat - b).mean())
        if stored_mae >= baseline * 0.33 or abs(stored_mae - mae) > 0.002:
            raise ValueError("The saved and rebuilt models disagree on synthetic calibration")
        print("Bundled model MAE", round(stored_mae, 6))
    print(package["validation"])


if __name__ == "__main__":
    main()
