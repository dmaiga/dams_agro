// Envoi en cours : à l'envoi d'un formulaire POST, son bouton affiche « En cours… » avec un indicateur qui tourne, et les
// boutons d'envoi du formulaire sont désactivés jusqu'à la réponse (pas de double enregistrement sur un réseau lent).
// Un envoi annulé (confirmation refusée, contrôle d'une page) ne change rien. Un formulaire porte data-sans-attente pour
// s'en passer (téléchargement d'un fichier, qui ne quitte pas la page).
(function () {
  function boutonsDe(form) {
    return Array.prototype.slice.call(form.querySelectorAll('button:not([type="button"]):not([type="reset"]), input[type="submit"]'))
      .concat(form.id ? Array.prototype.slice.call(document.querySelectorAll('[form="' + form.id + '"][type="submit"]')) : []);
  }

  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (e.defaultPrevented || (form.getAttribute('method') || 'get').toLowerCase() !== 'post' || form.hasAttribute('data-sans-attente')) return;
    if (form.dataset.envoiEnCours) { e.preventDefault(); return; }
    form.dataset.envoiEnCours = '1';
    var boutons = boutonsDe(form);
    var bouton = e.submitter || boutons[0];
    // Un bouton désactivé n'envoie plus son nom : on le recopie dans un champ caché.
    if (bouton && bouton.name) {
      var copie = document.createElement('input');
      copie.type = 'hidden'; copie.name = bouton.name; copie.value = bouton.value;
      copie.className = 'js-envoi-copie';
      form.appendChild(copie);
    }
    boutons.forEach(function (b) {
      b.dataset.envoiLibelle = b.tagName === 'INPUT' ? b.value : b.innerHTML;
      b.disabled = true;
      b.setAttribute('aria-busy', 'true');
    });
    if (bouton) {
      if (bouton.tagName === 'INPUT') bouton.value = 'En cours…';
      else bouton.innerHTML = '<i class="fa-solid fa-spinner fa-spin" aria-hidden="true"></i>En cours…';
    }
  });

  // Retour arrière vers une page gardée en mémoire par le navigateur : les boutons redeviennent utilisables.
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    document.querySelectorAll('form[data-envoi-en-cours]').forEach(function (form) {
      delete form.dataset.envoiEnCours;
      form.querySelectorAll('.js-envoi-copie').forEach(function (c) { c.remove(); });
      boutonsDe(form).forEach(function (b) {
        if (b.dataset.envoiLibelle === undefined) return;
        if (b.tagName === 'INPUT') b.value = b.dataset.envoiLibelle; else b.innerHTML = b.dataset.envoiLibelle;
        delete b.dataset.envoiLibelle;
        b.disabled = false;
        b.removeAttribute('aria-busy');
      });
    });
  });
})();
