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
ACCOUNTS = [("current", "current account"), ("overnight", "average account"), ("fixed", "fixed deposit")]
PARTS = [("food", "food"), ("energy", "energy"), ("rent", "rent")]
LUMPS = sorted(row["year"] for row in sorted(DATA["years"], key=lambda row: row["real"])[:3])  # the three worst years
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


def lines_chart(series, lo, hi, step, ref, ref_label, label_below=False):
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
    # The reference label sits at the right end, where the lines have moved away from it.
    parts.append(f'<text class="quiet" x="{right - 6}" y="{y(ref) + (16 if label_below else -6):.1f}" text-anchor="end">{ref_label}</text>')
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
    parts.append(f'<text x="{left + width * (i + 1) + 2:.1f}" y="{y(worst["real"]) + 4:.1f}">{pct(worst["real"])}</text>')
    figure("years", 560, base + 34,
           f"One bar per year from 2003 to 2025 for the change in buying power of the average account. The lowest is {pct(worst['real'])} in {worst['year']}.",
           parts,
           f"How much buying power the average account gained or lost each year, from December to December. {LUMPS[0]}, {LUMPS[1]} and {LUMPS[2]} are in colour.")


def prices():
    p = DATA["prices"]
    lo = math.floor(min(min(v) for v in p.values()) / 25) * 25
    hi = math.ceil(max(max(v) for v in p.values()) / 25) * 25
    step = 50 if hi - lo > 150 else 25
    series = [(key, name, f"c{n}", p[key]) for n, (key, name) in enumerate(PARTS, start=1)]
    parts, x, y, base = lines_chart(series, lo, hi, step, 100, "prices at the end of 2002", label_below=True)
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
           f"What 10,000 € in the average account buys over the next ten years, in today's prices. The line is the middle, the band holds 9 in 10 simulated futures.")


if __name__ == "__main__":
    accounts()
    years()
    prices()
    future()
    # The check: the widget's test case is still the ten year middle of the main prior.
    check, ten = DATA["check"], DATA["future"]["main"][9]
    assert abs(check["loss_mid"] - 10_000 * (1 - ten["mid"])) < 0.01, check
    # The numbers the post states in its text are the ones in the data file.
    facts, future_rows = DATA["facts"], DATA["future"]
    assert LUMPS == [2021, 2022, 2023] and 48 < facts["share_2021_to_2023_annual_averages"] < facts["share_2021_to_2023"] < 54, facts
    assert facts["per_year"] == {"current": -2.07, "overnight": -1.47, "fixed": -0.68} and facts["per_year_until_2020"] == -0.68, facts
    assert [round(DATA["real"][key][-1], -2) for key, _ in ACCOUNTS] == [6200, 7100, 8500], DATA["real"]
    assert round(DATA["stocks_real"], -3) == 37000 and (facts["stocks"]["fall"], facts["stocks"]["peak"], facts["stocks"]["low"], facts["stocks"]["back"]) == (-57.3, "2007-05", "2009-02", "2015-03"), facts
    assert (round(facts["average_account_until"]["national_cpi"], -2), round(facts["average_account_until"]["harmonised"], -2)) == (7500, 7200), facts
    middles = [10_000 * rows[9]["mid"] for rows in future_rows.values()]
    assert round(min(middles), -2) == 8600 and round(max(middles), -2) == 9000, middles
    assert [round(10_000 * ten[key], -2) for key in ("low", "mid", "high")] == [6600, 8700, 11600], ten
    assert [round(10_000 * future_rows["heavy_tails"][9][key], -2) for key in ("low", "high")] == [7400, 10800], future_rows["heavy_tails"][9]
    assert facts["futures_with_a_gain"] < 20, facts
    print("wrote 4 charts")
