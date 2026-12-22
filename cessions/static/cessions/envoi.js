// Envoi (cessions/form.html) : au choix d'un produit, son prix de vente habituel et le prix de cession conseillé
// (2 000 F de moins, au moins 1 F). Le prix de cession n'est pas rempli à la place de l'utilisateur.
(function () {
  var form = document.querySelector('form[data-envoi]');
  var donnees = document.getElementById('prix-habituels');
  if (!form || !donnees) return;
  var prix = JSON.parse(donnees.textContent);
  var produit = form.elements.produit;
  var nouveau = form.elements.creer_produit;
  var aide = form.querySelector('[data-prix-conseille]');
  var nombre = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 });
  var ECART = 2000;

  function maj() {
    var habituel = !nouveau.checked && prix[produit.value];
    if (!habituel) { aide.hidden = true; return; }
    aide.textContent = 'Vendu ' + nombre.format(habituel) + ' F la dernière fois : proposez environ '
      + nombre.format(Math.max(habituel - ECART, 1)) + ' F.';
    aide.hidden = false;
  }
  produit.addEventListener('change', maj);
  nouveau.addEventListener('change', maj);
  maj();
})();
