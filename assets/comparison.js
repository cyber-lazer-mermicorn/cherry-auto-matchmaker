// Keep asking prices in integer cents. These are listing comparisons, not appraisals.
(function () {
  "use strict";
  const form = document.getElementById("compare-form");
  const result = document.getElementById("comparison");
  const validation = document.getElementById("validation");
  const formatUSD = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"});
  const dollars = cents => formatUSD.format(cents / 100);

  function cents(raw) {
    const match = /^\$?((?:\d{1,3}(?:,\d{3})+)|\d{1,9})(?:\.(\d{1,2}))?$/.exec(raw.trim());
    if (!match) return null;
    const whole = Number(match[1].replace(/,/g, ""));
    if (whole > 999999999) return null;
    const value = whole * 100 + Number((match[2] || "").padEnd(2, "0"));
    return value > 0 ? value : null;
  }

  function clear() {
    result.hidden = true;
    validation.textContent = "";
    form.elements.asking.removeAttribute("aria-invalid");
    form.elements.comparables.removeAttribute("aria-invalid");
  }

  function reject(field, reason) {
    field.setAttribute("aria-invalid", "true");
    validation.textContent = reason;
    field.focus();
  }

  form.addEventListener("input", clear);
  form.addEventListener("reset", clear);
  form.addEventListener("submit", event => {
    event.preventDefault();
    clear();
    const asking = cents(form.elements.asking.value);
    if (asking === null) return reject(form.elements.asking, "Enter a positive asking price in US dollars, with at most two decimal places.");
    const lines = form.elements.comparables.value.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
    if (lines.length < 3 || lines.length > 20) return reject(form.elements.comparables, "Enter 3–20 comparable prices, one per line.");
    const prices = lines.map(cents);
    const bad = prices.indexOf(null);
    if (bad >= 0) return reject(form.elements.comparables, "Comparable " + (bad + 1) + " is not a valid positive dollar price.");
    prices.sort((a, b) => a - b);
    const mid = Math.floor(prices.length / 2);
    const median = prices.length % 2 ? prices[mid] : Math.floor((prices[mid - 1] + prices[mid] + 1) / 2);
    const difference = asking - median;
    const set = (name, value) => { result.querySelector('[data-value="' + name + '"]').textContent = value; };
    set("difference", difference === 0 ? "At median" : dollars(Math.abs(difference)) + (difference > 0 ? " above" : " below"));
    set("median", dollars(median));
    set("range", dollars(prices[0]) + " – " + dollars(prices[prices.length - 1]));
    set("count", String(prices.length));
    result.hidden = false;
    result.focus();
  });
})();
