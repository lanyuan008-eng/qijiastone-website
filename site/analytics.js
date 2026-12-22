/* Qijia Stone — GA4 interaction events (G-VZKY2QVG3R).
   One delegated binding for every page: WhatsApp clicks, enquiry form success,
   mailto clicks, tel clicks. Does not change layout or behaviour. */
(function () {
  'use strict';

  var WA_RE = /^https?:\/\/(?:wa\.me|api\.whatsapp\.com|web\.whatsapp\.com|whatsapp\.com)\//i;

  function baseParams() {
    return {
      page_path: window.location.pathname,
      language: document.documentElement.getAttribute('lang') || ''
    };
  }

  function track(name, extra) {
    if (typeof window.gtag !== 'function') return;
    var params = baseParams();
    if (extra) {
      for (var k in extra) {
        if (Object.prototype.hasOwnProperty.call(extra, k)) params[k] = extra[k];
      }
    }
    window.gtag('event', name, params);
  }

  function onClick(event) {
    var target = event.target;
    if (!target || typeof target.closest !== 'function') return;
    var link = target.closest('a[href]');
    if (!link) return;
    var href = link.getAttribute('href') || '';
    if (!href) return;
    if (WA_RE.test(href)) {
      track('whatsapp_click', { method: 'whatsapp' });
    } else if (/^mailto:/i.test(href)) {
      track('email_click', { method: 'email' });
    } else if (/^tel:/i.test(href)) {
      track('phone_click', { method: 'phone' });
    }
  }

  if (document.addEventListener) {
    document.addEventListener('click', onClick, true);
    document.addEventListener('auxclick', function (event) {
      if (event.button === 1) onClick(event);
    }, true);
  }

  /* Enquiry form: static HTML posts natively to Netlify Forms. The browser
     fires "submit" only after required-field validation passes, right before
     Netlify accepts the POST and redirects to its success page. */
  function isLeadForm(form) {
    if (!form || form.tagName !== 'FORM') return false;
    if (form.getAttribute('name') === 'project-enquiry') return true;
    if (form.hasAttribute('data-netlify')) return true;
    var marker = form.querySelector('input[name="form-name"]');
    return !!(marker && marker.value === 'project-enquiry');
  }

  function onSubmit(event) {
    var form = event.target;
    if (!isLeadForm(form)) return;
    var honeypot = form.querySelector('input[name="bot-field"]');
    if (honeypot && honeypot.value) return;
    var name = (form.querySelector('input[name="form-name"]') || {}).value ||
      form.getAttribute('name') || 'project-enquiry';
    track('generate_lead', {
      method: 'enquiry_form',
      form_name: name,
      transport_type: 'beacon'
    });
  }

  if (document.addEventListener) {
    document.addEventListener('submit', onSubmit, true);
  }
})();
