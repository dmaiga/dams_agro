// « Voir plus » : dans un conteneur [data-voir-plus="N"], seuls les N premiers éléments .js-item sont visibles ;
// un bouton affiche les suivants par paquets de N. Sans JavaScript, tout reste visible.
(function () {
  document.querySelectorAll('[data-voir-plus]').forEach(function (bloc) {
    var pas = parseInt(bloc.dataset.voirPlus, 10) || 10;
    var items = Array.prototype.slice.call(bloc.querySelectorAll('.js-item'));
    if (items.length <= pas) return;
    var montres = pas;
    items.slice(pas).forEach(function (i) { i.hidden = true; });
    var bouton = document.createElement('button');
    bouton.type = 'button';
    bouton.className = 'ops-bouton-secondaire w-full mt-2';
    function libelle() { bouton.textContent = 'Voir plus (' + (items.length - montres) + ')'; }
    libelle();
    bouton.addEventListener('click', function () {
      items.slice(montres, montres + pas).forEach(function (i) { i.hidden = false; });
      montres += pas;
      if (montres >= items.length) bouton.remove(); else libelle();
    });
    bloc.appendChild(bouton);
  });
})();
