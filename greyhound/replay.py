#!/usr/bin/env python3
"""Replay backtest: score historical races blind and tally the outcome.

For each race in the harvested history (from REPLAY_FROM onward), each
runner's form is rebuilt from the database as it stood BEFORE that date,
the race is scored with the live engine, and the selection is settled at
actual SP. Draw bias is computed only from races before the replay
window — no future leakage anywhere.

Known limitation: GRI results pages carry no sectionals or running
lines, so early pace replays from comments only (QAw/EP/SlAw). The live
engine with card splits should do better than these numbers, not worse.

Usage:  python replay.py [from_date]      (default 2026-11-10)
"""

from __future__ import annotations

import re
import sqlite3
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scorer import score_race  # noqa: E402

DB_PATH = Path(__file__).parent / "data" / "history.db"
SECS_PER_LENGTH = 0.07

_SP_RE = re.compile(r"^(\d+)/(\d+)")


def sp_decimal(sp: str) -> float | None:
    """'4/5F' -> 1.8 (decimal odds). None when unparseable."""
    sp = (sp or "").strip().upper()
    if sp.startswith("EVEN"):
        return 2.0
    m = _SP_RE.match(sp)
    if not m:
        return None
    return 1.0 + int(m.group(1)) / int(m.group(2))


def _f(x) -> float | None:
    try:
        v = float(x)
        return v if v > 0 else None
    except (TypeError, ValueError):
        return None


def build_bias(conn, before: str) -> dict:
    bias: dict = {}
    for trk, dist in conn.execute(
            """SELECT track, distance FROM runs WHERE pos=1 AND date<?
               AND distance IS NOT NULL GROUP BY track, distance
               HAVING COUNT(*) >= 30""", (before,)):
        stats = {"races": 0}
        for trap, wins in conn.execute(
                """SELECT trap, COUNT(*) FROM runs WHERE track=? AND
                   distance=? AND pos=1 AND date<? GROUP BY trap""",
                (trk, dist, before)):
            stats[str(trap)] = wins
            stats["races"] += wins
        bias.setdefault(trk, {})[str(dist)] = stats
    return bias


def runner_from_history(conn, dog_id: str, race_date: str, trap: int) -> dict | None:
    prior = conn.execute(
        """SELECT date, track, distance, grade, trap, pos, est_time,
                  win_time, comment FROM runs
           WHERE dog_id=? AND date<? ORDER BY date DESC LIMIT 5""",
        (dog_id, race_date)).fetchall()
    if len(prior) < 2:
        return None
    d0 = date.fromisoformat(race_date)
    runs = []
    for (rd, trk, dist, gd, tp, pos, est, wt, comm) in prior:
        est_f, wt_f = _f(est), _f(wt)
        beaten = None
        if est_f and wt_f and est_f >= wt_f:
            # win_time is the race's winning time; est is going-corrected,
            # so this slightly overstates lengths on slow going. Fine for
            # near-miss banding.
            beaten = round((est_f - wt_f) / SECS_PER_LENGTH, 2)
        runs.append({
            "days_ago": (d0 - date.fromisoformat(rd)).days,
            "pos": pos, "trap": tp, "split": None, "calc_time": est_f,
            "grade": gd or None, "distance": dist, "track": trk,
            "positions": "", "comment": comm or "", "win_time": wt_f,
            "beaten_by": beaten,
        })
    starts = conn.execute(
        "SELECT COUNT(*), SUM(pos=1), SUM(pos=2), SUM(pos=3) FROM runs "
        "WHERE dog_id=? AND date<?", (dog_id, race_date)).fetchone()
    career = None
    if starts and starts[0] >= 8:
        career = {"starts": starts[0], "wins": starts[1] or 0,
                  "seconds": starts[2] or 0, "thirds": starts[3] or 0}
    runner = {"trap": trap, "name": dog_id, "style": "M", "recent_runs": runs}
    if career:
        runner["career"] = career
    return runner


def main() -> int:
    replay_from = sys.argv[1] if len(sys.argv) > 1 else "2026-11-10"
    conn = sqlite3.connect(DB_PATH)
    bias = build_bias(conn, replay_from)

    races = conn.execute(
        """SELECT date, track, race_no, grade, distance FROM runs
           WHERE date>=? GROUP BY date, track, race_no
           HAVING COUNT(*) BETWEEN 5 AND 6""", (replay_from,)).fetchall()

    n = hits = top2 = 0
    staked = returned = 0.0
    by_band: dict = defaultdict(lambda: [0, 0, 0.0, 0.0])
    by_conf: dict = defaultdict(lambda: [0, 0, 0.0, 0.0])
    fav_hits = 0
    fav_staked = fav_returned = 0.0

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
            continue  # too many unknown dogs to score honestly
        scored = score_race(
            {"race_no": rno, "grade": gd, "distance": dist,
             "runners": runners}, trk, bias)
        sel = scored["selection"]
        pos, spd = results.get(sel["trap"], (None, None))
        if pos is None or spd is None:
            continue
        n += 1
        won = pos == 1
        hits += won
        top2 += pos <= 2
        staked += 1
        returned += spd if won else 0.0

        band = "80+" if sel["score"] >= 80 else \
               "70-79" if sel["score"] >= 70 else \
               "60-69" if sel["score"] >= 60 else \
               "50-59" if sel["score"] >= 50 else "<50"
        for key, table in ((band, by_band), (sel["confidence"], by_conf)):
            t = table[key]
            t[0] += 1
            t[1] += won
            t[2] += 1
            t[3] += spd if won else 0.0

        # favourite benchmark: lowest SP in the race
        fav_trap = min(
            (t for t in results if results[t][1]),
            key=lambda t: results[t][1], default=None)
        if fav_trap is not None:
            fpos, fspd = results[fav_trap]
            fav_hits += fpos == 1
            fav_staked += 1
            fav_returned += fspd if fpos == 1 else 0.0

    def line(label, cnt, won, stk, ret):
        roi = 100 * (ret - stk) / stk if stk else 0.0
        print(f"  {label:<10} {cnt:>5} races  strike {100*won/cnt if cnt else 0:>5.1f}%  ROI {roi:>+6.1f}%")

    print(f"REPLAY from {replay_from}: {n} races scored (1pt at SP)")
    line("engine", n, hits, staked, returned)
    print(f"  {'top-2':<10} {n:>5} races  strike {100*top2/n if n else 0:>5.1f}%")
    line("favourite", int(fav_staked), fav_hits, fav_staked, fav_returned)
    print("\nby score band:")
    for band in ("80+", "70-79", "60-69", "50-59", "<50"):
        if band in by_band:
            line(band, *[by_band[band][0], by_band[band][1],
                         by_band[band][2], by_band[band][3]])
    print("\nby confidence:")
    for conf in ("HIGH", "MEDIUM", "LOW"):
        if conf in by_conf:
            line(conf, *[by_conf[conf][0], by_conf[conf][1],
                         by_conf[conf][2], by_conf[conf][3]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
