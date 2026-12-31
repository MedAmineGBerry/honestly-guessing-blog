// What your cash costs you: the loss of buying power in the average account over 1 to 10 years.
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
      let text = `After ${n} ${n === 1 ? "year" : "years"}, ${euro(money)} in the average account buys about ${change(all.mid)} than today. ` +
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
