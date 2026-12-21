// PWA de DAMS Agro (repris de dams) : enregistre le service worker (adresse dans data-sw), propose « Mettre à jour »
// quand une nouvelle version attend, et vide le cache à la déconnexion. Voir interface/views_pwa.py.
(function () {
  var script = document.currentScript;
  if (!('serviceWorker' in navigator) || !script) return;

  var bandeau = document.getElementById('pwa-maj');
  var enAttente = null;

  function proposer(worker) {
    enAttente = worker;
    if (bandeau) bandeau.classList.remove('hidden');
  }

  navigator.serviceWorker.register(script.dataset.sw, { scope: '/' }).then(function (inscription) {
    // Une nouvelle version déjà installée attend (onglet rouvert après un déploiement).
    if (inscription.waiting && navigator.serviceWorker.controller) proposer(inscription.waiting);
    inscription.addEventListener('updatefound', function () {
      var nouveau = inscription.installing;
      if (!nouveau) return;
      nouveau.addEventListener('statechange', function () {
        // « installed » avec un contrôleur en place : c'est une mise à jour, pas la première installation.
        if (nouveau.state === 'installed' && navigator.serviceWorker.controller) proposer(nouveau);
      });
    });
  }).catch(function () { /* sans HTTPS ou navigateur réticent : l'application marche sans PWA */ });

  var rechargee = false;
  navigator.serviceWorker.addEventListener('controllerchange', function () {
    if (rechargee) return;
    rechargee = true;
    window.location.reload();
  });

  var bouton = document.getElementById('pwa-maj-bouton');
  if (bouton) bouton.addEventListener('click', function () {
    if (enAttente) enAttente.postMessage('mettre-a-jour');
  });

  // Déconnexion : vider le cache avant de partir (téléphone partagé).
  document.addEventListener('click', function (e) {
    var lien = e.target.closest && e.target.closest('[data-deconnexion]');
    if (!lien || !window.caches) return;
    e.preventDefault();
    caches.keys()
      .then(function (noms) { return Promise.all(noms.map(function (n) { return caches.delete(n); })); })
      .finally(function () { window.location.href = lien.href; });
  });
})();
