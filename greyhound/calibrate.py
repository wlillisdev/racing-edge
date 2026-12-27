#!/usr/bin/env python3
"""Fit component weights on historical races (conditional logit).

Train on November 2026 races, test blind on December 2026. The model:
P(winner = i) = softmax(w · components_i) over the runners in a race —
the standard conditional logit for race outcomes. Features are the
engine's own component scores, so a fitted w is a reweighting of the
hand-set components, directly installable as scorer weights.

Prints train/test strike and ROI vs the unfitted engine and the
favourite on the SAME test races. Writes weights.json only when run
with --save (do that only if the test numbers earn it).
"""

from __future__ import annotations

import json
import pickle
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from replay import DB_PATH, build_bias, runner_from_history, sp_decimal  # noqa: E402
from scorer import score_race  # noqa: E402

FEATURES = [
    "early_pace", "time_form", "trap_style", "grade_edge", "recency",
    "consistency", "remarks", "run_line", "trip_change", "track_aff",
    "draw_record", "near_miss", "habit", "red_flags", "chaos",
]
TRAIN_END = "2026-12-01"


def collect(conn, replay_from: str):
    bias = build_bias(conn, replay_from)
    races = conn.execute(
        """SELECT date, track, race_no, grade, distance FROM runs
           WHERE date>=? GROUP BY date, track, race_no
           HAVING COUNT(*) BETWEEN 5 AND 6""", (replay_from,)).fetchall()
    data = []
    for (rd, trk, rno, gd, dist) in races:
        field = conn.execute(
            """SELECT trap, dog_id, pos, sp FROM runs
               WHERE date=? AND track=? AND race_no=?""",
            (rd, trk, rno)).fetchall()
        runners, results = [], {}
        for trap, dog_id, pos, sp in field:
            results[trap] = (pos, sp_decimal(sp))
            r = runner_from_history(conn, dog_id, rd, trap)
            if r:
                runners.append(r)
        if len(runners) < 5:
            continue
        scored = score_race({"race_no": rno, "grade": gd, "distance": dist,
                             "runners": runners}, trk, bias)
        X, winner_idx, sps, old_scores = [], None, [], []
        rows = scored["runners"]
        for i, r in enumerate(rows):
            comps = r["components"]
            X.append([float(comps.get(f, 0.0)) for f in FEATURES])
            pos, spd = results.get(r["trap"], (None, None))
            sps.append(spd)
            old_scores.append(r["score"])
            if pos == 1:
                winner_idx = i
        if winner_idx is None or any(s is None for s in sps):
            continue
        data.append({"date": rd, "X": np.array(X), "y": winner_idx,
                     "sps": sps, "old": old_scores})
    return data


def fit(train, l2=0.01, lr=0.02, iters=1500):
    """Vectorised conditional logit: pad races to 6 runners, mask absents."""
    k = len(FEATURES)
    n = len(train)
    X = np.zeros((n, 6, k))
    mask = np.zeros((n, 6), dtype=bool)
    y = np.zeros(n, dtype=int)
    for i, r in enumerate(train):
        m = len(r["X"])
        X[i, :m] = r["X"]
        mask[i, :m] = True
        y[i] = r["y"]
    flat = X[mask]
    mu, sd = flat.mean(0), flat.std(0)
    sd[sd == 0] = 1.0
    Xn = (X - mu) / sd
    Xn[~mask] = 0.0
    onehot = np.zeros((n, 6))
    onehot[np.arange(n), y] = 1.0
    w = np.zeros(k)
    for _ in range(iters):
        z = Xn @ w
        z[~mask] = -1e9
        z -= z.max(1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(1, keepdims=True)
        grad = np.einsum("nj,njk->k", p - onehot, Xn) / n + l2 * w
        w -= lr * grad
    return w, w / sd, mu, sd


def evaluate(data, pick_fn, label):
    n = hits = 0
    ret = 0.0
    for r in data:
        i = pick_fn(r)
        n += 1
        if i == r["y"]:
            hits += 1
            ret += r["sps"][i]
    roi = 100 * (ret - n) / n if n else 0.0
    print(f"  {label:<22} {n:>4} races  strike {100*hits/n:>5.1f}%  ROI {roi:>+6.1f}%")
    return hits / n if n else 0, roi


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    replay_from = next((a for a in sys.argv[1:] if not a.startswith("--")),
                       "2026-11-10")
    cache = Path(__file__).parent / "data" / f"replay_cache_{replay_from}.pkl"
    if cache.exists():
        print(f"loading cached replay from {cache.name}")
        data = pickle.loads(cache.read_bytes())
    else:
        print(f"collecting replayed races from {replay_from} (this takes a while)...")
        data = collect(conn, replay_from)
        cache.write_bytes(pickle.dumps(data))
    train = [r for r in data if r["date"] < TRAIN_END]
    test = [r for r in data if r["date"] >= TRAIN_END]
    print(f"{len(train)} train races (Nov), {len(test)} test races (Dec)")

    w, w_raw, mu, sd = fit(train)
    # regularisation sweep: choose L2 on a validation split INSIDE the
    # training month; December stays blind until the final evaluation.
    val_cut = "2026-11-25"
    sub = [r for r in train if r["date"] < val_cut]
    val = [r for r in train if r["date"] >= val_cut]
    best_l2, best_val = None, -1.0
    for l2 in (0.01, 0.03, 0.1, 0.3, 1.0, 3.0):
        wi, _, mui, sdi = fit(sub, l2=l2)
        hits = sum(
            1 for r in val
            if int(np.argmax(((r["X"] - mui) / sdi) @ wi)) == r["y"])
        rate = hits / len(val)
        print(f"  l2={l2:<5} val strike {100*rate:.1f}%")
        if rate > best_val:
            best_val, best_l2 = rate, l2
    print(f"chosen l2={best_l2}; refitting on all of November")
    w, w_raw, mu, sd = fit(train, l2=best_l2)
    print("\nfitted weights (normalised space):")
    for f, wi in sorted(zip(FEATURES, w), key=lambda t: -abs(t[1])):
        print(f"  {f:<12} {wi:+.3f}")

    def pick_fitted(r):
        return int(np.argmax(((r["X"] - mu) / sd) @ w))

    def pick_old(r):
        return int(np.argmax(r["old"]))

    def pick_fav(r):
        return int(np.argmin(r["sps"]))

    print("\nTEST (December, blind):")
    evaluate(test, pick_fitted, "fitted weights")
    evaluate(test, pick_old, "hand-set weights")
    evaluate(test, pick_fav, "favourite")
    print("\nTRAIN (November, for reference only — not evidence):")
    evaluate(train, pick_fitted, "fitted weights")
    evaluate(train, pick_old, "hand-set weights")

    if "--save" in sys.argv:
        out = {"features": FEATURES, "mu": mu.tolist(), "sd": sd.tolist(),
               "w": w.tolist(), "trained_on": f"2026-11-10..{TRAIN_END}"}
        path = Path(__file__).parent / "weights.json"
        path.write_text(json.dumps(out, indent=2))
        print(f"\nsaved {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
