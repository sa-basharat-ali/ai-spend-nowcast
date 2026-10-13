"""A synthetic AI-spend panel shaped like a card-and-bill-pay dataset, Jan to Sep 2026.

20,000 US businesses. Adopters pay for AI two ways:
  - seats (ChatGPT/Claude-style subscriptions) on a card, posted within days
  - API tokens, billed after the month closes; heavy users are mostly invoiced and paid through
    bill pay, mostly within ten days of month end, but about one invoice in fifteen on net-30 terms
Tokens are bought in three tiers (frontier, standard, lite). In August both list prices fall and
firms move volume from frontier to standard. August is also a vacation month.

Every transaction carries its usage month and its posting date, so the data can be read "as of"
any day, and the mature truth is known. Fixed seed. No real firm, vendor or price.
"""
import datetime as dt
import math
import random

SEED = 2026
N_FIRMS = 20_000
START = dt.date(2026, 1, 1)
MONTHS = [dt.date(2026, m, 1) for m in range(1, 10)]          # Jan..Sep usage months
TIERS = ("frontier", "standard", "lite")
# $ per million tokens by usage month; cuts land in August
PRICE = {m: {"frontier": 5.0, "standard": 1.2, "lite": 0.25} for m in range(1, 10)}
for m in (8, 9):
    PRICE[m] = {"frontier": 4.0, "standard": 1.0, "lite": 0.25}
SEASON = {m: 1.0 for m in range(1, 10)}
SEASON[8] = 0.95                                                 # engineers on vacation
VOLUME = {m: (1.30 if m >= 8 else 1.0) for m in range(1, 10)}    # cheaper tokens, more of them
SEAT_PRICE = 25.0


def day(d):
    return (d - START).days


def month_end(m):
    nxt = dt.date(2026, m + 1, 1) if m < 12 else dt.date(2027, 1, 1)
    return day(nxt) - 1


def frontier_share(base, m):
    """firms default more traffic to standard models from August"""
    return base * (0.85 if m >= 8 else 1.0) * (1 + 0.01 * (m - 1))


def build(seed=SEED):
    rng = random.Random(seed)
    firms, txns = [], []
    for i in range(N_FIRMS):
        emp = max(2, int(rng.lognormvariate(math.log(35), 1.1)))
        sector = rng.choices(["tech", "finance", "prof_services", "other"], [0.25, 0.15, 0.2, 0.4])[0]
        p_adopt = {"tech": 0.8, "finance": 0.6, "prof_services": 0.6, "other": 0.4}[sector]
        adopt_month = None
        if rng.random() < p_adopt:
            adopt_month = 1 if rng.random() < 0.82 else rng.randint(2, 9)
        api_int = rng.lognormvariate(math.log(0.6), 3.65)        # M tokens per employee-month
        seat_share = min(1.0, rng.betavariate(2, 5))
        fbase = min(0.9, rng.betavariate(3, 4))
        invoice_p = 0.25 + 0.7 * min(1.0, api_int / 200)          # heavy users get invoiced
        firms.append(dict(fid=i, emp=emp, sector=sector, adopt=adopt_month, api_int=api_int))
        if adopt_month is None:
            continue
        for m in range(adopt_month, 10):
            growth = 1.06 ** (m - 1)
            # seats: card, posted a few days into the month
            seats = int(emp * seat_share)
            if seats:
                post = day(dt.date(2026, m, 1)) + int(rng.lognormvariate(math.log(4), 0.5))
                txns.append((i, m, post, "seat", seats * SEAT_PRICE, 0.0))
            # API: tokens by tier, billed after month end
            tok = emp * api_int * growth * SEASON[m] * VOLUME[m] * rng.lognormvariate(0, 0.15)
            fs = frontier_share(fbase, m)
            shares = {"frontier": fs, "standard": (1 - fs) * 0.8, "lite": (1 - fs) * 0.2}
            for t in TIERS:
                q = tok * shares[t]
                amt = q * PRICE[m][t]
                if amt < 0.5:
                    continue
                if rng.random() < invoice_p:                     # invoice -> bill pay
                    if rng.random() < 0.07:                      # net-30 terms
                        lag = rng.randint(20, 38)
                    else:
                        lag = rng.randint(1, 4) + int(rng.lognormvariate(math.log(3), 0.6))
                else:                                            # card autopay
                    lag = 1 + int(rng.lognormvariate(math.log(2), 0.5))
                txns.append((i, m, month_end(m) + lag, t, amt, q))
    return firms, txns


if __name__ == "__main__":
    f, t = build()
    print(len(f), "firms,", len(t), "transactions,", f"${sum(x[4] for x in t) / 1e6:.1f}M spend")
