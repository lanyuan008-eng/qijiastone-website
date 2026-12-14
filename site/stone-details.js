/* Tap-to-open stone details for the exported static shell.
   The exported HTML ships without the app bundle, so the component state that
   adds .is-open on phones never runs. This restores the original mobile
   behaviour (open / close the existing .variety-hover panel) and leaves the
   desktop hover design untouched. */
(function () {
  var MQ = window.matchMedia("(max-width: 540px)");
  var opened = null;

  /* The phone panel lists the stone copy but no photo, because the exported
     markup carries the picture on the card only. Reuse that same card image
     inside the panel: no new asset, no new claim. */
  function ensureImage(card) {
    var panel = card.querySelector(".variety-hover");
    var main = card.querySelector(".variety-main-trigger img");
    if (!panel || !main) return;
    if (panel.querySelector(".variety-detail-image")) return;

    var src = main.currentSrc || main.getAttribute("src") ||
      main.getAttribute("data-original-src");
    if (!src) return;

    var img = document.createElement("img");
    img.className = "variety-detail-image";
    img.setAttribute("decoding", "async");
    img.setAttribute("width", "1600");
    img.setAttribute("height", "1600");
    if (main.alt) img.alt = main.alt;

    var srcset = main.getAttribute("srcset");
    if (srcset) {
      img.setAttribute("srcset", srcset);
      img.setAttribute("sizes", "(max-width: 540px) 92vw, 40vw");
    }
    var original = main.getAttribute("data-original-src");
    if (original) img.setAttribute("data-original-src", original);
    img.src = src;

    var heading = panel.querySelector(".variety-hover__heading");
    if (heading && heading.nextSibling) panel.insertBefore(img, heading.nextSibling);
    else panel.insertBefore(img, panel.firstChild);
  }

  function close(card, restoreFocus) {
    if (!card || !card.classList.contains("is-open")) return;
    card.classList.remove("is-open");
    var trigger = card.querySelector(".variety-main-trigger");
    if (trigger) {
      trigger.setAttribute("aria-expanded", "false");
      if (restoreFocus) trigger.focus({ preventScroll: true });
    }
    if (opened === card) opened = null;
  }

  function open(card) {
    if (!MQ.matches || opened === card) return;
    var panel = card.querySelector(".variety-hover");
    var trigger = card.querySelector(".variety-main-trigger");
    if (!panel || !trigger) return;
    if (opened) close(opened, false);

    if (!panel.querySelector(".mobile-stone-close")) {
      var backdrop = card.querySelector(".mobile-stone-backdrop");
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "mobile-stone-close";
      btn.textContent = "\u00d7";
      btn.setAttribute(
        "aria-label",
        (backdrop && backdrop.getAttribute("aria-label")) || "Close stone details"
      );
      panel.appendChild(btn);
    }

    card.classList.add("is-open");
    trigger.setAttribute("aria-expanded", "true");
    opened = card;
    ensureImage(card);
  }

  document.addEventListener("click", function (e) {
    var dismiss = e.target.closest(".mobile-stone-close, .mobile-stone-backdrop");
    if (dismiss) {
      e.preventDefault();
      close(dismiss.closest(".variety-card"), true);
      return;
    }
    if (!MQ.matches) return;
    if (e.target.closest("a, button")) {
      var trigger = e.target.closest(".variety-main-trigger");
      if (!trigger) return;
    }
    var card = e.target.closest(".variety-card");
    if (card) open(card);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && opened) close(opened, true);
  });

  function onChange() {
    if (!MQ.matches && opened) close(opened, false);
  }
  if (MQ.addEventListener) MQ.addEventListener("change", onChange);
  else if (MQ.addListener) MQ.addListener(onChange);
})();
