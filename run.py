"""python3 run.py  -- stdlib only, about 30 seconds (most of it the 30-world check at the end).
python3 run.py --quick  -- one world, under a second.

Reading an AI spend index before the month has finished posting. Each question is scored against
the mature truth of the synthetic panel in world.py:
  1. how much a preliminary month moves once late invoices post, and for whom
  2. whether a Bornhuetter-Ferguson nowcast recovers the mature number on publication day
  3. whether "the top 1% spent less" is the same firms spending less, or a different top 1%
  4. how much of a fall in the effective price per million tokens is price, and how much is mix
  5. whether 1-2 hold across 30 different synthetic worlds
"""
import statistics as S
import sys
import time
from collections import defaultdict

import world as W

AUG_PUB = W.day(W.dt.date(2026, 8, 12))      # July read published
SEP_PUB = W.day(W.dt.date(2026, 9, 9))       # August read published
MATURE = 10 ** 6
API = {"frontier", "standard", "lite"}


def pct(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo = int(k)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (k - lo)


def analyze(firms, txns):
    F = {f["fid"]: f for f in firms}

    def spend(as_of, kinds=None):
        out = defaultdict(lambda: defaultdict(float))
        for fid, m, post, kind, amt, q in txns:
            if m >= 6 and post <= as_of and (kinds is None or kind in kinds):
                out[fid][m] += amt
        return out

    def per_emp(sp, m):
        return {fid: v[m] / F[fid]["emp"] for fid, v in sp.items() if v.get(m, 0) > 0}

    top1 = lambda pe: pct(list(pe.values()), 0.99)
    mature, at_aug, at_sep = spend(MATURE), spend(AUG_PUB), spend(SEP_PUB)
    r = {}
    for name, sp, m in [("jul_aug12", at_aug, 7), ("jul_sep9", at_sep, 7), ("jul_mature", mature, 7),
                        ("aug_sep9", at_sep, 8), ("aug_mature", mature, 8)]:
        pe = per_emp(sp, m)
        r[name] = (top1(pe), S.median(pe.values()))
    # heavy = top 5% of June spenders; completeness learned on Jan-Jun, months that have fully posted
    pe6 = per_emp(mature, 6)
    cut6 = pct(list(pe6.values()), 0.95)
    heavy = {fid for fid, v in pe6.items() if v >= cut6}
    k = SEP_PUB - W.month_end(8)
    seen, tot = {True: 0.0, False: 0.0}, {True: 0.0, False: 0.0}
    for fid, m, post, kind, amt, q in txns:
        if kind in API and m <= 6:
            h = fid in heavy
            tot[h] += amt
            if post <= W.month_end(m) + k:
                seen[h] += amt
    c = {h: seen[h] / tot[h] for h in tot}
    r["completeness"] = c
    api_sep, seat_sep = spend(SEP_PUB, API), spend(SEP_PUB, {"seat"})
    now = {}
    for fid in set(api_sep) | set(seat_sep):
        est = (api_sep[fid].get(8, 0.0) + seat_sep[fid].get(8, 0.0)
               + api_sep[fid].get(7, 0.0) * (1 - c[fid in heavy]))
        if est > 0:
            now[fid] = est / F[fid]["emp"]
    r["aug_nowcast"] = top1(now)
    pe7, pe8 = per_emp(mature, 7), per_emp(mature, 8)
    cut7, cut8 = top1(pe7), top1(pe8)
    panel = [fid for fid, v in pe7.items() if v >= cut7]
    r["panel"] = (len(panel), sum(1 for f in panel if pe8.get(f, 0) >= cut8) / len(panel),
                  S.median(pe8.get(f, 0) / pe7[f] - 1 for f in panel))
    q = defaultdict(lambda: defaultdict(float))
    for fid, m, post, kind, amt, qq in txns:
        if kind in API:
            q[m][kind] += qq
    r["q"] = q
    return r


def chg(a, b):
    return a / b - 1


def main():
    T0 = time.time()
    firms, txns = W.build()
    r = analyze(firms, txns)
    print("=" * 96)
    print("Reading an AI spend index before the month has posted. Synthetic panel, Jan-Sep 2026")
    print("=" * 96)
    print(f"{len(firms):,} firms, {sum(1 for f in firms if f['adopt']):,} paying for AI by September, "
          f"{len(txns):,} transactions")

    print("\n1. HOW MUCH A PRELIMINARY MONTH MOVES (per-employee monthly AI spend, AI-paying firms)")
    print(f"   {'':<30}{'top 1% cutoff':>15}{'median':>10}")
    for key, label in [("jul_aug12", "July, read Aug 12"), ("jul_sep9", "July, read Sep 9"),
                       ("jul_mature", "July, mature"), ("aug_sep9", "August, read Sep 9"),
                       ("aug_mature", "August, mature")]:
        print(f"   {label:<30}{r[key][0]:>15,.0f}{r[key][1]:>10.2f}")
    naive = chg(r["aug_sep9"][0], r["jul_sep9"][0])
    truth = chg(r["aug_mature"][0], r["jul_mature"][0])
    print(f"   top 1%, August vs July: {naive:+.1%} on publication day, {truth:+.1%} once mature")
    print(f"   July's top 1% revised {chg(r['jul_sep9'][0], r['jul_aug12'][0]):+.1%} between the Aug 12 and Sep 9 "
          f"reads; August's revises {chg(r['aug_mature'][0], r['aug_sep9'][0]):+.1%}")
    print(f"   the median barely moves ({chg(r['aug_mature'][1], r['aug_sep9'][1]):+.1%}): 9 days after month end, "
          f"{r['completeness'][True]:.0%} of API spend has posted for the top-5% spenders vs "
          f"{r['completeness'][False]:.0%} for everyone else")

    print("\n2. NOWCAST ON PUBLICATION DAY (Bornhuetter-Ferguson: observed + last month x share not yet posted)")
    print(f"   August top 1% cutoff: read {r['aug_sep9'][0]:,.0f}, nowcast {r['aug_nowcast']:,.0f}, "
          f"mature {r['aug_mature'][0]:,.0f}")
    print(f"   August vs July: naive {naive:+.1%}, nowcast {chg(r['aug_nowcast'], r['jul_sep9'][0]):+.1%}, "
          f"truth {truth:+.1%}")

    print("\n3. SAME FIRMS OR A DIFFERENT TOP 1%? (mature data)")
    n, stay, within = r["panel"]
    print(f"   {n} firms were in July's top 1%; {stay:.0%} are still there in August")
    print(f"   top-1% cutoff {truth:+.1%};  the same firms, median change {within:+.1%}")

    print("\n4. EFFECTIVE PRICE PER MILLION TOKENS: price cuts vs model mix (mature)")
    q = r["q"]
    eff = {m: sum(q[m][t] * W.PRICE[m][t] for t in W.TIERS) / sum(q[m].values()) for m in q}
    for m in (7, 8):
        print(f"   {W.dt.date(2026, m, 1):%b}: ${eff[m]:.2f} per M tokens, frontier "
              f"{q[m]['frontier'] / sum(q[m].values()):.0%} of tokens")
    lasp = sum(q[7][t] * W.PRICE[8][t] for t in W.TIERS) / sum(q[7][t] * W.PRICE[7][t] for t in W.TIERS)
    paas = sum(q[8][t] * W.PRICE[8][t] for t in W.TIERS) / sum(q[8][t] * W.PRICE[7][t] for t in W.TIERS)
    fisher = (lasp * paas) ** 0.5
    tot = eff[8] / eff[7]
    print(f"   July to August: effective price {tot - 1:+.1%} = like-for-like price (Fisher) {fisher - 1:+.1%} "
          f"x model mix {tot / fisher - 1:+.1%}")

    if "--quick" not in sys.argv:
        print("\n5. THIRTY OTHER WORLDS (same rules, different draws)")
        gaps, e_naive, e_now, flips = [], [], [], 0
        for seed in range(1, 31):
            rr = analyze(*W.build(seed))
            t = chg(rr["aug_mature"][0], rr["jul_mature"][0])
            nv = chg(rr["aug_sep9"][0], rr["jul_sep9"][0])
            nw = chg(rr["aug_nowcast"], rr["jul_sep9"][0])
            gaps.append(chg(rr["aug_sep9"][0], rr["aug_mature"][0]))
            e_naive.append(abs(nv - t))
            e_now.append(abs(nw - t))
            flips += (nv < 0) and (t >= 0)
        print(f"   publication-day top 1% vs mature: median {S.median(gaps):+.1%}, "
              f"range {min(gaps):+.1%} to {max(gaps):+.1%}")
        print(f"   error in the month-over-month change: naive median {S.median(e_naive) * 100:.1f} pts, "
              f"nowcast median {S.median(e_now) * 100:.1f} pts")
        print(f"   worlds where the publication-day read showed a decline but the top 1% grew: {flips} of 30")
    print(f"\nran in {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
