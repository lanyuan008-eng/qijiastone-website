/* Qijia Stone — static photo journal carousel
   Re-implements the original React AboutGallery without React,
   so the 24 company photos keep looping on the static build. */
(function () {
  'use strict';

  var PHOTOS = [
    ['厂区航拍', 'FACILITY AERIAL'],
    ['厂区与荒料场', 'BLOCK YARD'],
    ['厂区场院', 'STONE YARD'],
    ['厂区外景', 'FACILITY'],
    ['生产基地', 'PRODUCTION BASE'],
    ['厂区入口', 'ENTRANCE'],
    ['柒佳石材', 'QIJIA STONE'],
    ['加工车间', 'WORKSHOP'],
    ['车间实景', 'FABRICATION'],
    ['生产现场', 'PRODUCTION'],
    ['板材加工', 'SLAB WORK'],
    ['加工流程', 'PROCESS'],
    ['车间设备', 'EQUIPMENT'],
    ['生产车间', 'WORKSHOP'],
    ['石材加工', 'STONEWORK'],
    ['加工现场', 'FABRICATION'],
    ['车间作业', 'WORK IN PROGRESS'],
    ['切割设备', 'CUTTING'],
    ['切割加工', 'SAWING'],
    ['设备作业', 'MACHINING'],
    ['尺寸检验', 'INSPECTION'],
    ['包装装柜', 'CONTAINER LOADING'],
    ['成品包装', 'PACKING'],
    ['出口运输', 'EXPORT DISPATCH']
  ];

  var TOTAL = PHOTOS.length;              // 24
  var SLOTS = [-2, -1, 0, 1, 2];          // matches original render
  var INTERVAL = 3200;

  function isZh() {
    var lang = (document.documentElement.getAttribute('lang') || '').toLowerCase();
    return lang.indexOf('zh') === 0 || /^\/zh(\/|$)/.test(location.pathname);
  }

  function pad(n) { return String(n).padStart(2, '0'); }

  function imgSrc(i, width) {
    return '/about-gallery/thumbs/photo-' + pad(i + 1) + '-' + width + '.webp';
  }

  function buildItem(offset) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'photo-journal__item';
    btn.style.setProperty('--slot', String(offset));

    var img = document.createElement('img');
    img.decoding = 'async';
    img.draggable = false;
    img.className = 'photo-journal__img';
    img.setAttribute('sizes', '(max-width: 540px) 82vw, (max-width: 900px) 74vw, 54vw');
    btn.appendChild(img);

    var cap = document.createElement('span');
    cap.className = 'photo-journal__caption';
    btn.appendChild(cap);

    return btn;
  }

  function initRail(rail) {
    var zh = isZh();
    var current = 0;
    var paused = false;
    var inView = true;
    var dragStart = null;
    var dragged = false;
    var timer = null;

    // drop the image-less placeholder buttons left by the static export
    while (rail.firstChild) rail.removeChild(rail.firstChild);

    var items = SLOTS.map(function (offset) {
      var el = buildItem(offset);
      rail.appendChild(el);
      return el;
    });

    var counter = null;
    var section = rail.closest('.photo-journal');
    if (section) {
      var controls = section.querySelector('.photo-journal__controls');
      if (controls) counter = controls.querySelector('span');
    }

    function render() {
      items.forEach(function (el, k) {
        var offset = SLOTS[k];
        var index = ((current + offset) % TOTAL + TOTAL) % TOTAL;
        var label = PHOTOS[index][zh ? 0 : 1];
        var num = pad(index + 1);

        el.style.setProperty('--slot', String(offset));
        el.className = 'photo-journal__item' +
          (offset === 0 ? ' is-active' : Math.abs(offset) === 1 ? ' is-near' : '') +
          (offset === -1 ? ' is-before' : offset === 1 ? ' is-after' : '');

        if (offset === 0) {
          el.setAttribute('aria-current', 'true');
        } else {
          el.removeAttribute('aria-current');
        }
        el.setAttribute('aria-label', (zh ? '查看' : 'View ') + label);

        var img = el.querySelector('img');
        var next = imgSrc(index, 1280);
        var srcset = imgSrc(index, 640) + ' 640w, ' + next + ' 1280w';

        function apply() {
          img.src = next;
          img.srcset = srcset;
          img.alt = label;
          // the rail keeps every frame in play, so none of them may flash
          img.loading = 'eager';
        }

        if (!img.getAttribute('src')) {
          apply();
        } else if (img.getAttribute('src') !== next) {
          // Decode the incoming frame off-DOM first: swapping src on the
          // visible <img> paints a blank square until the new file decodes,
          // which is what a phone sees on every autoplay step.
          var pre = new Image();
          pre.srcset = srcset;
          pre.src = next;
          var done = false;
          var finish = function () {
            if (done) return;
            done = true;
            apply();
          };
          if (pre.decode) pre.decode().then(finish, finish);
          else finish();
          setTimeout(finish, 1200);
        }

        var cap = el.querySelector('.photo-journal__caption');
        if (cap.textContent !== num + label) {
          cap.innerHTML = '<span>' + num + '</span>' + label;
        }
      });

      if (counter) {
        counter.textContent = pad(current + 1) + ' / ' + TOTAL + ' ' + (zh ? '张实景照片' : 'PHOTOGRAPHS');
      }
    }

    function step(delta) {
      if (!delta) return;
      current = ((current + delta) % TOTAL + TOTAL) % TOTAL;
      render();
    }

    function restart() {
      if (timer) { clearInterval(timer); timer = null; }
      if (paused || !inView) return;
      timer = setInterval(function () { step(1); }, INTERVAL);
    }

    items.forEach(function (el, k) {
      el.addEventListener('click', function (e) {
        if (dragged) { dragged = false; return; }
        step(SLOTS[k] || 1);
      });
      el.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
          e.preventDefault();
          e.stopPropagation();
          step(e.key === 'ArrowLeft' ? -1 : 1);
        }
      });
    });

    rail.addEventListener('mouseenter', function () { paused = true; restart(); });
    rail.addEventListener('mouseleave', function () { paused = false; dragStart = null; restart(); });
    rail.addEventListener('focusin', function () { paused = true; restart(); });
    rail.addEventListener('focusout', function (e) {
      if (!rail.contains(e.relatedTarget)) { paused = false; restart(); }
    });

    rail.addEventListener('pointerdown', function (e) {
      if (e.isPrimary && e.button === 0) {
        dragStart = { x: e.clientX, y: e.clientY };
        dragged = false;
      }
    });
    rail.addEventListener('pointerup', function (e) {
      if (!dragStart) return;
      var dx = e.clientX - dragStart.x;
      var dy = e.clientY - dragStart.y;
      dragStart = null;
      if (Math.abs(dx) >= 45 && Math.abs(dx) > Math.abs(dy)) {
        dragged = true;
        step(dx < 0 ? 1 : -1);
      }
    });
    rail.addEventListener('pointercancel', function () { dragStart = null; });

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        inView = entries[0].isIntersecting;
        restart();
      }, { threshold: 0.08 }).observe(rail);
    }

    // preload the two neighbours so the loop never flashes
    [0, 1, TOTAL - 1].forEach(function (i) {
      var im = new Image();
      im.src = imgSrc(i, 1280);
    });

    render();
    restart();
  }

  function boot() {
    var rails = document.querySelectorAll('.photo-journal__rail');
    for (var i = 0; i < rails.length; i++) {
      if (!rails[i].dataset.qjReady) {
        rails[i].dataset.qjReady = '1';
        initRail(rails[i]);
      }
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
