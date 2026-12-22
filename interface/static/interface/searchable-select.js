/* Liste déroulante avec barre de recherche intégrée.
 *
 * Usage : <select class="js-searchable" data-search-placeholder="Rechercher…">.
 * Sélection multiple : <select multiple class="js-searchable" data-placeholder="Tous"> ; un clic coche ou décoche, la liste
 * reste ouverte, le bouton résume le choix (« Tous » quand rien n'est coché).
 * Le <select> d'origine reste la source de vérité (soumission de formulaire, évènement
 * `change`) ; on ne fait que l'habiller. Si ses <option> changent (AJAX), la liste se
 * reconstruit seule. Recherche insensible à la casse et aux accents ; on reste sur la page.
 */
(function () {
  var CSS = '.ss-wrap{position:relative;width:100%}' +
    '.ss-btn{width:100%;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:.5rem;' +
    'padding:.25rem .6rem;min-height:2rem;font-size:.875rem;background:#fff;border:1px solid #cbd5e1;border-radius:.5rem;cursor:pointer}' +
    '.ss-btn span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
    '.ss-btn:after{content:"\\25BE";color:#94a3b8;flex-shrink:0}' +
    '.ss-btn[disabled]{background:#f1f5f9;cursor:not-allowed;color:#94a3b8}' +
    '.ss-panel{position:absolute;z-index:60;left:0;right:0;top:calc(100% + 2px);background:#fff;border:1px solid #cbd5e1;' +
    'border-radius:.5rem;box-shadow:0 8px 24px rgba(15,23,42,.15);padding:.4rem}' +
    '.ss-panel[hidden]{display:none}' +
    '.ss-input{width:100%;padding:.3rem .5rem;font-size:.875rem;border:1px solid #cbd5e1;border-radius:.375rem;margin-bottom:.3rem}' +
    '.ss-list{list-style:none;margin:0;padding:0;max-height:15rem;overflow-y:auto}' +
    '.ss-list li{padding:.3rem .5rem;font-size:.875rem;border-radius:.375rem;cursor:pointer}' +
    '.ss-list li:hover,.ss-list li.ss-active{background:#e0e7ff}' +
    '.ss-list li.ss-sel{font-weight:600}' +
    '.ss-list li.ss-sel:before{content:"\\2713\\00a0";color:#4f46e5}' +
    '.ss-empty{padding:.4rem .5rem;color:#94a3b8;font-size:.8rem}';
  var style = document.createElement('style');
  style.textContent = CSS;
  document.head.appendChild(style);

  function norm(s) {
    return (s || '').toString().normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }

  function enhance(select) {
    if (select._ss) { select._ss.rebuild(); return; }
    var wrap = document.createElement('div');
    wrap.className = 'ss-wrap';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ss-btn';
    var label = document.createElement('span');
    btn.appendChild(label);
    var panel = document.createElement('div');
    panel.className = 'ss-panel';
    panel.hidden = true;
    var input = document.createElement('input');
    input.type = 'search';
    input.className = 'ss-input';
    input.autocomplete = 'off';
    input.placeholder = select.getAttribute('data-search-placeholder') || 'Rechercher…';
    var list = document.createElement('ul');
    list.className = 'ss-list';
    panel.appendChild(input);
    panel.appendChild(list);
    wrap.appendChild(btn);
    wrap.appendChild(panel);
    select.style.display = 'none';
    select.parentNode.insertBefore(wrap, select.nextSibling);

    function visibles() { return Array.prototype.slice.call(list.querySelectorAll('li[data-i]:not([hidden])')); }

    function filtrer() {
      var q = norm(input.value), n = 0;
      Array.prototype.forEach.call(list.querySelectorAll('li[data-i]'), function (li) {
        var ok = !q || norm(li.textContent).indexOf(q) !== -1;
        li.hidden = !ok;
        li.classList.remove('ss-active');
        if (ok) n++;
      });
      var vide = list.querySelector('.ss-empty');
      if (!n && !vide) {
        var e = document.createElement('li');
        e.className = 'ss-empty';
        e.textContent = 'Aucun résultat';
        list.appendChild(e);
      } else if (n && vide) { vide.remove(); }
    }

    function choisir(i) {
      if (select.multiple) {
        select.options[i].selected = !select.options[i].selected;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        maj();
        return;                                   // la liste reste ouverte : on peut cocher plusieurs choix
      }
      select.selectedIndex = i;
      select.dispatchEvent(new Event('change', { bubbles: true }));
      fermer();
      maj();
    }

    function maj() {
      if (select.multiple) {
        var choisies = Array.prototype.filter.call(select.options, function (o) { return o.selected; });
        label.textContent = !choisies.length ? (select.getAttribute('data-placeholder') || 'Tous')
          : choisies.length <= 2 ? choisies.map(function (o) { return o.text; }).join(', ')
          : choisies.length + ' sélectionnés';
        Array.prototype.forEach.call(list.querySelectorAll('li[data-i]'), function (li) {
          li.classList.toggle('ss-sel', select.options[li.getAttribute('data-i')].selected);
        });
      } else {
        var o = select.options[select.selectedIndex];
        label.textContent = o ? o.text : '';
      }
      btn.disabled = select.disabled;
    }

    function rebuild() {
      list.innerHTML = '';
      Array.prototype.forEach.call(select.options, function (o, i) {
        var li = document.createElement('li');
        li.setAttribute('data-i', i);
        li.textContent = o.text;
        if (select.multiple ? o.selected : i === select.selectedIndex) li.className = 'ss-sel';
        li.addEventListener('mousedown', function (ev) { ev.preventDefault(); choisir(i); });
        list.appendChild(li);
      });
      filtrer();
      maj();
    }

    function ouvrir() {
      if (select.disabled) return;
      panel.hidden = false;
      input.value = '';
      filtrer();
      input.focus();
    }
    function fermer() { panel.hidden = true; }

    btn.addEventListener('click', function () { panel.hidden ? ouvrir() : fermer(); });
    input.addEventListener('input', filtrer);
    input.addEventListener('keydown', function (ev) {
      var v = visibles(), a = list.querySelector('li.ss-active'), k = v.indexOf(a);
      if (ev.key === 'Escape') { fermer(); btn.focus(); }
      else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
        ev.preventDefault();
        if (a) a.classList.remove('ss-active');
        k = ev.key === 'ArrowDown' ? Math.min(k + 1, v.length - 1) : Math.max(k - 1, 0);
        if (v[k]) { v[k].classList.add('ss-active'); v[k].scrollIntoView({ block: 'nearest' }); }
      } else if (ev.key === 'Enter') {
        ev.preventDefault();      // ne pas soumettre le formulaire : on reste sur la page
        var cible = a || v[0];
        if (cible) choisir(parseInt(cible.getAttribute('data-i'), 10));
      }
    });
    document.addEventListener('click', function (ev) { if (!wrap.contains(ev.target)) fermer(); });
    new MutationObserver(rebuild).observe(select, { childList: true, attributes: true, attributeFilter: ['disabled'] });
    if (select.form) select.form.addEventListener('reset', function () { setTimeout(rebuild, 0); });

    select._ss = { rebuild: rebuild };
    rebuild();
  }

  function init() {
    Array.prototype.forEach.call(document.querySelectorAll('select.js-searchable'), enhance);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.initSearchableSelects = init;
})();
