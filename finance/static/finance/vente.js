// Vente (finance/ventes/form.html) : montant affiché au fil de la saisie (quantité × prix unitaire). Le choix du
// produit est géré par interface/choix-produit.js. Sans JavaScript, le serveur calcule le montant.
(function () {
  var form = document.querySelector('form[data-vente]');
  if (!form) return;
  var quantite = form.elements.quantity;
  var prix = form.elements.unit_price;
  var montant = form.querySelector('[data-vente-montant]');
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
