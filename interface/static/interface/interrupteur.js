// Interrupteur (interface/_interrupteur.html) : une case [data-interrupteur] montre les blocs de `data-montrer` quand
// elle est cochée et cache ceux de `data-cacher`. Avec `data-vider`, couper l'interrupteur vide les champs qu'il
// montrait (un commentaire, un problème qu'on retire). Sans JavaScript, tout reste visible.
(function () {
  function blocs(selecteur) { return selecteur ? document.querySelectorAll(selecteur) : []; }
  document.querySelectorAll('[data-interrupteur]').forEach(function (cb) {
    var montrer = blocs(cb.dataset.montrer), cacher = blocs(cb.dataset.cacher);
    function maj(premiere) {
      montrer.forEach(function (b) { b.hidden = !cb.checked; });
      cacher.forEach(function (b) { b.hidden = cb.checked; });
      if (!premiere && !cb.checked && cb.hasAttribute('data-vider')) {
        montrer.forEach(function (b) {
          b.querySelectorAll('input:not([type="checkbox"]), textarea').forEach(function (c) { c.value = ''; });
        });
      }
      if (!premiere && cb.checked && montrer[0]) {
        var champ = montrer[0].querySelector('input:not([type="hidden"]), textarea, select');
        if (champ && champ.offsetParent !== null) champ.focus();
      }
    }
    cb.addEventListener('change', function () { maj(false); });
    maj(true);
  });
})();
