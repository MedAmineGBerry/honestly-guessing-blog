# Post 2: how bad is it to leave money in the bank?

Agreed on 2026-11-27. The post measures how much buying power money loses in a German bank account. It answers the worried uncle at the dinner table with data and gives a Bayesian range for the next ten years. The goal is to make readers calmer, while saying plainly where cash does cost a lot.

## Changes on 2026-12-30

A check of the economics changed four things, and they replace what the rest of this file says.

1. The stock index `NASDAQNQEUROT` is in US dollars. The post now uses `NASDAQNQEUROLMEURT`, which is in euros.
2. The overnight series contains current accounts that pay nothing. The post calls it the average account and no longer Tagesgeld.
3. The loss is shown as concentrated in three years, 2021 to 2023. The two worst years depend on how a year is measured, because the VAT cut of 2020 distorts December to December numbers.
4. The model has two more checks, yearly averages and shocks with heavier tails. The German consumer price index is a cross check for the prices.

## Decisions

1. Germany only. One sentence says that other countries look different.
2. A blog post only. A talk can be built from it later.
3. History from 2003 to 2025, the years covered by the Bundesbank interest rate statistics for households.
4. Three accounts: a current account at 0%, the average overnight savings account (Tagesgeld) and the average one year fixed deposit.
5. Missing gains get one short section with one stock index number, no full stock chart.
6. Personal inflation is shown with the price indices for food, energy and rent. We link to the Destatis inflation calculator and do not build our own.
7. A widget shows what your cash costs you. It is an illustration and says so.
8. One Bayesian model, for the future only. The past is plain arithmetic.
9. Working title: "How bad is it to leave money in the bank?" The verdict for the sticker is chosen once the numbers exist.

## Story

Each section answers one line of the uncle. The uncle stays kind, and no heading says the data proves him wrong. Heading wording is proposed to the user in chat before it goes into the post.

1. The dinner table. The uncle says your money is melting. The invisible part: the statement shows the same 10,000 € every year, so the loss never appears on paper.
2. What happened since 2003. 10,000 € put into each of the three accounts in 2003, followed in buying power until 2025. Chart 1.
3. Interest and tax. Tax is charged on the interest received, even when inflation takes more. The 1,000 € saver allowance means most small savers pay no tax.
4. Losses come in lumps. Most of the loss happened in a few years, 2021 and 2022 above all when measured from December to December. Chart 2.
5. Your own inflation. Food, energy and rent against the average. Chart 3.
6. Losing versus missing out. One number for a broad stock index next to the bank account, and one honest line about the same uncle calling stocks a casino.
7. Cash has a job. A buffer of 3 to 6 months of spending is there to be safe, and that safety has value.
8. The next ten years. The Bayesian range. Chart 4.
9. The widget.
10. The ending. Where cash really costs a lot (large sums idle for decades), and calm otherwise.

## Data

The analysis lives in its own repository, `money-in-the-bank`, next to the blog folder, as the soulmates project does. The post links to it. A download script puts the raw files into `data/raw/` of that repository, and an export script writes the post's `chart_data.json` into the blog folder.

| What | Source | Series | Use |
|---|---|---|---|
| Interest rate on household overnight deposits, monthly | ECB data portal, dataset MIR (the Bundesbank's numbers for Germany) | `M.DE.B.L21.A.R.A.2250.EUR.N` | Overnight account |
| Interest rate on household deposits with agreed maturity up to one year, new business, monthly | ECB data portal, dataset MIR | `M.DE.B.L22.F.R.A.2250.EUR.N` | Fixed deposit |
| Harmonised consumer price index for Germany, monthly | ECB data portal, dataset ICP | `M.DE.N.000000.4.INX` | Inflation |
| The same index for food, energy and actual rents | ECB data portal, dataset ICP | `M.DE.N.010000.4.INX`, `M.DE.N.NRGY00.4.INX`, `M.DE.N.041000.4.INX` | Chart 3 |
| NASDAQ Eurozone Total Return Index, in euros with dividends, daily from 2001 | FRED | `NASDAQNQEUROT` | Section 6 |
| Flat tax 25% plus solidarity surcharge, 26.375% together, and the 1,000 € allowance (801 € from 2009 to 2022) | German tax law | | Section 3 |

All six ECB series were checked on 2026-11-27 and run from 2000 or earlier to 2025 or later. The prices are the harmonised index (HICP), not the German consumer price index (VPI) of Destatis. The ECB serves all four price series in one place without a login. The two measures differ a little. The post says so in one sentence and gives the VPI number for 2022 next to the HICP number. Both are checked against their sources when the text is written.

The money goes in at the end of December 2002 and is followed month by month until December 2025. Interest is added each month at a twelfth of the yearly rate. The buying power is the balance times the price index of December 2002, divided by the price index of that month. The real rate r of a year is the change in buying power from one December to the next, in percent. The post explains that r is close to the interest rate minus inflation.

## Model

The model works on r for the overnight account, one value per year.

1. Each year, r equals a long run average μ (mu), plus φ (phi) times last year's distance from μ, plus a random shock. The shock has a typical size σ (sigma). So φ is the carry over of a good or bad year into the next.
2. The priors are in percentage points. μ is Normal with centre 0 and spread 2. φ is Uniform between 0 and 1. σ is HalfNormal with scale 2.
3. PyMC fits the model to the 22 steps from one year to the next between 2003 and 2025.
4. From the posterior we simulate ten year paths that start from the 2025 value of r. Each path becomes the buying power of 10,000 €. We report the median and the range that holds 9 in 10 paths, for every horizon from 1 to 10 years.
5. For the prior check we refit with two other priors, a narrower μ centred on 0 and a μ centred on −1. We report how much the ten year range moves.

The post states three simplifications. Tax is left out, because the reader is assumed to stay under the allowance. Interest and inflation are modelled as one number. And 23 years is a short history that holds very different times.

## Widget

A script `posts/money-in-the-bank/cash.js`, built like `posts/soulmates/lives.js`. It reads the model results from `chart_data.json` and loads nothing from other servers.

1. Input: the amount in the bank, and a horizon from 1 to 10 years.
2. Output: the median loss of buying power in euros and the 9 in 10 range.
3. Optional input: monthly spending. The widget then sets aside up to 6 months of spending as the buffer and gives the loss on the rest. The post text gives the usual range of 3 to 6 months.
4. One line under it says it is an illustration and not financial advice.

## Charts

Every chart follows `_docs/chart-style.md`, is drawn from `chart_data.json` and uses ink plus the sleeve colour for one thing, or the fixed chart colours for several things.

1. Buying power of 10,000 € from 2003 to 2025 for the three accounts.
2. One bar per year for the real rate of the overnight account.
3. Food, energy and rent against the average price index.
4. A fan of the simulated buying power of 10,000 € over the next ten years.

The sleeve colour is chosen with the user during the build, from two or three options.

## Checks

1. Arithmetic: small examples worked out by hand and typed in as plain values. They cover the monthly buying power, the yearly real rate and the ten year simulation.
2. Model: generate years from known values of μ, φ and σ, fit the model, and check that the posterior finds them again.
3. Widget: for 10,000 € over 10 years, the loss computed in `cash.js` must match the loss the Python export wrote into `chart_data.json`.

## Files

In the new repository `money-in-the-bank`, next to the blog folder:

1. `src/bank/history.py`, the monthly buying power and the yearly real rate.
2. `src/bank/model.py`, the PyMC model and the simulation of future years.
3. `scripts/download.py`, which fetches the raw files into `data/raw/`.
4. `scripts/export_chart_data.py`, which runs everything, including the prior check, and writes the post's `chart_data.json`.
5. `tests/test_history.py` and `tests/test_model.py`.

In the blog folder:

1. `posts/money-in-the-bank/index.qmd`, the post.
2. `posts/money-in-the-bank/chart_data.json`, written by the export script.
3. `posts/money-in-the-bank/charts.py`, which draws the four charts.
4. `posts/money-in-the-bank/cash.js`, the widget.
5. `theme.scss`, which gets the five chart colours, because this is the first post that needs them.

Nothing is committed by Claude. The user commits and publishes, and creates the GitHub repository for `money-in-the-bank`.
