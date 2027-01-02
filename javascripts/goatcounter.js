/*
 * GoatCounter analytics (https://www.goatcounter.com), in addition to
 * Google Analytics.
 *
 * Equivalent to the snippet
 *   <script data-goatcounter="https://bartolialberto.goatcounter.com/count"
 *           async src="//gc.zgo.at/count.js"></script>
 * which cannot be used as is, because mkdocs.yml's extra_javascript cannot set
 * the data-goatcounter attribute. The endpoint is passed through
 * window.goatcounter instead.
 *
 * Material's navigation.instant swaps pages without a full reload, so
 * GoatCounter's automatic count on load would miss them: the automatic count
 * is disabled (no_onload) and a page view is counted on every emission of
 * Material's document$ (first load and every instant navigation).
 * The path is passed explicitly, because count.js would otherwise prefer the
 * <link rel="canonical"> of the first page loaded.
 * GoatCounter sets no cookies; it ignores visits from localhost.
 */
(function () {
  window.goatcounter = window.goatcounter || {};
  window.goatcounter.endpoint = "https://bartolialberto.goatcounter.com/count";
  window.goatcounter.no_onload = true;

  function countPage() {
    if (window.goatcounter && typeof window.goatcounter.count === "function") {
      window.goatcounter.count({ path: location.pathname + location.search });
    }
  }

  var script = document.createElement("script");
  script.async = true;
  script.src = "https://gc.zgo.at/count.js";
  script.onload = function () {
    if (typeof document$ !== "undefined") {
      document$.subscribe(countPage);
    } else {
      countPage();
    }
  };
  document.head.appendChild(script);
})();
