# Reading an AI spend index before the month has posted

```
python3 run.py            # stdlib only, about 20 seconds (includes a 30-world check)
python3 run.py --quick    # one world, under a second
```

A synthetic panel of 20,000 US businesses, January to September 2026, shaped like card and
bill-pay data. Adopters pay for AI two ways: seats on a card, posted within days, and API tokens,
billed after the month closes. Heavy API users are mostly invoiced, and about one invoice in fifteen
is on net-30 terms. In August, list prices fall, firms move traffic from frontier to standard
models, and engineers take vacation. Every transaction carries its usage month and its posting
date, so the panel can be read as of any day and the mature truth is known. Fixed seed, no real
firm, vendor or price.

## 1. The heaviest spenders post last

Read on September 9, nine days after August closed, the top-1% per-employee cutoff is $10,836.
Once every invoice posts it is $12,672. The publication-day read shows August down **24.9%** on July;
the mature data shows **-12.1%**. July itself was revised up 10.8% between its August 12 read and
September 9.

The median barely moves (+1.1%). Nine days after month end, 85% of API spend has posted for the
top 5% of spenders against 92% for everyone else, so the revision concentrates in exactly the tail
a "top 1%" headline is about.

## 2. A nowcast on publication day

Bornhuetter-Ferguson, borrowed from insurance reserving: observed spend, plus last month's spend
times the share that has not posted yet at this lag, with the share learned from January to June
by spender segment. It reads August vs July as **-7.1%** against a truth of -12.1%; the naive read
said -24.9%.

## 3. Same firms, or a different top 1%?

94% of July's top-1% firms are still in the top 1% in August. Their median change is **-5.4%**,
while the cutoff fell 12.1%. A percentile cutoff moves with the tail's shape, so it exaggerates
what the typical heavy spender did.

## 4. Price or mix?

The effective price per million tokens fell **25.1%** from July to August. A Fisher index on the
same token basket says **19.0%** of that is like-for-like price cuts; the rest (**-7.6%**) is the
shift from frontier to standard models.

## 5. Thirty other worlds

Same rules, different random draws. The publication-day top-1% read sits **14.5% below** the
mature value at the median (range -23.0% to -6.2%). The nowcast cuts the error in the
month-over-month change from **13.6 points to 5.1** at the median. In **5 of 30** worlds the
publication-day read showed the top 1% cutting spend when it actually grew.

## What surprised me

In the main world the nowcast overshoots ($13,393 against a mature $12,672). Bornhuetter-Ferguson
expects August to look like July, and August had a vacation dip and price cuts, so the expectation
is too high. The fix is a better prior (seasonal and price-adjusted), not more history: the
completeness curve itself was right.

## Files

| | |
|---|---|
| `world.py` | firms, seats, token tiers, prices, invoice and card lags, usage month and posting date per transaction |
| `run.py` | revisions, the nowcast, fixed panel vs moving cutoff, Fisher price-vs-mix, the 30-world check |
| `index.html` | the write-up as a page |

Syed Ahmed Basharat Ali · basharat.net
