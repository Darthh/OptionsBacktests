"""Run every strategy under the kill rule and write results/results.json.

  Year 1 (2024): each strategy gets one run. Under KILL_R (+127R a slot; +25R for round 1, +100R late in round 2,
                 +115R in rounds 3-4, +260R in round 5, +115R a slot in round 6, +92R in round 7, +119.6R in round 8) it is killed on the spot: 2025-2026 are never run for it.
  Survivors    : run on January 2024 to November 2026 (2025 and 2026 are out of sample for N01-N20, not for the
                 round-2 picks N21-N24, which search.py chose on the whole window). The goal, as in
                 OptionsBacktests: at least +160R over the whole period with each of 2024, 2025 and 2026 positive.
                 Round 2's bar was +140R, then +140R every year, then +180R every year; round 3's goal +200R.
                 Round 4's: +300R, then +320R. Round 5's goal, the user's: at least +560R over the whole period
                 (every year positive ranks first, but is not required). Round 6 judged R per option slot: kill
                 +115R a slot, goal +200R a slot.
                 Round 7, the user's: both lines 20% lower (+92R and +160R a slot), and each of 2024, 2025 and 2026
                 must end positive: a survivor with one losing year is killed, whatever its total.
                 Round 8, the user's: both lines 30% higher (+119.6R and +208R a slot); the every-year rule stays.
                 Round 9, the user's (2026-12-14): only strategies over +127R a slot in 2024 that passed the 2024-2026
                 test go on, now run from January 2020 to November 2026 with every year positive and no goal line;
                 verify.py then puts them through NasdaqBacktests' verification suite.
  The top 3    : the survivors by net R per option slot, January 2020 - November 2026;
                 verify.py and report.py go deeper on them.

python run.py            new strategies and earlier survivors; strategies already killed keep their rows (the user's rule
                         since round 8: killed ones are not re-tested)
python run.py --all      every strategy
python run.py N03 N04    only these (results.json keeps the others' last rows)
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, fields
from pathlib import Path

import engine as E
from strategies import STRATEGIES

KILL_R, GOAL_R, TARGET_R = 127.0, None, None  # round 9: the user's +127R line; no goal, every year 2020-2026 positive
# history, in total R: kill +25R -> +100R -> +115R -> +260R; goal -> +200R -> +320R -> +560R; per slot from round 6:
# kill +115R -> +92R -> +119.6R -> +127R, goal +200R -> +160R -> +208R (on Jan 2024 - Nov 2026) -> none
ROUND1, ROUND2, ROUND3, ROUND4, ROUND5, ROUND6, ROUND7 = 20, 27, 54, 74, 94, 125, 140  # last key of each; round 8 after
ROUND8, ROUND10, ROUND11 = 160, 170, 175  # round 9 added none, rounds 10 onward use the scorecard only
ROUND12, ROUND13, ROUND14, ROUND15, ROUND16, ROUND17, ROUND18, ROUND19 = 195, 215, 225, 235, 245, 255, 265, 275  # N176-N195: round 12; round 13 (N196-N215) was written by another agent at the same time
ROUND20, ROUND21, ROUND22, ROUND23, ROUND24, ROUND25, ROUND26, ROUND27, ROUND28 = 285, 295, 305, 315, 325, 335, 355, 368, 380
GOAL_YEARS = tuple(range(2020, 2027))  # each must end positive, or the strategy is killed (round 7; 2020 on since round 9)
YEAR1 = ("2024-01-01", "2024-12-31")
FULL = ("2020-01-01", "2026-11-30")
TOP = 3
OUT = Path(__file__).parent / "results" / "results.json"


def changed(spec: E.Spec) -> dict:
    """The spec fields that differ from the defaults."""
    base = E.Spec()
    return {f.name: getattr(spec, f.name) for f in fields(spec) if getattr(spec, f.name) != getattr(base, f.name)}


def kind(s) -> str:
    if s.members and len({m.spec.sell for m in s.members}) > 1:
        return "mixed"
    sp = s.spec if not s.members else s.members[0].spec
    return ("sold " if sp.sell else "bought ") + ("pair" if sp.pair else "single")


def round_of(key: str) -> int:
    n = int(key[1:])
    r = 1 + sum(n > r for r in (ROUND1, ROUND2, ROUND3, ROUND4, ROUND5, ROUND6, ROUND7))
    return 10 + sum(n > r for r in (ROUND10, ROUND11, ROUND12, ROUND13, ROUND14, ROUND15, ROUND16, ROUND17, ROUND18, ROUND19, ROUND20, ROUND21, ROUND22, ROUND23, ROUND24, ROUND25, ROUND26, ROUND27, ROUND28)) if n > ROUND8 else r


def per_slot(st: dict) -> float:
    """Net R per option slot: net R divided by the most options open at the same time."""
    return st["net_r"] / max(1, st.get("max_open") or 1)


def evaluate(s) -> dict:
    row = dict(key=s.key, name=s.name, source=s.source, idea=s.idea, rules=s.rules, kind=kind(s),
               spec=changed(s.spec), params={k: getattr(v, "__name__", v) for k, v in s.params.items()})
    row["year1"] = E.stats(E.run(s, start=YEAR1[0], end=YEAR1[1]))
    row["year1_slot"] = per_slot(row["year1"])
    scorecard_only = round_of(s.key) >= 10
    if row["year1_slot"] < KILL_R and not scorecard_only:
        row["status"] = "killed"
        return row
    res = E.run(s, start=FULL[0], end=FULL[1])
    yearly = E.yearly(res)
    full = E.stats(res)
    net = per_slot(full)
    lost = [str(y) for y in GOAL_YEARS if yearly.get(y, 0.0) <= 0]
    status = f"killed, {' and '.join(lost)} negative" if lost else "survived, every year positive"
    if scorecard_only:
        status = f"round {round_of(s.key)}: judged by the scorecard only"
    row.update(full=full, full_slot=net, yearly=yearly, status=status, round=round_of(s.key))
    return row


def main(keys: list[str]) -> None:
    old = {r["key"]: r for r in json.loads(OUT.read_text())["strategies"]} if OUT.exists() else {}
    if not keys:  # new strategies and earlier survivors only
        keys = [s.key for s in STRATEGIES if s.key not in old or not old[s.key]["status"].startswith("killed")]
    rows = []
    for s in STRATEGIES:
        if keys and s.key not in keys:
            if s.key in old:
                rows.append(old[s.key])
            continue
        r = evaluate(s)
        rows.append(r)
        y = r["year1"]
        line = (f"{s.key} {s.name}: 2024 {y['net_r']:+.1f}R ({r['year1_slot']:+.1f}R a slot) over {y['trades']} "
                f"trades -> {r['status']}")
        if "full" in r:
            line += (f"; 2020-Nov 2026 {r['full']['net_r']:+.1f}R, {r['full_slot']:+.1f}R a slot, {r['full']['max_open']} "
                     "open at most; " + " ".join(f"{k}:{v:+.1f}" for k, v in r["yearly"].items()))
        print(line, flush=True)
    alive = sorted((r for r in rows if r["status"].startswith("survived")),
                   key=lambda r: -per_slot(r["full"]))
    d = E.load()
    tradable = d["days"][d["tradable"]]
    from search import logged
    meta = dict(kill_r=KILL_R, goal_r=GOAL_R, target_r=TARGET_R, goal_years=GOAL_YEARS, year1=YEAR1, full=FULL,
                tried=len(STRATEGIES), searched=len(logged()), round1=ROUND1, round2=ROUND2,
                round3=ROUND3 - ROUND2, round4=ROUND4 - ROUND3, round5=ROUND5 - ROUND4, round6=ROUND6 - ROUND5,
                round7=ROUND7 - ROUND6, round8=ROUND8 - ROUND7, round10=ROUND10 - ROUND8, round11=ROUND11 - ROUND10,
                round12=ROUND12 - ROUND11, round13=ROUND13 - ROUND12, round14=ROUND14 - ROUND13,
                round15=ROUND15 - ROUND14, round16=ROUND16 - ROUND15,
                round17=ROUND17 - ROUND16, round18=ROUND18 - ROUND17, round19=ROUND19 - ROUND18,
                round20=ROUND20 - ROUND19, round21=ROUND21 - ROUND20, round22=ROUND22 - ROUND21, round23=ROUND23 - ROUND22, round24=ROUND24 - ROUND23, round25=ROUND25 - ROUND24, round26=ROUND26 - ROUND25, round27=ROUND27 - ROUND26, round28=ROUND28 - ROUND27, round29=len(STRATEGIES) - ROUND28,
                rounds=[ROUND1, ROUND2, ROUND3, ROUND4, ROUND5, ROUND6, ROUND7],
                metric="per slot",
                trials=ROUND1 + len(logged()) + len(STRATEGIES) - ROUND2,
                top=[r["key"] for r in alive[:TOP]], data_from=FULL[0],
                data_to=str(tradable[tradable <= FULL[1]][-1].date()), defaults=asdict(E.Spec()))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(dict(meta=meta, strategies=rows), indent=1, default=float))
    print("top:", ", ".join(meta["top"]) or "none survived")


if __name__ == "__main__":
    main([s.key for s in STRATEGIES] if sys.argv[1:] == ["--all"] else sys.argv[1:])
