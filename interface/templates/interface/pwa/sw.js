{% autoescape off %}// Service worker de DAMS Agro (repris de dams). Servi par interface.views_pwa.service_worker.
// Règles : la coque (CSS, police, icônes, scripts) est en cache ; les pages passent toujours par le réseau et ne sont
// JAMAIS mises en cache (téléphones partagés, données personnelles). Sans réseau, une page affiche « hors ligne ».
const REGLAGES = {{ reglages }};
const CACHE = 'agro-coque-' + REGLAGES.version;

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll([...REGLAGES.coque, REGLAGES.horsLigne])));
  // Pas de skipWaiting ici : la nouvelle version attend que la personne appuie sur « Mettre à jour ».
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((noms) => Promise.all(noms.filter((n) => n.startsWith('agro-') && n !== CACHE).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('message', (event) => {
  if (event.data === 'mettre-a-jour') self.skipWaiting();
  if (event.data === 'vider') {
    event.waitUntil(caches.keys().then((noms) => Promise.all(noms.map((n) => caches.delete(n)))));
  }
});

self.addEventListener('fetch', (event) => {
  const requete = event.request;
  if (requete.method !== 'GET') return;
  const url = new URL(requete.url);
  if (url.origin !== self.location.origin) return;

  // Pages : réseau seulement ; sans réseau, la page « hors ligne » (en cache, sans donnée).
  if (requete.mode === 'navigate') {
    event.respondWith(fetch(requete).catch(() =>
      caches.match(REGLAGES.horsLigne).then((r) => r || new Response('Vous êtes hors ligne.', {
        status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' },
      }))));
    return;
  }

  if (!url.pathname.startsWith(REGLAGES.prefixeStatic)) return;   // tout le reste : comportement normal du navigateur

  // Coque : depuis le cache (sa version change à chaque déploiement qui la modifie) ; recopiée si le cache a été vidé.
  if (REGLAGES.coque.includes(url.pathname)) {
    event.respondWith(caches.match(requete).then((r) => r || chercherEtGarder(requete)));
    return;
  }

  // Autres fichiers statiques : réseau d'abord, copie en cache pour le cas sans réseau.
  event.respondWith(chercherEtGarder(requete).catch(() => caches.match(requete)));
});

function chercherEtGarder(requete) {
  return fetch(requete).then((reponse) => {
    if (reponse.ok) {
      const copie = reponse.clone();
      caches.open(CACHE).then((cache) => cache.put(requete, copie));
    }
    return reponse;
  });
}
{% endautoescape %}
