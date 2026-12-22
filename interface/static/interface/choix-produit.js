// Choix d'un produit (vente, envoi) : un produit de la liste ([data-produit], boutons radio) ou un nouveau produit
// tapé ([data-nouveau-produit]), pas les deux. Choisir l'un efface l'autre ; le bloc [data-si-nouveau] (unité de
// l'envoi) ne s'affiche que pour un nouveau produit. Sans JavaScript, le serveur refuse les deux à la fois.
(function () {
  document.querySelectorAll('[data-choix-produit]').forEach(function (bloc) {
    var nouveau = bloc.querySelector('[data-nouveau-produit]');
    var choix = bloc.querySelectorAll('[data-produit]');
    var siNouveau = bloc.querySelector('[data-si-nouveau]');
    function maj() { if (siNouveau) siNouveau.hidden = !nouveau.value.trim(); }
    choix.forEach(function (radio) {
      radio.addEventListener('change', function () { if (radio.checked) { nouveau.value = ''; maj(); } });
    });
    nouveau.addEventListener('input', function () {
      if (nouveau.value.trim()) choix.forEach(function (radio) { radio.checked = false; });
      maj();
    });
    maj();
  });
})();
