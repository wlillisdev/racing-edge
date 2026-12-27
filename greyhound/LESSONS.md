# Calibration Journal — the memory of this system

Every result autopsy writes an entry here. This file is the system's
long-term memory: chat sessions end, this survives. **Read this before
scoring any card. Add an entry after every logged result that taught
something. Never delete entries — superseded lessons get struck through
with a note, because knowing what we used to believe wrongly is also
knowledge.**

The loop, always in this order:

1. Score the card BEFORE the race. The engine's call is the logged call.
2. Log the result with `log_result.py` BEFORE touching the scorer — the
   log records what the method believed at prediction time. No revisionism.
3. Autopsy: join the dots between the form lines and the result comment.
4. Only encode a fix if it's a GENERAL form-reading truth the result
   exposed — never a patch that merely makes one race come right.
5. Commit with the lesson in the message.

---

## 2026-07-03 — Cork R2 (A7 525): engine pick 5th, winner was our 3rd at 5/2

**Result:** 1st Ballysloe Archie (T6, 5/2, "Ld 1, drclr"), 2nd Clongeel
Swannie (T4, EVENS, 2 career starts), 3rd Rosstemple Bowi, 5th Klassy
Jack (engine's pick, "SlAw, NvShw" — again).

**Lesson 1 — stale class times are ghosts.** Klassy Jack topped the
clock (29.86 in old A5 company) and had a +9 grade drop. But he was
0-for-11 career, beaten 7-11L in his recent runs with NO trouble
comments, NvShw three times. The grader wasn't giving him easier races;
the grader was chasing him downhill. *Encoded: grade drops only score as
opportunity when the beaten runs carry excuses; drop demotion is
exempted when the latest run was a win (that's not a declining dog).*

**Lesson 2 — warnings multiply.** Chronic non-winner + poor draw record
+ decline drop + slow-away habit: any three together mean the numbers
overrate the dog. *Encoded: RED FLAGS STACK, −5.*

**Lesson 3 — the freshest runs carry the trip signal.** Archie's two
most recent runs were sprints (QAw, EP) — speed being sharpened for a
step back up. Three year-old route runs buried that under a majority
vote. *Encoded: trip change reads the last 1–2 runs only.*

**Lesson 4 — no split ≠ no pace opinion.** Sprint lines print no
sectional, but "22" first calls and QAw comments said Archie would lead
the bend. He did, by the first turn, race over. *Encoded: pace inferred
from comments/first-calls when splits are missing.*

**Lesson 5 — the market sees the trials.** Swannie: 2 career starts,
form book nearly empty, three trials — and sent off at EVENS. Connections
knew. *Encoded: market_whisper flag when forecast odds ≤ 2.5 on a ≤4-start
dog. Get forecast prices onto cards whenever possible.*

**Lesson 6 — results-page "By" is margin-to-next, not total.** EstTm in
results is cumulative. Don't mis-transcribe when logging.

**Open question for future results:** wide seed in T6 won while five
railers scrimmaged — one datapoint toward a Cork 525 outside bias.
Bias table at 1/30. Do not act on it yet.

---

## 2026-07-03 — Cork R6 (A4 525): engine pick 5th, winner was our 5th at 4/1

**Result:** 1st Rustys Prince (T3, 4/1, "ChlRi, LdNrL"), 2nd FEED ME
QUAVERS (T2, 2/1 — a RESERVE, Zan was withdrawn), 3rd Canadian Coghlan,
4th Boherash Silin (4/5 FAVOURITE, "LckEP, RnOn"), 5th Midian Saki
(engine pick, "SlAw, NvShw"), 6th Lahana Dash. Win time 29.12.

**Lesson 7 — CHECK FINAL DECLARATIONS.** The card was scored with Zan in
T2; a reserve ran instead and finished 2nd at 2/1. A scored card is
stale the moment a reserve comes in — re-check runners before the off,
and treat any trap whose name changed as unscored.

**Lesson 8 — chaos races play to closers, not to break-dependent speed.**
Both crowding-flagged races tonight ran to the same script: R2 won by
the wide dog clearing the scramble; R6 won by the field's best closer
(Rustys Prince — our top run_line gainer bar Silin, beaten by Saki with
a "Crd 1" excuse last time) while our front-runner pick missed the break
from T5 and was never seen. *Encoded: chaos adjustment in
crowding-flagged races — +3 proven closers, −3 break-dependent speed
dogs drawn T4–T6.*

**Lesson 9 — the crowding flag earned its keep.** The engine said LOW
confidence and "expect trouble at the bend"; the market sent Silin off
at 4/5 and she finished 4th. We were wrong WITH the market, in a race we
had labelled a coin flip. Confidence grades are working; respect them
in staking.

**Lesson 10 — trouble form reverses.** Prince was beaten 2.5L by Saki
three weeks earlier with "Crd 1" — the excuse said the margin lied, and
the form duly reversed at 4/1 vs the dog that beat him. The comments
component saw it (+2.5); it was outweighed. Watch whether excuse-laden
reversals keep winning before reweighting.

**Score vs result so far (2 races):** engine picks 5th and 5th; but the
engine's structural reads (crowding, excuses, closers) described both
races accurately. The failure mode both times: the TOP-SCORE pick, not
the race read. Selection logic needs the calibration data more than the
components do.

---

## 2026-12-27 — the harvest and the first real backtest (1,270 races)

**The data machine:** GRI results pages are complete form lines, so
`harvest.py` rebuilt the form book — 21,068 runs, 378 meetings, 16
tracks, Oct–Dec 2026. Draw bias answered with data, per track:
Cork 525 is an INSIDE track (T1+T2 win 45% over 179 races, middle 26%);
Shelbourne inside 44%; Thurles wide 41%; Waterford middle 44%; Tralee
neutral. 23 track+distance bias tables seeded into the engine.

**The backtest (`replay.py`, from 2026-11-10, 1pt at SP, no future
leakage, pace from comments only since results pages carry no splits):**

| | races | strike | ROI |
|---|---|---|---|
| engine pick | 1,270 | 23.9% | −27.0% |
| favourite | 1,270 | 33.3% | −22.1% |
| 70–79 band | 528 | 25.2% | −15.9% |
| HIGH confidence | 526 | 27.4% | −26.6% |

**Lesson 11 — the placeholder weights lose to the favourite.** The
uncalibrated engine does NOT beat the market. Nothing should be staked
on raw scores. This is not a failed system — it is the baseline the
calibration was always going to need, measured honestly.

**What IS working:** score bands rank correctly (80+/70–79 strike ≈ 25%
vs 50–59 at 4%), confidence grades rank correctly (HIGH 27.4% > MEDIUM
22.5% > LOW 20.3%), and the 70–79 band is the least-bad cell — the same
band the horse system found. The components carry signal; the hand-set
weights waste it.

**Caveat in the engine's favour:** replay has no sectionals (results
pages omit STm), so early pace — the single biggest variable — replays
from comments alone. Live scoring with card splits has information this
backtest lacks.

**Lesson 12 — the first weight fit overfit, and was rejected.**
Conditional logit on November's 526 races (calibrate.py; L2 sweep chosen
on a validation split inside November): beat the hand-set weights on its
own month (28.9% vs 25.1%) and LOST on blind December (22.8% vs 24.7%).
Not shipped. The in-sample weight ranking is still informative — grade
edge, time form and consistency carry most of the signal — but 526
races cannot support 15 features. Fix is data, not maths: the Jan–Sep
harvest (~5,000 more races) runs next, and sectionals (absent from
results pages, present on cards and in GRI's racecard PDFs) are the
engine's missing limb. Refit when both are in.

**Lesson 13 — the full-year verdict: the engine has real edge, and SP
eats all of it.** Full 2026 harvest (86,577 runs, 14,710 races). Refit
on 8,836 races (Mar–Nov) still did not beat the hand-set weights on
blind December (24.6% vs 25.2%) — the linear reweighting has hit its
ceiling, hand-set weights stand for good until sectionals arrive.
The decisive numbers, consistent in-sample AND blind:

- Irish greyhound SP overround averages **145%** (median 138%). Random
  SP betting loses ~30%; even the favourite loses 22–28%.
- The engine's wide-margin picks (margin ≥ 10, the HIGH band) lose only
  14–17% at SP in both periods — roughly **15 points of real skill**
  over the market's tax, the same band both in-sample and blind.
- Nothing is flat-stake profitable at SP, and no slice (price band,
  market agreement, margin) changes that. This is the SP tax, not a
  broken method.

**Consequence:** the system's edge is real but only cashable at fair
prices — exchange (Betfair SP ≈ 100% book) or early prices. A HIGH-band
pick losing 15% under a 40% tax prices out to roughly +10–15% at a fair
book. Next data need: BSP or exchange prices for Irish greyhound races
to confirm; until confirmed, nothing is staked. The confidence grades
are validated: margin ≥ 10 is the only tier worth anyone's attention.


**Next, in order:** (1) find a source for Betfair SP / exchange prices
on Irish greyhound racing and re-settle the HIGH band at those prices;
(2) start harvesting GRI racecards nightly (cards carry sectionals that
results pages lack) so the pace components finally calibrate;
(3) nightly pipeline + the app page ship only if (1) confirms profit.

---

## 2026-07-03 — teaching session (pre-results), source: the owner

The human patterns encoded this session, in his words paraphrased:

- Comments are the form line's confession: Crd/Blk/Bmp in a beaten run
  is an excuse; StyWl/RnOn is a dog that keeps finding; Fd is one that
  empties; SlAw/QAw are habits.
- Splits only compare within same track + same trip (Youghal ~4.2s vs
  Cork ~3.4s at "525") and recent (≤365d).
- EstTm = WinTm + 0.07s/length beaten + signed going allowance. Verified
  to ±0.01s against four printed values.
- A dog dropped in grade to weaker company can bob up — especially when
  the drop came from trouble, not decline.
- Trip drops suit early-pace dogs (get home easily); trip rises suit
  strong finishers.
- Trk column: track lovers (score wins/places HERE) and raiders — a
  Kerry dog shipped to Cork travelled with intent. Raiders arrive blind
  on the clock; flag loudly, learn their treatment from results.
- Tp column: some dogs run better inside or outside regardless of
  seeding — score tonight's draw against the dog's own draw history.
- By column: beaten a short head/half-length = a stride from winning; a
  near-miss from a conceded break turns around with a level break.
- Sts columns: winning is a habit, losing more so — 0 wins in 8+ starts
  is a proven non-winner.
- Cork draw bias: inside vs outside — LEARN it from logged results
  (30+ races), never guess it.

## Standing rules

- Weights are uncalibrated until the results log supports a band
  analysis (~100 races), same methodology that found the horse system's
  profitable 70–79 band. Until then: every race gets a call + confidence,
  stakes stay nominal.
- The engine argues, the log arbitrates. When the engine and the
  form-reader disagree (R2: engine Klassy Jack, reader Bowi, winner
  neither), say both out loud before the race — disagreement races are
  the highest-information calibration points.
