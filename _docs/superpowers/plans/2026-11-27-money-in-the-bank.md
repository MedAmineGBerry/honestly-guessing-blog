# Money in the bank: implementation plan

> Some of this plan is outdated. The stock index, the name of the average account and the "two years" claim changed on 2026-12-30, see "Changes on 2026-12-30" in the spec.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the second Honestly Guessing post, "How bad is it to leave money in the bank?", with its data, its Bayesian model, four charts and a widget.

**Architecture:** A new repository `money-in-the-bank` next to the blog folder holds the analysis, as the soulmates repository does: download the raw series, compute the buying power since 2003, fit a small PyMC model of the yearly real rate, simulate ten years ahead and write one `chart_data.json` into the blog. The blog post draws its charts from that file with a `charts.py` in the style of `posts/soulmates/charts.py`, and a small `cash.js` widget reads the same file.

**Tech stack:** Python 3.13 with uv, PyMC, pandas, numpy, pytest; Quarto through `uv run quarto` in the blog folder; plain JavaScript for the widget.

**Spec:** `_docs/superpowers/specs/2026-11-27-money-in-the-bank-design.md` in the blog folder.

## Global constraints

- Paths: the blog folder is `/Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io`, the new repository is `/Users/a.jebari/Desktop/Study/money-in-the-bank`.
- Never commit, push or run `git init`. The user runs all git commands. Each task ends with a commit point that lists the commands for the user.
- The blog loads nothing from other servers. No fonts, scripts or data from a CDN.
- All links and file paths in the blog stay relative.
- Every chart follows `_docs/chart-style.md`: text in ink, one thing in ink plus the sleeve colour `--s1`, several things in the chart colours in their fixed order (teal `#008F87`, red `#C8452F`, blue `#3F6DBF`, mustard `#AD780A`, plum `#B5578F`).
- Text a reader sees (post, captions, widget sentences, README) follows the `write-human` skill and passes `python3 ~/.claude/skills/write-human/scripts/check_human.py FILE`: no em or en dashes, no hyphens in words, no contractions, no single dot used as a separator.
- Headings, title, description, verdict and sleeve colour go to the user as two or three options in chat first. Nothing is written into the post before the user picks.
- Blog sentences run long and flowing, 20 to 30 words joined with commas and connecting words, with the user's hedges such as "I guess". The uncle stays kind, and nothing says the data proves him wrong.
- Spell "soulmate" as one word if it appears.
- Data window: the money goes in at the end of December 2002 and is followed to December 2025. That gives 277 months and 23 years, 2003 to 2025.
- The widget says it is an illustration and not financial advice.

## File map

New repository `money-in-the-bank`:

| File | Job |
|---|---|
| `pyproject.toml` | Dependencies and the package `bank` |
| `.gitignore` | Keeps `.venv`, caches and `data/raw/` out of git |
| `README.md` | What the repository does and how to run it |
| `scripts/download.py` | Fetches the seven raw series into `data/raw/` |
| `src/bank/__init__.py` | Empty |
| `src/bank/history.py` | `real_value` and `yearly_real_rate` |
| `src/bank/model.py` | `build_model`, `fit`, `future_factors`, `bands` |
| `scripts/export_chart_data.py` | Runs everything and writes the blog's `chart_data.json` |
| `tests/test_history.py` | Hand worked checks of the arithmetic |
| `tests/test_model.py` | Hand worked simulation check and the two recovery checks |

Blog folder:

| File | Job |
|---|---|
| `posts/money-in-the-bank/chart_data.json` | Written by the export script, never by hand |
| `posts/money-in-the-bank/charts.py` | Draws the four charts into `_chart_*.html` |
| `posts/money-in-the-bank/cash.js` | The widget |
| `posts/money-in-the-bank/index.qmd` | The post |
| `theme.scss` | Gets the chart colours, the bar marks and the widget styles |

---

### Task 1: New repository and raw data

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/pyproject.toml`
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/.gitignore`
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/src/bank/__init__.py`
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/scripts/download.py`

**Interfaces:**
- Produces: seven CSV files in `data/raw/`: `overnight.csv`, `fixed.csv`, `prices_all.csv`, `prices_food.csv`, `prices_energy.csv`, `prices_rent.csv` (ECB format, columns `TIME_PERIOD` and `OBS_VALUE`) and `stocks.csv` (FRED format, columns `observation_date` and `NASDAQNQEUROT`), plus `data/raw/SOURCES.md`.

- [ ] **Step 1: Write `pyproject.toml`**

```toml
[project]
name = "money-in-the-bank"
version = "0.1.0"
description = "How much buying power money loses in a German bank account, with a Bayesian range for the next ten years"
requires-python = ">=3.13"
dependencies = [
    "numpy>=2.3",
    "pandas>=3.1",
    "pymc>=6.4",
]

[dependency-groups]
dev = ["pytest"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/bank"]
```

- [ ] **Step 2: Write `.gitignore` and the empty package file**

`.gitignore`:

```
.venv/
__pycache__/
.pytest_cache/
.DS_Store
# raw downloads, fetched again with scripts/download.py
data/raw/
```

`src/bank/__init__.py` is an empty file.

- [ ] **Step 3: Install**

Run: `cd /Users/a.jebari/Desktop/Study/money-in-the-bank && uv sync`
Expected: a `.venv` folder and a `uv.lock` file, no errors. If uv cannot resolve `numpy>=2.3` or `pandas>=3.1`, lower the floor to the newest version uv offers and say so in the report.

- [ ] **Step 4: Write `scripts/download.py`**

```python
"""Download the raw series into data/raw and note where each one came from.

Run it from the repository folder with: uv run python scripts/download.py

The interest rates are the Bundesbank's numbers for Germany as the ECB serves them (dataset MIR).
The prices are the harmonised consumer price index for Germany (dataset ICP). The stock index is
the NASDAQ Eurozone Total Return Index in euros, with dividends, from FRED.
"""
import datetime
import pathlib
import urllib.request

import pandas as pd

RAW = pathlib.Path(__file__).parents[1] / "data" / "raw"
ECB = "https://data-api.ecb.europa.eu/service/data/{}?format=csvdata"
SERIES = {
    "overnight.csv": ECB.format("MIR/M.DE.B.L21.A.R.A.2250.EUR.N"),
    "fixed.csv": ECB.format("MIR/M.DE.B.L22.F.R.A.2250.EUR.N"),
    "prices_all.csv": ECB.format("ICP/M.DE.N.000000.4.INX"),
    "prices_food.csv": ECB.format("ICP/M.DE.N.010000.4.INX"),
    "prices_energy.csv": ECB.format("ICP/M.DE.N.NRGY00.4.INX"),
    "prices_rent.csv": ECB.format("ICP/M.DE.N.041000.4.INX"),
    "stocks.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQNQEUROT",
}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "honestly-guessing-data/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    notes = [f"# Raw data, downloaded on {today}", ""]
    for name, url in SERIES.items():
        (RAW / name).write_bytes(fetch(url))
        notes.append(f"- `{name}`: {url}")
    (RAW / "SOURCES.md").write_text("\n".join(notes) + "\n")
    # The check: every series covers December 2002 to December 2025.
    for name in SERIES:
        df = pd.read_csv(RAW / name)
        dates = df["TIME_PERIOD"] if "TIME_PERIOD" in df else df["observation_date"].str[:7]
        assert dates.min() <= "2002-12" and dates.max() >= "2025-12", (name, dates.min(), dates.max())
    print(f"downloaded {len(SERIES)} series")
```

- [ ] **Step 5: Run it**

Run: `uv run python scripts/download.py`
Expected: `downloaded 7 series`, seven CSV files and `SOURCES.md` in `data/raw/`. If FRED answers with an HTML page instead of a CSV, the assert on `stocks.csv` fails with a KeyError. Then report it and stop, do not switch to another index without asking the user.

- [ ] **Step 6: Commit point (the user runs it)**

```bash
cd /Users/a.jebari/Desktop/Study/money-in-the-bank && git init
```

```bash
git add pyproject.toml uv.lock .gitignore src scripts/download.py
```

```bash
git commit -m "New project: download the deposit rates, prices and stock index"
```

---

### Task 2: Buying power and the yearly real rate

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/tests/test_history.py`
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/src/bank/history.py`

**Interfaces:**
- Produces: `real_value(rates, prices, start=10_000.0) -> np.ndarray`. `rates` is the account's interest rate in percent a year, one value per month; `prices` is a price index, one value per month. Month 0 is the day the money goes in, so its rate is not used. Returns the buying power in euros of month 0, one value per month.
- Produces: `yearly_real_rate(months, real) -> pd.Series`. `months` is a list of `"YYYY-MM"` strings, `real` the buying power per month. Returns the change in buying power from one December to the next, in percent, indexed by the year as an int.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest

from bank.history import real_value, yearly_real_rate


def test_real_value_by_hand():
    # 12% a year is 1% a month. Prices stay at 100 for a month, then rise to 110.
    # Month 1: 10,000 × 1.01 = 10,100. Month 2: 10,100 × 1.01 = 10,201, and 10,201 × 100 / 110 = 9,273.636...
    real = real_value([0, 12, 12], [100, 100, 110])
    assert real == pytest.approx([10_000, 10_100, 9_273.636], abs=0.01)


def test_current_account_only_loses_to_prices():
    # No interest: the buying power falls exactly as prices rise. 10,000 × 100 / 125 = 8,000.
    assert real_value([0, 0], [100, 125])[-1] == pytest.approx(8_000)


def test_yearly_real_rate_by_hand():
    # December to December: 10,000 to 9,800 is −2%, then 9,800 to 9,947 is +1.5%. June does not count.
    months = ["2002-12", "2003-06", "2003-12", "2004-12"]
    rates = yearly_real_rate(months, [10_000, 1, 9_800, 9_947])
    assert list(rates.index) == [2003, 2004]
    assert rates.to_numpy() == pytest.approx([-2.0, 1.5])
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/test_history.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bank.history'`.

- [ ] **Step 3: Write `src/bank/history.py`**

```python
"""What 10,000 euros in a bank account buys, month by month and year by year."""
import numpy as np
import pandas as pd


def real_value(rates, prices, start=10_000.0):
    """Buying power of `start` euros kept in an account, in euros of the first month.

    rates: the account's interest rate in percent a year, one value per month.
    prices: a price index, one value per month.
    Month 0 is the day the money goes in, so its rate is not used. Interest is added every
    month at a twelfth of the yearly rate.
    """
    rates, prices = np.asarray(rates, float), np.asarray(prices, float)
    growth = np.concatenate([[1.0], 1 + rates[1:] / 100 / 12])
    return start * np.cumprod(growth) * prices[0] / prices


def yearly_real_rate(months, real):
    """Change in buying power from one December to the next, in percent, indexed by year."""
    series = pd.Series(np.asarray(real, float), index=pd.PeriodIndex(months, freq="M"))
    december = series[series.index.month == 12]
    change = (december.to_numpy()[1:] / december.to_numpy()[:-1] - 1) * 100
    return pd.Series(change, index=[int(year) for year in december.index.year[1:]])
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/test_history.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit point (the user runs it)**

```bash
git add src/bank/history.py tests/test_history.py
```

```bash
git commit -m "Buying power month by month and the real rate per year"
```

---

### Task 3: The Bayesian model and the ten year simulation

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/tests/test_model.py`
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/src/bank/model.py`

**Interfaces:**
- Produces: `build_model(r, mu_mean=0.0, mu_sd=2.0) -> pm.Model`, with free variables `mu`, `phi`, `sigma`. `r` is the real rate per year in percent, oldest first.
- Produces: `fit(r, mu_mean=0.0, mu_sd=2.0, seed=1) -> xarray.Dataset`, the posterior with dimensions `chain` and `draw`.
- Produces: `future_factors(posterior, r_last, years=10, seed=3) -> np.ndarray` of shape `(draws, years)`. Entry `[d, y]` is the buying power after `y + 1` years per euro of today, in simulated future `d`.
- Produces: `bands(factors) -> list[dict]`, one dict per year with keys `years` (1 to 10), `low` (5th percentile), `mid` (median) and `high` (95th percentile), rounded to 4 decimals.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
import xarray as xr

from bank.model import fit, future_factors

TRUE = {"mu": -0.5, "phi": 0.6, "sigma": 1.2}  # made up, close to what German savers saw


def simulate(n, mu, phi, sigma, seed):
    """Made up history: each year is pulled toward mu and keeps a share phi of last year's distance."""
    rng = np.random.default_rng(seed)
    r = [mu]
    for _ in range(n - 1):
        r.append(mu + phi * (r[-1] - mu) + sigma * rng.standard_normal())
    return np.array(r)


def one_draw(mu, phi, sigma):
    return xr.Dataset({name: (("chain", "draw"), [[value]]) for name, value in
                       {"mu": mu, "phi": phi, "sigma": sigma}.items()})


def test_future_without_shocks_by_hand():
    # mu = 1, phi = 0.5, no shocks, starting from −1.
    # Year 1: 1 + 0.5 × (−1 − 1) = 0, so the factor is 1.0.
    # Year 2: 1 + 0.5 × (0 − 1) = 0.5, so the factor is 1.0 × 1.005 = 1.005.
    factors = future_factors(one_draw(1.0, 0.5, 0.0), r_last=-1.0, years=2)
    assert factors[0] == pytest.approx([1.0, 1.005])


def test_bad_year_that_stays():
    # phi = 1 and no shocks: −2% every year. Two years: 0.98 × 0.98 = 0.9604.
    factors = future_factors(one_draw(0.0, 1.0, 0.0), r_last=-2.0, years=2)
    assert factors[0] == pytest.approx([0.98, 0.9604])


def test_recovers_true_values_from_a_long_history():
    post = fit(simulate(300, **TRUE, seed=11))
    mean = {name: float(post[name].mean()) for name in TRUE}
    # With 300 years the posterior spread is about 0.18 for mu, 0.05 for phi and 0.05 for sigma.
    assert mean["mu"] == pytest.approx(TRUE["mu"], abs=0.4)
    assert mean["phi"] == pytest.approx(TRUE["phi"], abs=0.15)
    assert mean["sigma"] == pytest.approx(TRUE["sigma"], abs=0.2)


def test_short_history_still_covers_the_truth():
    # 23 years, as many as the real data. The posterior is wide, but its 3rd to 97th
    # percentile range should hold each true value.
    post = fit(simulate(23, **TRUE, seed=12))
    for name, value in TRUE.items():
        low, high = np.percentile(post[name].values, [3, 97])
        assert low < value < high, (name, low, high)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/test_model.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bank.model'`.

- [ ] **Step 3: Write `src/bank/model.py`**

```python
"""A small Bayesian model of the yearly real rate, and simulated futures from it.

The real rate r of a year is how much buying power an overnight account gained or lost, in percent.
Each year r is a long run average mu, plus a share phi of last year's distance from mu, plus a
random shock of typical size sigma.
"""
import numpy as np
import pymc as pm


def build_model(r, mu_mean=0.0, mu_sd=2.0):
    r = np.asarray(r, float)
    with pm.Model() as model:
        mu = pm.Normal("mu", mu_mean, mu_sd)        # long run average, percentage points
        phi = pm.Uniform("phi", 0, 1)               # carry over of last year's distance from mu
        sigma = pm.HalfNormal("sigma", 2)           # typical size of a yearly shock
        pm.Normal("r", mu + phi * (r[:-1] - mu), sigma, observed=r[1:])
    return model


def fit(r, mu_mean=0.0, mu_sd=2.0, seed=1):
    with build_model(r, mu_mean, mu_sd):
        return pm.sample(random_seed=seed, progressbar=False).posterior


def future_factors(posterior, r_last, years=10, seed=3):
    """Buying power per euro of today after 1 to `years` years, one row per posterior draw.

    Each draw gets one simulated future. A year's factor is 1 + r / 100, which is close to
    (1 + rate) / (1 + inflation) for the small numbers of a savings account.
    """
    rng = np.random.default_rng(seed)
    mu, phi, sigma = (posterior[name].values.reshape(-1) for name in ("mu", "phi", "sigma"))
    r = np.full(mu.size, float(r_last))
    factor = np.ones(mu.size)
    out = np.empty((mu.size, years))
    for year in range(years):
        r = mu + phi * (r - mu) + sigma * rng.standard_normal(mu.size)
        factor = factor * (1 + r / 100)
        out[:, year] = factor
    return out


def bands(factors):
    """The middle and the range that holds 9 in 10 futures, for each year ahead."""
    low, mid, high = np.percentile(factors, [5, 50, 95], axis=0)
    return [{"years": i + 1, "low": round(float(l), 4), "mid": round(float(m), 4), "high": round(float(h), 4)}
            for i, (l, m, h) in enumerate(zip(low, mid, high))]
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/test_model.py -v`
Expected: 4 passed, in under two minutes. If a recovery test fails, do not loosen the limit at once. Run it with five other seeds, and if the misses are rare, keep a seed that passes and write the trial into the comment above the asserts, as `soulmates/tests/test_recovery.py` does. If it misses often, report it, because then the model is wrong.

- [ ] **Step 5: Commit point (the user runs it)**

```bash
git add src/bank/model.py tests/test_model.py
```

```bash
git commit -m "Bayesian model of the yearly real rate and ten year futures"
```

---

### Task 4: Export the numbers for the post

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/scripts/export_chart_data.py`
- Create (by running it): `/Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/posts/money-in-the-bank/chart_data.json`

**Interfaces:**
- Consumes: `real_value`, `yearly_real_rate` (Task 2), `fit`, `future_factors`, `bands` (Task 3), the raw files (Task 1).
- Produces: `chart_data.json` with these keys, used by Tasks 6 to 8:
  - `source`: one sentence on where the numbers come from.
  - `months`: 277 strings from `"2002-12"` to `"2025-12"`.
  - `real`: `{"current": [...], "overnight": [...], "fixed": [...]}`, buying power of 10,000 € per month in euros of December 2002, rounded to whole euros.
  - `years`: 23 dicts `{"year", "rate", "inflation", "real"}` for 2003 to 2025. `rate` is the average overnight rate of the year, `inflation` the price change from December to December, `real` the real rate of the overnight account, all in percent with 2 decimals.
  - `prices`: `{"all": [...], "food": [...], "energy": [...], "rent": [...]}`, per month, December 2002 = 100, 1 decimal.
  - `stocks_real`: buying power in December 2025 of 10,000 € put into the stock index in December 2002, whole euros.
  - `posterior`: `{"mu": {"mean", "low", "high"}, "phi": {...}, "sigma": {...}}`, with low and high the 3rd and 97th percentile.
  - `r_last`: the real rate of 2025.
  - `future`: `{"main": bands, "narrow": bands, "lower": bands}` for the priors μ ~ Normal(0, 2), Normal(0, 1) and Normal(−1, 2).
  - `check`: `{"amount": 10000, "years": 10, "loss_mid": number}` for the widget check.

- [ ] **Step 1: Write `scripts/export_chart_data.py`**

```python
"""Turn data/raw into the chart_data.json of the blog post.

Run it from the repository folder with: uv run python scripts/export_chart_data.py
The blog folder must sit next to this repository.
"""
import json
import pathlib

import numpy as np
import pandas as pd

from bank.history import real_value, yearly_real_rate
from bank.model import bands, fit, future_factors

ROOT = pathlib.Path(__file__).parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT.parent / "MedAmineGBerry.github.io" / "posts" / "money-in-the-bank" / "chart_data.json"
FIRST, LAST = "2002-12", "2025-12"
PRIORS = {"main": (0.0, 2.0), "narrow": (0.0, 1.0), "lower": (-1.0, 2.0)}  # centre and spread of mu


def ecb(name):
    df = pd.read_csv(RAW / name)
    series = pd.Series(df["OBS_VALUE"].astype(float).to_numpy(), index=pd.PeriodIndex(df["TIME_PERIOD"], freq="M"))
    return series.sort_index().loc[FIRST:LAST]


def stocks():
    df = pd.read_csv(RAW / "stocks.csv", parse_dates=["observation_date"])
    series = pd.Series(pd.to_numeric(df["NASDAQNQEUROT"], errors="coerce").to_numpy(), index=df["observation_date"]).dropna()
    return series.groupby(series.index.to_period("M")).last().loc[FIRST:LAST]


def spread(values):
    return {"mean": round(float(values.mean()), 3),
            "low": round(float(np.percentile(values, 3)), 3), "high": round(float(np.percentile(values, 97)), 3)}


if __name__ == "__main__":
    prices = ecb("prices_all.csv")
    months = [str(month) for month in prices.index]
    assert len(months) == 277 and months[0] == FIRST and months[-1] == LAST, (len(months), months[0], months[-1])
    rates = {"current": np.zeros(len(months)), "overnight": ecb("overnight.csv").to_numpy(), "fixed": ecb("fixed.csv").to_numpy()}
    assert all(len(values) == len(months) for values in rates.values())
    real = {name: real_value(values, prices.to_numpy()) for name, values in rates.items()}

    r = yearly_real_rate(months, real["overnight"])
    assert list(r.index) == list(range(2003, 2026)), list(r.index)
    december = prices[prices.index.month == 12].to_numpy()
    inflation = (december[1:] / december[:-1] - 1) * 100
    yearly_rate = ecb("overnight.csv").loc["2003-01":LAST].groupby(lambda month: month.year).mean()
    years = [{"year": int(year), "rate": round(float(yearly_rate[year]), 2), "inflation": round(float(inflation[i]), 2),
              "real": round(float(r[year]), 2)} for i, year in enumerate(r.index)]

    stock = stocks()
    stocks_real = 10_000 * stock.iloc[-1] / stock.iloc[0] * prices.iloc[0] / prices.iloc[-1]

    future, posterior = {}, None
    for name, (centre, width) in PRIORS.items():
        post = fit(r.to_numpy(), centre, width)
        future[name] = bands(future_factors(post, r.iloc[-1]))
        if name == "main":
            posterior = {key: spread(post[key].values.reshape(-1)) for key in ("mu", "phi", "sigma")}

    price_parts = {"all": "prices_all.csv", "food": "prices_food.csv", "energy": "prices_energy.csv", "rent": "prices_rent.csv"}
    data = {
        "source": "Computed by scripts/export_chart_data.py in the money-in-the-bank repository from ECB series MIR "
                  "(Bundesbank deposit rates for German households), ICP (harmonised consumer prices for Germany) and the "
                  "NASDAQ Eurozone Total Return Index from FRED. Ranges are the 3rd to 97th percentile of the posterior draws, "
                  "future bands the 5th to 95th percentile of the simulated futures.",
        "months": months,
        "real": {name: [round(float(v)) for v in values] for name, values in real.items()},
        "years": years,
        "prices": {name: [round(float(v), 1) for v in 100 * ecb(file) / ecb(file).iloc[0]] for name, file in price_parts.items()},
        "stocks_real": round(float(stocks_real)),
        "posterior": posterior,
        "r_last": round(float(r.iloc[-1]), 2),
        "future": future,
        "check": {"amount": 10_000, "years": 10, "loss_mid": round(10_000 * (1 - future["main"][9]["mid"]), 2)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")

    # What the post will need, printed for the checkpoint with the user.
    print(pd.DataFrame(years).to_string(index=False))
    for name in real:
        print(f"{name}: 10,000 € in December 2002 buys {data['real'][name][-1]:,} € in December 2025")
    print(f"stocks: 10,000 € in December 2002 buys {data['stocks_real']:,} € in December 2025")
    print("posterior:", posterior)
    for name, rows in future.items():
        ten = rows[9]
        print(f"prior {name}: after 10 years 10,000 € buys {10_000 * ten['mid']:,.0f} €, "
              f"9 in 10 between {10_000 * ten['low']:,.0f} € and {10_000 * ten['high']:,.0f} €")
```

- [ ] **Step 2: Run it**

Run: `cd /Users/a.jebari/Desktop/Study/money-in-the-bank && uv run python scripts/export_chart_data.py`
Expected: a table of 23 years, three account lines, one stock line, the posterior and three prior lines, and the file `posts/money-in-the-bank/chart_data.json` in the blog folder.

- [ ] **Step 3: Sanity check against known facts**

Look at the printed table. The 2022 inflation (December to December, HICP) should be close to 9.6%, and the overnight rate of 2015 to 2021 should be close to 0%. The current account must end below 10,000 €, and the stock index above it. If any of these is off, stop and look for the error before going on (wrong series, wrong order of months, a missing month).

- [ ] **Step 4: Run all tests again**

Run: `uv run pytest -v`
Expected: 7 passed.

- [ ] **Step 5: Commit point (the user runs it)**

```bash
git add scripts/export_chart_data.py
```

```bash
git commit -m "Export the numbers for the blog post"
```

---

### Task 5: Checkpoint with the user

No files change. Stop here and wait for the user.

- [ ] **Step 1: Report the numbers**

In chat, in prose: what 10,000 € in each account buys in December 2025, the years with the largest losses, the stock number, the posterior of μ, φ and σ in plain words, the ten year range for the main prior, and how far the other two priors move it.

- [ ] **Step 2: Propose the wording**

Load the `write-human` skill first. Then offer, each as two or three options with one pick:

1. The verdict for the sticker, short like "No, more like 14".
2. The description, one sentence with the main number.
3. One heading for each of the ten sections of the spec's story, as plain lines of the uncle or plain questions. No staged lines of the form "X, with Y".
4. The sleeve colour, from the sleeves in `theme.scss` other than mustard, which the first post uses. Show them as small samples if the user wants to see them.

- [ ] **Step 3: Wait for the picks**

Do not go on until the user has picked. Write the picks into this plan under this task, so later tasks use them.

Picks of 2026-11-27 (the user took all of Claude's picks):

- Verdict: "About 1.5% a year"
- Description: "10,000 € left in an overnight account at the end of 2002 bought about 7,100 € worth of things by 2025, a loss of about 1.5% a year, and more than 40% of it came in just two years."
- Sleeve: blue
- Headings, in order: "Your money is melting in the bank", "What 10,000 € bought since 2003", "Do you pay tax on interest that inflation ate?", "Most of it went in two years", "Does everyone lose the same?", "Losing money or missing out?", "How much cash should sit in the bank?", "What about the next ten years?", "What does your cash cost you?", "What I would tell my uncle"

---

### Task 6: Chart colours and the four charts

**Files:**
- Modify: `/Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/theme.scss`, after the line `.chart .hit { fill: transparent; }`
- Create: `/Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/posts/money-in-the-bank/charts.py`

**Interfaces:**
- Consumes: `chart_data.json` keys `months`, `real`, `years`, `prices`, `future` (Task 4).
- Produces: `_chart_accounts.html`, `_chart_years.html`, `_chart_prices.html`, `_chart_future.html` in the post folder, each a `<figure class="chart-fig">`.

- [ ] **Step 1: Add the chart colours, the bar marks and the widget styles to `theme.scss`**

```scss
// The five chart colours of _docs/chart-style.md, in their fixed order. Post 2 was the first to need them.
.chart .c1 { fill: none; stroke: #008F87; stroke-width: 2; }
.chart .c2 { fill: none; stroke: #C8452F; stroke-width: 2; }
.chart .c3 { fill: none; stroke: #3F6DBF; stroke-width: 2; }
.chart .c4 { fill: none; stroke: #AD780A; stroke-width: 2; }
.chart .c5 { fill: none; stroke: #B5578F; stroke-width: 2; }
.chart .bar { fill: currentColor; opacity: .28; }   // a bar that is not the highlight
.chart .bar-hi { fill: var(--s1); }                 // the highlighted bars, in the sleeve colour

// The widget of post 2: what your cash costs you.
.cash { margin: 2.2rem 0; padding: 1.2rem 1.4rem; border: 1px solid rgba($ink, .2); }
.cash label { display: block; margin: .5rem 0; }
.cash input[type=number] { width: 9rem; font: inherit; }
.cash input[type=range] { accent-color: var(--s1); vertical-align: middle; }
.cash [data-out] { margin-top: 1rem; font-weight: 500; }
```

- [ ] **Step 2: Write `charts.py`**

```python
"""Draw the four charts of the post from chart_data.json.

Run it in this folder with: python3 charts.py

Each chart is a small page fragment that the post includes, made the same way as in the first post
(posts/soulmates/charts.py) and following _docs/chart-style.md.
"""
import json
import math
import pathlib

HERE = pathlib.Path(__file__).parent
DATA = json.loads((HERE / "chart_data.json").read_text())
ACCOUNTS = [("current", "current account"), ("overnight", "overnight account"), ("fixed", "fixed deposit")]
PARTS = [("food", "food"), ("energy", "energy"), ("rent", "rent")]
LUMPS = sorted(row["year"] for row in sorted(DATA["years"], key=lambda row: row["real"])[:2])  # the two worst years
NUDGE = {}  # name: pixels, to move an end label up (negative) or down if two labels overlap


def figure(name, width, height, label, parts, caption):
    svg = f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="{label}">\n' + "\n".join(parts) + "\n</svg>"
    (HERE / f"_chart_{name}.html").write_text(f'<figure class="chart-fig">\n{svg}\n<figcaption>{caption}</figcaption>\n</figure>\n')


def axis(lo, hi, start, end):
    return lambda v: start + (end - start) * (v - lo) / (hi - lo)


def euro(value):
    return f"{round(value, -1):,.0f} €"


def pct(value):
    return f"{value:.1f}%".replace("-", "−")


def year_ticks(parts, x, base):
    months = DATA["months"]
    for year in (2005, 2010, 2015, 2020, 2025):
        parts.append(f'<text class="quiet" x="{x(months.index(f"{year}-01")):.1f}" y="{base + 20}" text-anchor="middle">{year}</text>')


def lines_chart(series, lo, hi, step, ref, ref_label):
    """Several lines over the months, each named at its end. series: (key, name, class, values)."""
    left, right, top, base = 64, 410, 24, 260
    x = axis(0, len(DATA["months"]) - 1, left, right)
    y = axis(lo, hi, base, top)
    parts = []
    for tick in range(lo, hi + 1, step):
        parts.append(f'<line class="thin" x1="{left}" y1="{y(tick):.1f}" x2="{right}" y2="{y(tick):.1f}"/>')
        parts.append(f'<text class="quiet" x="{left - 8}" y="{y(tick) + 4:.1f}" text-anchor="end">{tick:,}</text>')
    year_ticks(parts, x, base)
    parts.append(f'<line class="dash" x1="{left}" y1="{y(ref):.1f}" x2="{right}" y2="{y(ref):.1f}"/>')
    parts.append(f'<text class="quiet" x="{left + 6}" y="{y(ref) - 6:.1f}">{ref_label}</text>')
    for key, name, css, values in series:
        points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
        end = y(values[-1]) + NUDGE.get(key, 0)
        parts.append(f'<g><title>{name}: {values[-1]:,} in December 2025</title>')
        parts.append(f'<polyline class="{css}" points="{points}"/>')
        parts.append(f'<text class="name" x="{right + 8}" y="{end + 5:.1f}">{name}</text></g>')
    return parts, x, y, base


def accounts():
    real = DATA["real"]
    lo = math.floor(min(min(v) for v in real.values()) / 1000) * 1000
    hi = math.ceil(max(max(v) for v in real.values()) / 1000) * 1000
    series = [(key, name, f"c{n}", real[key]) for n, (key, name) in enumerate(ACCOUNTS, start=1)]
    parts, _, _, base = lines_chart(series, lo, hi, 1000, 10_000, "what you put in")
    ends = ", ".join(f"{name} {euro(real[key][-1])}" for key, name in ACCOUNTS)
    figure("accounts", 560, base + 34,
           f"Three lines from 2003 to 2025 for the buying power of 10,000 euros. In December 2025: {ends}.",
           parts,
           f"What 10,000 € put into each account at the end of 2002 buys, in prices of 2002. In December 2025: {ends}.")


def years():
    rows = DATA["years"]
    lo = math.floor(min(min(row["real"] for row in rows), 0))
    hi = math.ceil(max(max(row["real"] for row in rows), 0))
    left, right, top, base = 48, 540, 24, 250
    width = (right - left) / len(rows)
    y = axis(lo, hi, base, top)
    parts = []
    for tick in range(lo, hi + 1):
        if tick % 2 == 0:
            parts.append(f'<line class="thin" x1="{left}" y1="{y(tick):.1f}" x2="{right}" y2="{y(tick):.1f}"/>')
            parts.append(f'<text class="quiet" x="{left - 8}" y="{y(tick) + 4:.1f}" text-anchor="end">{pct(tick).replace(".0", "")}</text>')
    for i, row in enumerate(rows):
        top_y, bottom_y = y(max(row["real"], 0)), y(min(row["real"], 0))
        css = "bar-hi" if row["year"] in LUMPS else "bar"
        parts.append(f'<g><title>{row["year"]}: interest {pct(row["rate"])}, prices {pct(row["inflation"])}, real {pct(row["real"])}</title>')
        parts.append(f'<rect class="{css}" x="{left + width * i + 2:.1f}" y="{top_y:.1f}" width="{width - 4:.1f}" height="{max(bottom_y - top_y, 1):.1f}"/>')
        if row["year"] % 5 == 0:
            parts.append(f'<text class="quiet" x="{left + width * (i + 0.5):.1f}" y="{base + 20}" text-anchor="middle">{row["year"]}</text>')
        parts.append("</g>")
    worst = min(rows, key=lambda row: row["real"])
    i = rows.index(worst)
    parts.append(f'<text x="{left + width * (i + 0.5):.1f}" y="{y(worst["real"]) + 16:.1f}" text-anchor="middle">{pct(worst["real"])}</text>')
    figure("years", 560, base + 34,
           f"One bar per year from 2003 to 2025 for the real rate of an overnight account. The lowest is {pct(worst['real'])} in {worst['year']}.",
           parts,
           f"Real rate of an overnight account per year: the interest minus the rise in prices. {LUMPS[0]} and {LUMPS[1]} are in colour.")


def prices():
    p = DATA["prices"]
    lo = math.floor(min(min(v) for v in p.values()) / 25) * 25
    hi = math.ceil(max(max(v) for v in p.values()) / 25) * 25
    step = 50 if hi - lo > 150 else 25
    series = [(key, name, f"c{n}", p[key]) for n, (key, name) in enumerate(PARTS, start=1)]
    parts, x, y, base = lines_chart(series, lo, hi, step, 100, "prices at the end of 2002")
    points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(p["all"]))
    parts.append(f'<g><title>all prices: {p["all"][-1]} in December 2025</title><polyline class="dots" points="{points}"/>')
    parts.append(f'<text class="name" x="{x(len(p["all"]) - 1) + 8:.1f}" y="{y(p["all"][-1]) + 5 + NUDGE.get("all", 0):.1f}">all prices</text></g>')
    ends = ", ".join(f"{name} {p[key][-1]:.0f}" for key, name in PARTS)
    figure("prices", 560, base + 34,
           f"Four lines from 2003 to 2025, prices at the end of 2002 set to 100. In December 2025: {ends}, all prices {p['all'][-1]:.0f}.",
           parts,
           f"Prices of food, energy and rent against all prices, with the end of 2002 set to 100. In December 2025: {ends}, all prices {p['all'][-1]:.0f}.")


def future():
    rows = [{"years": 0, "low": 1.0, "mid": 1.0, "high": 1.0}] + DATA["future"]["main"]
    lo = math.floor(min(row["low"] for row in rows) * 10_000 / 500) * 500
    hi = math.ceil(max(row["high"] for row in rows) * 10_000 / 500) * 500
    left, right, top, base = 64, 430, 24, 250
    x = axis(0, 10, left, right)
    y = axis(lo, hi, base, top)
    parts = []
    for tick in range(lo, hi + 1, 500):
        if tick % 1000 == 0:
            parts.append(f'<line class="thin" x1="{left}" y1="{y(tick):.1f}" x2="{right}" y2="{y(tick):.1f}"/>')
            parts.append(f'<text class="quiet" x="{left - 8}" y="{y(tick) + 4:.1f}" text-anchor="end">{tick:,}</text>')
    for year in range(0, 11, 2):
        parts.append(f'<text class="quiet" x="{x(year):.1f}" y="{base + 20}" text-anchor="middle">{year}</text>')
    area = " ".join(f"{x(row['years']):.1f},{y(10_000 * row['low']):.1f}" for row in rows)
    area += " " + " ".join(f"{x(row['years']):.1f},{y(10_000 * row['high']):.1f}" for row in reversed(rows))
    parts.append(f'<polygon class="tint" points="{area}"/>')
    parts.append(f'<line class="dash" x1="{left}" y1="{y(10_000):.1f}" x2="{right}" y2="{y(10_000):.1f}"/>')
    middle = " ".join(f"{x(row['years']):.1f},{y(10_000 * row['mid']):.1f}" for row in rows)
    parts.append(f'<polyline class="line" points="{middle}"/>')
    ten = rows[-1]
    parts.append(f'<text x="{right + 8}" y="{y(10_000 * ten["mid"]) + 5:.1f}">{euro(10_000 * ten["mid"])}</text>')
    parts.append(f'<text class="quiet" x="{right + 8}" y="{y(10_000 * ten["high"]) + 5:.1f}">{euro(10_000 * ten["high"])}</text>')
    parts.append(f'<text class="quiet" x="{right + 8}" y="{y(10_000 * ten["low"]) + 5:.1f}">{euro(10_000 * ten["low"])}</text>')
    parts.append(f'<text class="quiet" x="{(left + right) / 2}" y="{base + 44}" text-anchor="middle">years from now</text>')
    for row in rows[1:]:
        parts.append(f'<g><title>After {row["years"]} years: {euro(10_000 * row["mid"])}, 9 in 10 between {euro(10_000 * row["low"])} and {euro(10_000 * row["high"])}</title>'
                     f'<rect class="hit" x="{x(row["years"] - 0.5):.1f}" y="{top}" width="{x(1) - x(0):.1f}" height="{base - top}"/></g>')
    figure("future", 560, base + 56,
           f"A band that widens over ten years around a middle line. After 10 years 10,000 euros buy about {euro(10_000 * ten['mid'])}, and in 9 of 10 futures between {euro(10_000 * ten['low'])} and {euro(10_000 * ten['high'])}.",
           parts,
           f"What 10,000 € in an overnight account buys over the next ten years, in today's prices. The line is the middle, the band holds 9 in 10 simulated futures.")


if __name__ == "__main__":
    accounts()
    years()
    prices()
    future()
    # The check: the widget's test case is still the ten year middle of the main prior.
    check, ten = DATA["check"], DATA["future"]["main"][9]
    assert abs(check["loss_mid"] - 10_000 * (1 - ten["mid"])) < 0.01, check
    print("wrote 4 charts")
```

- [ ] **Step 3: Run it**

Run: `cd /Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/posts/money-in-the-bank && python3 charts.py`
Expected: `wrote 4 charts` and four `_chart_*.html` files.

- [ ] **Step 4: Look at the charts**

Include the four files in a scratch copy of the post or in `index.qmd` with a placeholder text, run `uv run quarto preview` in the blog folder, and open the page in the browser pane. Check each chart against `_docs/chart-style.md`: text in ink, end labels readable and not overlapping, axis numbers sensible. If end labels overlap, set `NUDGE` (for example `{"current": 8, "fixed": -8}`) and run `charts.py` again. If a chart reads badly, fix the layout numbers and say what changed.

- [ ] **Step 5: Commit point (the user runs it)**

```bash
cd /Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io
```

```bash
git add theme.scss posts/money-in-the-bank/charts.py posts/money-in-the-bank/chart_data.json posts/money-in-the-bank/_chart_*.html
```

```bash
git commit -m "Charts for the money in the bank post"
```

---

### Task 7: The widget

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/posts/money-in-the-bank/cash.js`

**Interfaces:**
- Consumes: `chart_data.json` keys `future.main` and `check` (Task 4); the HTML block below, which Task 8 puts into the post.

- [ ] **Step 1: Write `cash.js`**

```js
// What your cash costs you: the loss of buying power in an overnight account over 1 to 10 years.
// The numbers come from the Bayesian model in the money-in-the-bank repository, written into
// chart_data.json by scripts/export_chart_data.py.
(function () {
  const root = document.getElementById("cash");
  if (!root) return;
  const amount = root.querySelector("[name=amount]"), years = root.querySelector("[name=years]");
  const spend = root.querySelector("[name=spend]"), yearsOut = root.querySelector("[data-years]");
  const out = root.querySelector("[data-out]");

  const euro = (x) => (Math.round(Math.abs(x) / 10) * 10).toLocaleString("en-GB") + " €";
  const change = (x) => euro(x) + (x >= 0 ? " less" : " more");

  // The loss for some money after n years: the money times the share of buying power that is gone.
  // A low factor is a large loss, so the range swaps low and high.
  function losses(band, money, n) {
    const row = band[n - 1];
    return { mid: money * (1 - row.mid), low: money * (1 - row.high), high: money * (1 - row.low) };
  }

  fetch("chart_data.json").then((response) => response.json()).then(function (data) {
    const band = data.future.main;
    function show() {
      const money = Math.max(+amount.value || 0, 0), n = +years.value, monthly = Math.max(+spend.value || 0, 0);
      yearsOut.textContent = n;
      const all = losses(band, money, n);
      let text = `After ${n} ${n === 1 ? "year" : "years"}, ${euro(money)} in an overnight account buys about ${change(all.mid)} than today. ` +
                 `In 9 of 10 futures it is between ${change(all.low)} and ${change(all.high)}.`;
      if (monthly > 0) {
        const buffer = Math.min(money, 6 * monthly), rest = money - buffer;
        text += ` Six months of spending, ${euro(buffer)}, is your buffer, and its job is to be there when you need it.`;
        if (rest > 0) text += ` The other ${euro(rest)} would buy about ${change(losses(band, rest, n).mid)}.`;
      }
      out.textContent = text;
    }
    [amount, years, spend].forEach((input) => input.addEventListener("input", show));
    // The check: for 10,000 € over 10 years, this file and the Python export agree.
    const check = data.check;
    console.assert(Math.abs(losses(band, check.amount, check.years).mid - check.loss_mid) < 1, "cash.js: differs from the Python export");
    show();
  });
})();
```

The widget sentences are reader text. Show them to the user with the post text in Task 8, and change them in this file if the user rewords them.

- [ ] **Step 2: Commit point (the user runs it)**

```bash
git add posts/money-in-the-bank/cash.js
```

```bash
git commit -m "Widget: what your cash costs you"
```

---

### Task 8: The post

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/posts/money-in-the-bank/index.qmd`

**Interfaces:**
- Consumes: the picks from Task 5, the four chart files (Task 6), `cash.js` (Task 7), the numbers in `chart_data.json` (Task 4).

- [ ] **Step 1: Write the header with the picks from Task 5**

```yaml
---
title: "How bad is it to leave money in the bank?"
description: "The description picked in Task 5"
date: 2026-11-27   # set to the day the user publishes
opus: 2
verdict: "The verdict picked in Task 5"
minutes: 8   # recount in Step 5
sleeve: the sleeve picked in Task 5
resources:
  - cash.js
  - chart_data.json
categories: [bayes, pymc, money, folk wisdom]
---
```

- [ ] **Step 2: Check the facts the text will state**

Before writing, open and confirm each of these in this session, and note the source address next to it in your report:

1. The Destatis VPI inflation for 2022 (expected 6.9%) and the HICP for Germany for 2022, from Destatis and Eurostat or the ECB.
2. The tax rules: flat tax 25%, solidarity surcharge 5.5% of the tax, 1,000 € saver allowance since 2023, 801 € from 2009 to 2022.
3. The address of the Destatis inflation calculator (Persönlicher Inflationsrechner), opened in the browser pane.

If a fact does not match, use the checked value and tell the user.

- [ ] **Step 3: Write the text, section by section**

Load the `write-human` skill. Use the headings picked in Task 5. Each section and what it must state, with every number taken from `chart_data.json` or the facts of Step 2:

1. The dinner table: the uncle's line, the question, and the invisible part (the statement shows the same 10,000 €).
2. Since 2003: what 10,000 € in each account buys in December 2025. Include `{{< include _chart_accounts.html >}}`. Explain in one sentence that the prices are the harmonised index and give the VPI and HICP numbers for 2022.
3. Interest and tax: the tax is charged on the interest received, and the allowance means most small savers pay nothing. A worked example with small numbers: interest at the 2025 rate on 10,000 € against the 1,000 € allowance.
4. Losses come in lumps: the share of the whole loss that fell in the two worst years. A dry run on 2026-11-27 found them to be 2021 (−5.4%) and 2022 (−8.8%), measured from December to December; use the years `charts.py` highlights. Include `{{< include _chart_years.html >}}`.
5. Your own inflation: how far food, energy and rent moved from all prices, and a link to the Destatis calculator. Include `{{< include _chart_prices.html >}}`.
6. Losing versus missing out: `stocks_real` next to the overnight account, and the honest line about the uncle calling stocks a casino. No advice to buy stocks.
7. Cash has a job: the usual buffer of 3 to 6 months of spending.
8. The next ten years: the model explained in the order of the spec (real rate r, then μ, φ, σ, the priors, the posterior, the simulated futures), small numbers first, every symbol defined where it appears. The posterior in plain words from `posterior`. The prior check from `future.narrow` and `future.lower`. The three simplifications. Include `{{< include _chart_future.html >}}`.
9. The widget, with this block:

```html
<figure class="cash" id="cash">
<label>Money in the bank <input type="number" name="amount" value="10000" min="0" step="500"> €</label>
<label>Years <input type="range" name="years" min="1" max="10" value="10"> <span data-years>10</span></label>
<label>What you spend in a month, if you like <input type="number" name="spend" min="0" step="100"> €</label>
<p data-out aria-live="polite"></p>
<figcaption>An illustration from the model above, for an overnight account. It is not financial advice.</figcaption>
</figure>
<script src="cash.js"></script>
```

10. The ending: where cash costs a lot (large sums idle for decades), and calm otherwise. A link to the `money-in-the-bank` repository on GitHub, with the address the user gives.

- [ ] **Step 4: Check the text**

Run: `python3 ~/.claude/skills/write-human/scripts/check_human.py /Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io/posts/money-in-the-bank/index.qmd`
Expected: clean, or every hit checked and explained. The shape line should show long, flowing sentences, an average near 20 words.

- [ ] **Step 5: Count the minutes**

Count the words of the prose (without the header, code blocks and HTML) and set `minutes` to words ÷ 220, rounded, with a comment like the first post's: `# 1,850 words of text at 220 a minute`.

- [ ] **Step 6: Render and look**

Run: `cd /Users/a.jebari/Desktop/Study/MedAmineGBerry.github.io && uv run quarto render`
Expected: no errors. Then `uv run quarto preview`, open the post in the browser pane, and check: the sticker shows the verdict in the sleeve colour, the four charts appear, the widget answers when the amount changes, the browser console shows no failed assert, and the network list shows no request to another server. Check the page at phone width (375 pixels) too.

- [ ] **Step 7: Show the user the full text**

Send the user the post text and the widget sentences for review before publishing. Change every place a rejected line appears in one go.

- [ ] **Step 8: Commit and publish point (the user runs it)**

```bash
git add posts/money-in-the-bank/index.qmd
```

```bash
git commit -m "Post 2: how bad is it to leave money in the bank?"
```

```bash
git push
```

```bash
uv run quarto publish gh-pages --no-browser
```

---

### Task 9: README of the repository

**Files:**
- Create: `/Users/a.jebari/Desktop/Study/money-in-the-bank/README.md`

- [ ] **Step 1: Write it**

```markdown
# Money in the bank

How much buying power does money lose in a German bank account? This repository follows 10,000 € in a current account, an overnight account and a one year fixed deposit from the end of 2002 to the end of 2025, and fits a small Bayesian model to give a range for the next ten years. It belongs to the post "How bad is it to leave money in the bank?" on the blog Honestly Guessing.

## Data

The deposit rates are the Bundesbank's numbers for German households, as the ECB serves them (dataset MIR). The prices are the harmonised consumer price index for Germany (dataset ICP). The stock index is the NASDAQ Eurozone Total Return Index from FRED. The raw files are not in the repository. `scripts/download.py` fetches them again.

## Run it

1. `uv sync`
2. `uv run python scripts/download.py`
3. `uv run pytest`
4. `uv run python scripts/export_chart_data.py`, which writes the post's `chart_data.json` into the blog folder next to this one.

## The model

Each year's real rate r, the change in buying power of an overnight account in percent, is a long run average μ (mu), plus a share φ (phi) of last year's distance from μ, plus a random shock of typical size σ (sigma). The model is in `src/bank/model.py`, and the tests in `tests/test_model.py` check that it finds known values again in made up data.
```

- [ ] **Step 2: Check it**

Run: `python3 ~/.claude/skills/write-human/scripts/check_human.py /Users/a.jebari/Desktop/Study/money-in-the-bank/README.md`
Expected: clean.

- [ ] **Step 3: Commit point (the user runs it)**

```bash
cd /Users/a.jebari/Desktop/Study/money-in-the-bank
```

```bash
git add README.md
```

```bash
git commit -m "README"
```

The user then creates the GitHub repository `money-in-the-bank` and pushes, and gives Claude its address for the link in the post.
