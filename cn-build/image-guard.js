/* Static image guard for the exported shell.
   The export carries no app bundle, so a transient image request failure
   leaves a blank area forever: the browser marks the <img> broken and never
   retries. This keeps native lazy loading, starts loading images a bit
   earlier, and retries a failed or stalled photo once on the optimized URL,
   then falls back to the original file named in data-original-src. */
(function () {
  var MARGIN = 1600;
  var retries = new WeakMap();

  function near(img) {
    var r = img.getBoundingClientRect();
    return r.width > 0 && r.bottom > -MARGIN && r.top < window.innerHeight + MARGIN;
  }

  function upgrade(img) {
    if (img.loading === "lazy") img.loading = "eager";
  }

  function retry(img) {
    var n = retries.get(img) || 0;
    if (n >= 2) return;
    retries.set(img, n + 1);
    var original = img.getAttribute("data-original-src");
    if (n === 1 && original) {
      img.removeAttribute("srcset");
      img.removeAttribute("sizes");
      img.src = original;
      return;
    }
    var src = img.getAttribute("src") || img.currentSrc;
    if (!src) return;
    img.removeAttribute("srcset");
    img.removeAttribute("sizes");
    img.src = src.split("?")[0] + "?qjretry=" + (n + 1) + "-" + Date.now();
  }

  function pass() {
    var imgs = document.images;
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      if (img.complete && img.naturalWidth > 0) continue;
      if (near(img)) upgrade(img);
    }
  }

  // These are the pictures a buyer reads before deciding to scroll further:
  // start them with the document instead of waiting for the lazy heuristic.
  function priority() {
    var list = document.querySelectorAll(
      ".home-product-card img, .product-showcase__item img, .footer-logo, .photo-journal__img"
    );
    for (var i = 0; i < list.length; i++) upgrade(list[i]);
  }

  var queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    var run = function () { queued = false; pass(); };
    if (window.requestAnimationFrame) requestAnimationFrame(run);
    else setTimeout(run, 16);
  }

  document.addEventListener("error", function (e) {
    var img = e.target;
    if (!img || img.tagName !== "IMG") return;
    setTimeout(function () { retry(img); }, 400);
  }, true);

  document.addEventListener("load", function (e) {
    var img = e.target;
    if (img && img.tagName === "IMG") retries.delete(img);
  }, true);

  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule, { passive: true });
  window.addEventListener("load", function () {
    pass();
    setTimeout(function () {
      var imgs = document.images;
      for (var i = 0; i < imgs.length; i++) {
        var img = imgs[i];
        if (!img.complete && near(img)) retry(img);
      }
    }, 12000);
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { priority(); pass(); });
  } else {
    priority();
    pass();
  }
})();
