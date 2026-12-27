#!/usr/bin/env python3
"""Harvest GRI results pages into a local history database.

Every GRI result row is a complete form line (date, track, distance,
grade, trap, pos, beaten-by, comment, win time, going, SP, est time,
sire, dam). Harvested across dates and tracks, this reconstructs the
form book — which powers replay backtesting, learned draw bias per
track+distance, and track-to-track time conversion.

Usage:
    python harvest.py CRK 2026-12-01 2026-12-26      # one track, date range
    python harvest.py ALL 2026-12-19 2026-12-20      # every track
    python harvest.py stats                           # what's in the db

Be polite: ~1 fetch/second, skips dates already harvested.
"""

from __future__ import annotations

import html as html_mod
import re
import sqlite3
import sys
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
DB_PATH = HERE / "data" / "history.db"
BASE = "https://www.grireland.ie/results/view-results/"

TRACKS = [
    "CML", "CRK", "DRY", "DBP", "DLK", "ECY", "GLY", "HRX", "KKY", "KWE",
    "LFD", "LMK", "LGD", "MGR", "NWB", "SPK", "THR", "TRL", "TRS", "WFD",
    "WFE", "YGL",
]

_HEADER_RE = re.compile(
    r"Race\s+(\d+)\s*-\s*(.*?)\(Grade\s*:\s*([^)]*)\)\s*(\w+)\s+(\d+)",
    re.DOTALL,
)
_TR_RE = re.compile(r"<tr>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
_TD_RE = re.compile(r"<td[^>]*>(.*?)(?:</td>|$)", re.DOTALL | re.IGNORECASE)
_TRAP_RE = re.compile(r'alt="Trap\s*(\d)"')
_TAG_RE = re.compile(r"<[^>]+>")


def _clean(cell: str) -> str:
    txt = _TAG_RE.sub("", cell)
    txt = html_mod.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def fetch(track: str, d: date) -> str:
    url = f"{BASE}?track={track}&date={d.strftime('%d-%b-%Y')}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_meeting(page: str) -> list[dict]:
    """Return one dict per runner row across all races on the page."""
    # race headers mark the slices
    headers = list(_HEADER_RE.finditer(page))
    rows: list[dict] = []
    for i, h in enumerate(headers):
        start = h.end()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(page)
        race_no = int(h.group(1))
        race_name = _clean(h.group(2))
        grade = _clean(h.group(3))
        try:
            distance = int(h.group(5))
        except ValueError:
            distance = None
        for tr in _TR_RE.findall(page[start:end]):
            tds = _TD_RE.findall(tr)
            if not tds:
                continue
            pos_txt = _clean(tds[0])
            m_pos = re.match(r"^(\d)\.?$", pos_txt)
            m_trap = _TRAP_RE.search(tr)
            if not m_pos or not m_trap or len(tds) < 3:
                continue
            gid = re.search(r"gid=([^\"&]+)", tr)
            cells = [_clean(t) for t in tds]
            # layout: pos, trap-img, name+sire (one td holds name, next dam
            # in some markups) — rely on fixed tail order instead:
            # ... prize, wt, win_time, by, going, est_time, sp, grade, comm
            tail = cells[-9:] if len(cells) >= 9 else [""] * 9
            sire = dam = ""
            links = re.findall(r"gid=[^\"&]+\"[^>]*>([^<]+)<", tr)
            name = _clean(links[0]) if links else _clean(tds[2])
            peds = re.findall(
                r'class="viewresults-pedigree-(?:sire|dam)"[^>]*>.*?>([^<]+)<',
                tr, re.DOTALL)
            if len(peds) >= 1:
                sire = _clean(peds[0])
            if len(peds) >= 2:
                dam = _clean(peds[1])
            rows.append({
                "race_no": race_no, "race_name": race_name, "grade": grade,
                "distance": distance, "pos": int(m_pos.group(1)),
                "trap": int(m_trap.group(1)), "dog": name,
                "dog_id": html_mod.unescape(gid.group(1)).replace("%20", " ") if gid else name,
                "sire": sire, "dam": dam,
                "prize": tail[0], "wt": tail[1], "win_time": tail[2],
                "by": tail[3], "going": tail[4], "est_time": tail[5],
                "sp": tail[6], "dog_grade": tail[7], "comment": tail[8],
            })
    return rows


def _db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS runs (
        date TEXT, track TEXT, race_no INTEGER, race_name TEXT, grade TEXT,
        distance INTEGER, pos INTEGER, trap INTEGER, dog TEXT, dog_id TEXT,
        sire TEXT, dam TEXT, prize TEXT, wt TEXT, win_time TEXT, by TEXT,
        going TEXT, est_time TEXT, sp TEXT, dog_grade TEXT, comment TEXT,
        PRIMARY KEY (date, track, race_no, trap))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS meetings (
        date TEXT, track TEXT, races INTEGER, harvested_at TEXT,
        PRIMARY KEY (date, track))""")
    return conn


def harvest(tracks: list[str], start: date, end: date) -> None:
    conn = _db()
    d = start
    fetched = 0
    while d <= end:
        for track in tracks:
            done = conn.execute(
                "SELECT 1 FROM meetings WHERE date=? AND track=?",
                (d.isoformat(), track)).fetchone()
            if done:
                continue
            try:
                page = fetch(track, d)
            except Exception as exc:  # noqa: BLE001 - log and continue
                print(f"  {track} {d}: fetch failed: {exc}")
                continue
            fetched += 1
            time.sleep(1.0)
            rows = parse_meeting(page)
            races = len({r["race_no"] for r in rows})
            conn.execute(
                "INSERT OR REPLACE INTO meetings VALUES (?,?,?,datetime('now'))",
                (d.isoformat(), track, races))
            for r in rows:
                conn.execute(
                    "INSERT OR REPLACE INTO runs VALUES "
                    "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (d.isoformat(), track, r["race_no"], r["race_name"],
                     r["grade"], r["distance"], r["pos"], r["trap"],
                     r["dog"], r["dog_id"], r["sire"], r["dam"], r["prize"],
                     r["wt"], r["win_time"], r["by"], r["going"],
                     r["est_time"], r["sp"], r["dog_grade"], r["comment"]))
            conn.commit()
            if rows:
                print(f"  {track} {d}: {races} races, {len(rows)} runs")
        d += timedelta(days=1)
    print(f"done: {fetched} pages fetched")


def stats() -> None:
    conn = _db()
    total, = conn.execute("SELECT COUNT(*) FROM runs").fetchone()
    meets, = conn.execute(
        "SELECT COUNT(*) FROM meetings WHERE races > 0").fetchone()
    print(f"{total} runs across {meets} meetings")
    for row in conn.execute(
            "SELECT track, COUNT(DISTINCT date), COUNT(*) FROM runs "
            "GROUP BY track ORDER BY 3 DESC"):
        print(f"  {row[0]}: {row[1]} meetings, {row[2]} runs")


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "stats":
        stats()
        return 0
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    track_arg = sys.argv[1].upper()
    tracks = TRACKS if track_arg == "ALL" else [track_arg]
    start = date.fromisoformat(sys.argv[2])
    end = date.fromisoformat(sys.argv[3])
    harvest(tracks, start, end)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
