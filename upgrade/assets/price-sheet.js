/* "Full price sheet" dialog: collects a work email and a business name, and hands the form to the
   site's own form delivery. Opens from any [data-price-sheet] link, and once by itself after a
   visitor shows real interest (15 s on the page, 45% scrolled, or heading for the tab bar).
   Closing it keeps it away for 7 days; sending it, for a year. Same file on Crown and AR Unlimited:
   only the CFG block differs. */
(function () {
  'use strict';
  var CFG = {
    "brand": "crown",
    "whatsapp": "17135975320",
    "logo": "/wp-content/uploads/2026/01/icn_crown_logo.svg",
    "logoW": 44,
    "logoH": 40,
    "honeypot": "_honey",
    "btnTextClass": "elementor-button-text",
    "formAttrs": "name=\"price-sheet\"",
    "msg": "",
    "menuOpen": ".mega-menu-open, .elementor-menu-toggle[aria-expanded=\"true\"]",
    "text": {
      "en": {
        "close": "Close",
        "title": "Get the full price sheet",
        "email": "Work email",
        "business": "Business name",
        "samples": "Send me free samples too",
        "button": "Email Me the Price Sheet",
        "preparedFor": "Prepared for",
        "yourBusiness": "your business",
        "sheet": "Price Sheet",
        "item": "Item",
        "pack": "Case pack",
        "doneTitle": "Your price sheet is on its way",
        "done": "Our Houston sales team will email it to {email}, for {biz}.",
        "wa": "Message Us on WhatsApp",
        "back": "Keep Browsing",
        "waText": "Hi Crown, this is {biz}. I just asked for the full price sheet. I'm looking for: ",
        "cols": [
          "Pick-up",
          "6 pallets",
          "12 pallets"
        ],
        "rows": [
          [
            "Plastic",
            [
              [
                "16oz PET cups",
                "1,000"
              ],
              [
                "2oz portion cups",
                "2,500"
              ]
            ]
          ],
          [
            "Paper",
            [
              [
                "Tall fold napkins",
                "10,000"
              ],
              [
                "2-ply dinner napkins",
                "3,000"
              ]
            ]
          ],
          [
            "Aluminum",
            [
              [
                "Full size deep pans",
                "50"
              ],
              [
                "Half size deep pans",
                "100"
              ]
            ]
          ],
          [
            "Molded fiber",
            [
              [
                "9 × 9 hinged, 3 comp.",
                "200"
              ],
              [
                "School trays",
                "500"
              ]
            ]
          ]
        ],
        "lead": "Pick-up, 6-pallet and 12-pallet pricing on 150+ products. Tell us where to send it.",
        "fine": "Sent to our Houston sales team. <a href=\"/privacy-policy/\">Privacy policy</a>"
      }
    }
  };
  var ES = /^es/i.test(document.documentElement.lang || '');
  var T = CFG.text[ES && CFG.text.es ? 'es' : 'en'];
  var KEY = 'price-sheet-until', DAY = 864e5;
  var QUIET = /^\/(get-your-quote|request-samples|contact-us|credit-application|catalog|price-check|privacy-policy|terms-conditions|accessibility-statement|do-not-sell-my-personal-information|es\/cotizacion)(\/|$)/;
  if (!window.HTMLDialogElement) return;           // very old browsers: the links go to the quote page

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function sleepUntil(ms) { try { localStorage.setItem(KEY, String(Date.now() + ms)); } catch (e) { /* private mode */ } }
  function sleeping() { try { return +localStorage.getItem(KEY) > Date.now(); } catch (e) { return false; } }

  var cols = T.cols.length;
  var rows = T.rows.map(function (g) {
    return '<tbody><tr class="ps-grp"><th colspan="' + (cols + 2) + '">' + esc(g[0]) + '</th></tr>' + g[1].map(function (r) {
      return '<tr><td>' + esc(r[0]) + '</td><td class="ps-n">' + esc(r[1]) + '</td>' + new Array(cols + 1).join('<td class="ps-p"><i></i></td>') + '</tr>';
    }).join('') + '</tbody>';
  }).join('');

  var d = document.createElement('dialog');
  d.className = 'ps ps--' + CFG.brand;
  d.setAttribute('aria-labelledby', 'ps-title');
  d.innerHTML =
    '<div class="ps-in">' +
      '<div class="ps-art" aria-hidden="true"><div class="ps-sheet">' +
        '<div class="ps-head"><img src="' + CFG.logo + '" alt="" width="' + CFG.logoW + '" height="' + CFG.logoH + '"><span>' + esc(T.sheet) + '</span></div>' +
        '<p class="ps-for"><span>' + esc(T.preparedFor) + '</span><b data-ps-name>' + esc(T.yourBusiness) + '</b></p>' +
        '<table><thead><tr><th>' + esc(T.item) + '</th><th class="ps-n">' + esc(T.pack) + '</th>' + T.cols.map(function (c) { return '<th class="ps-p">' + esc(c) + '</th>'; }).join('') + '</tr></thead>' + rows + '</table>' +
      '</div></div>' +
      '<div class="ps-body">' +
        '<button type="button" class="ps-x" aria-label="' + esc(T.close) + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' +
        '<div class="ps-ask"><h2 id="ps-title" tabindex="-1">' + esc(T.title) + '</h2><p class="ps-lead">' + esc(T.lead) + '</p>' +
          '<form class="ps-form" ' + CFG.formAttrs + ' novalidate>' +
            '<div class="ps-f"><label for="ps-email">' + esc(T.email) + '</label><input id="ps-email" name="email" type="email" inputmode="email" autocomplete="email" autocapitalize="off" spellcheck="false" data-label="Email" required></div>' +
            '<div class="ps-f"><label for="ps-biz">' + esc(T.business) + '</label><input id="ps-biz" name="company" type="text" autocomplete="organization" maxlength="120" data-label="Company" required></div>' +
            '<div class="ps-c"><input id="ps-samples" name="samples" type="checkbox" value="Yes, wants free samples too" data-label="Free samples"><label for="ps-samples">' + esc(T.samples) + '</label></div>' +
            '<input type="text" name="' + CFG.honeypot + '" class="ps-hp" tabindex="-1" autocomplete="off" aria-hidden="true">' +
            '<button type="submit" class="ps-go"><span class="' + CFG.btnTextClass + '">' + esc(T.button) + '</span></button>' +
            CFG.msg +
          '</form>' +
          '<p class="ps-fine">' + T.fine + '</p></div>' +
        '<div class="ps-done" hidden><svg class="ps-ok" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>' +
          '<h2 tabindex="-1">' + esc(T.doneTitle) + '</h2><p class="ps-lead" data-ps-done></p>' +
          '<a class="ps-go ps-go--wa" target="_blank" rel="noopener" data-ps-wa>' + esc(T.wa) + '</a>' +
          '<button type="button" class="ps-later" data-ps-close>' + esc(T.back) + '</button></div>' +
      '</div>' +
    '</div>';
  document.body.appendChild(d);

  var q = function (s) { return d.querySelector(s); };
  var form = q('form'), email = q('#ps-email'), biz = q('#ps-biz'), nameOut = q('[data-ps-name]');
  var sent = null, shown = false;

  biz.addEventListener('input', function () {
    var v = biz.value.trim();
    nameOut.textContent = v || T.yourBusiness;
    nameOut.classList.toggle('is-set', !!v);
  });
  // the site's own handler clears the form once it is delivered, so keep the values for the thank-you
  form.addEventListener('input', function () { sent = { email: email.value.trim(), biz: biz.value.trim() }; });
  form.addEventListener('lead:sent', function () {
    var v = sent || { email: '', biz: '' };
    q('[data-ps-done]').textContent = T.done.replace('{email}', v.email).replace('{biz}', v.biz);
    q('[data-ps-wa]').href = 'https://wa.me/' + CFG.whatsapp + '?text=' + encodeURIComponent(T.waText.replace('{biz}', v.biz));
    nameOut.textContent = v.biz || T.yourBusiness;
    q('.ps-ask').hidden = true; q('.ps-done').hidden = false;
    q('.ps-done h2').focus();
    sleepUntil(365 * DAY);
  });

  function open(byHand) {
    if (d.open) return;
    shown = true;
    q('.ps-ask').hidden = false; q('.ps-done').hidden = true;
    d.showModal();
    document.documentElement.classList.add('ps-lock');
    // by hand on a computer: straight to the first field. Otherwise the heading, so no keyboard pops up.
    (byHand && window.matchMedia('(hover: hover) and (pointer: fine)').matches ? email : q('#ps-title')).focus({ preventScroll: true });
  }
  d.addEventListener('close', function () {
    document.documentElement.classList.remove('ps-lock');
    if (q('.ps-done').hidden && !sleeping()) sleepUntil(7 * DAY);
  });
  d.addEventListener('click', function (e) {
    if (e.target === d || e.target.closest('.ps-x, [data-ps-close]')) d.close();
  });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('[data-price-sheet]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); open(true);
  });

  /* ---------- opens once by itself ---------- */
  if (QUIET.test(location.pathname) || sleeping()) return;
  function busy() {
    var a = document.activeElement;
    return document.hidden || (a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) || document.querySelector('dialog[open], ' + CFG.menuOpen);
  }
  function auto() {
    if (shown || sleeping()) return stop();
    if (busy()) { clearTimeout(timer); timer = setTimeout(auto, 5000); return; }
    stop(); open(false);
  }
  function onScroll() {
    var h = document.documentElement.scrollHeight - window.innerHeight;
    if (h > 600 && window.scrollY / h > 0.45) auto();
  }
  function onLeave(e) { if (!e.relatedTarget && e.clientY <= 0) auto(); }
  function stop() { clearTimeout(timer); window.removeEventListener('scroll', onScroll); document.removeEventListener('mouseout', onLeave); }
  var timer = setTimeout(auto, 15000);
  window.addEventListener('scroll', onScroll, { passive: true });
  document.addEventListener('mouseout', onLeave);
})();
