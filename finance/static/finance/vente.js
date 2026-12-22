// Vente (finance/ventes/form.html) : un produit de la liste ou un nouveau produit, pas les deux ; montant affiché au
// fil de la saisie (quantité × prix unitaire). Sans JavaScript, le serveur contrôle tout et calcule le montant.
(function () {
  var form = document.querySelector('form[data-vente]');
  if (!form) return;
  var nouveau = form.elements.nouveau_produit;
  var choix = form.querySelectorAll('[data-produit]');
  var quantite = form.elements.quantity;
  var prix = form.elements.unit_price;
  var montant = form.querySelector('[data-vente-montant]');

  choix.forEach(function (radio) {
    radio.addEventListener('change', function () { if (radio.checked) nouveau.value = ''; });
  });
  nouveau.addEventListener('input', function () {
    if (nouveau.value.trim()) choix.forEach(function (radio) { radio.checked = false; });
  });

  var nombre = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 });
  function majMontant() {
    var q = parseFloat(quantite.value), p = parseFloat(prix.value);
    if (q > 0 && p > 0) {
      montant.textContent = 'Montant : ' + nombre.format(q) + ' × ' + nombre.format(p) + ' F = ' + nombre.format(Math.round(q * p * 100) / 100) + ' F';
      montant.hidden = false;
    } else {
      montant.hidden = true;
    }
  }
  quantite.addEventListener('input', majMontant);
  prix.addEventListener('input', majMontant);
  majMontant();
})();
