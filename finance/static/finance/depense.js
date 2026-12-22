// Dépense (finance/depenses/form.html) : quantité et prix unitaire donnés ensemble calculent le montant, qui devient
// alors non modifiable ; sinon le montant se saisit seul. Sans JavaScript, le serveur applique la même règle.
(function () {
  var form = document.querySelector('form[data-depense]');
  if (!form) return;
  var quantite = form.elements.quantity;
  var prix = form.elements.unit_price;
  var montant = form.elements.amount;

  function maj() {
    var q = parseFloat(quantite.value), p = parseFloat(prix.value);
    var calcule = q > 0 && p > 0;
    montant.readOnly = calcule;
    montant.classList.toggle('bg-[#eaf3f6]', calcule);
    if (calcule) montant.value = Math.round(q * p * 100) / 100;
  }
  quantite.addEventListener('input', maj);
  prix.addEventListener('input', maj);
  maj();
})();
