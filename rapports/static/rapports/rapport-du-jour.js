// Rapport du jour (rapports/rapport_create.html) : une étape à la fois, barre de progression, contrôle de l'étape
// avant « Suivant », récapitulatif avant l'enregistrement. Le formulaire reste un seul envoi : sans JavaScript, toutes
// les étapes sont visibles et le serveur contrôle tout. Après une erreur du serveur, on s'ouvre sur la première étape
// en erreur.
(function () {
  var form = document.querySelector('form[data-etapes]');
  if (!form) return;

  var etapes = Array.prototype.slice.call(form.querySelectorAll('[data-etape]'));
  var barres = Array.prototype.slice.call(form.querySelectorAll('[data-etapes-progression] span'));
  var progression = form.querySelector('[data-etapes-progression]');
  var nav = form.querySelector('[data-etapes-nav]');
  var erreur = form.querySelector('[data-etapes-erreur]');
  var suivant = form.querySelector('[data-etapes-suivant]');
  var passer = form.querySelector('[data-etapes-passer]');
  var precedent = form.querySelector('[data-etapes-precedent]');
  var indice = document.querySelector('[data-etape-indice]');
  var question = document.querySelector('[data-etape-question]');
  var courante = 0;

  function champs(etape) {
    return Array.prototype.slice.call(etape.querySelectorAll('input:not([type="hidden"]), textarea, select'));
  }

  // Contrôle de l'étape : champs obligatoires remplis, date valide (pas dans le futur).
  function valide(etape) {
    var invalide = champs(etape).filter(function (c) { return !c.checkValidity(); })[0];
    if (!invalide) { erreur.textContent = ''; return true; }
    if (invalide.name === 'activite_realisee') erreur.textContent = "Écrivez l'activité réalisée pour continuer.";
    else if (invalide.type === 'date' && invalide.validity.rangeOverflow) erreur.textContent = "La date des travaux ne peut pas être dans le futur.";
    else if (invalide.type === 'date') erreur.textContent = 'Indiquez la date des travaux.';
    else erreur.textContent = invalide.validationMessage;
    invalide.focus();
    return false;
  }

  function afficher(n) {
    courante = n;
    etapes.forEach(function (e, i) { e.hidden = i !== n; });
    barres.forEach(function (b, i) {
      b.classList.toggle('bg-[#0075a1]', i <= n);
      b.classList.toggle('bg-[#c2d8e0]', i > n);
    });
    progression.setAttribute('aria-valuenow', n + 1);
    progression.setAttribute('aria-label', 'Étape ' + (n + 1) + ' sur ' + etapes.length);
    if (indice) indice.textContent = ' · étape ' + (n + 1) + ' sur ' + etapes.length;
    if (question) question.textContent = etapes[n].dataset.question;
    var derniere = n === etapes.length - 1;
    suivant.hidden = derniere;
    passer.hidden = !etapes[n].hasAttribute('data-facultatif');
    precedent.hidden = n === 0;
    if (derniere) recapituler();
    window.scrollTo(0, 0);
  }

  // ----- Étape 1 : Aujourd'hui, Hier, Autre date -----
  var date = form.querySelector('input[name="date"]');
  var rapides = form.querySelector('[data-dates-rapides]');
  function marquerDate() {
    var trouve = false;
    rapides.querySelectorAll('[data-date]').forEach(function (b) {
      var actif = b.dataset.date ? b.dataset.date === date.value : !trouve;
      if (b.dataset.date && actif) trouve = true;
      b.classList.toggle('ops-onglet-actif', actif);
      b.setAttribute('aria-pressed', actif ? 'true' : 'false');
    });
  }
  if (rapides && date) {
    rapides.hidden = false;
    rapides.addEventListener('click', function (e) {
      var b = e.target.closest('[data-date]');
      if (!b) return;
      if (b.dataset.date) date.value = b.dataset.date;
      else { date.focus(); if (date.showPicker) { try { date.showPicker(); } catch (x) { /* navigateur sans sélecteur */ } } }
      marquerDate();
    });
    date.addEventListener('change', marquerDate);
    marquerDate();
  }

  // ----- Étape 6 : présence et notes -----
  function majPresence(li) {
    var coche = li.querySelector('[data-present]').checked;
    li.querySelector('[data-presence-detail]').hidden = !coche;
    li.classList.toggle('border-2', coche);
    li.classList.toggle('border-[#0075a1]', coche);
  }
  function majEchelle(fs) {
    var choisi = fs.querySelector('input:checked');
    fs.querySelector('[data-echelle-libelle]').textContent = choisi ? choisi.dataset.libelle : '';
  }
  form.querySelectorAll('[data-presence]').forEach(function (li) {
    majPresence(li);
    li.querySelector('[data-present]').addEventListener('change', function () { majPresence(li); });
  });
  form.querySelectorAll('[data-echelle]').forEach(function (fs) {
    majEchelle(fs);
    fs.addEventListener('change', function () { majEchelle(fs); });
  });

  // ----- Étape 7 : récapitulatif -----
  function recapituler() {
    form.querySelectorAll('[data-recap-champ]').forEach(function (dd) {
      var champ = form.elements[dd.dataset.recapChamp];
      var valeur = champ ? champ.value.trim() : '';
      if (champ && champ.type === 'date' && valeur) valeur = valeur.split('-').reverse().join('/');
      dd.textContent = valeur || '—';
    });
    var liste = form.querySelector('[data-recap-presences]');
    liste.textContent = '';
    form.querySelectorAll('[data-presence]').forEach(function (li) {
      if (!li.querySelector('[data-present]').checked) return;
      var notes = li.querySelectorAll('[data-echelle] input:checked');
      var ligne = document.createElement('li');
      ligne.className = 'py-2 border-b border-[#c2d8e0] last:border-b-0';
      var nom = document.createElement('b');
      nom.textContent = li.dataset.nom;
      var detail = document.createElement('p');
      detail.className = 'ops-aide';
      detail.textContent = 'Implication ' + (notes[0] ? notes[0].value : '?') + ', maîtrise ' + (notes[1] ? notes[1].value : '?');
      ligne.appendChild(nom);
      ligne.appendChild(detail);
      liste.appendChild(ligne);
    });
    if (!liste.children.length) {
      var aucun = document.createElement('li');
      aucun.className = 'ops-aide py-2';
      aucun.textContent = 'Aucun agent noté.';
      liste.appendChild(aucun);
    }
    form.querySelector('[data-recap]').hidden = false;
  }

  // ----- Navigation -----
  suivant.addEventListener('click', function () {
    if (valide(etapes[courante])) afficher(courante + 1);
  });
  passer.addEventListener('click', function () {
    champs(etapes[courante]).forEach(function (c) { c.value = ''; });
    erreur.textContent = '';
    afficher(courante + 1);
  });
  precedent.addEventListener('click', function () {
    erreur.textContent = '';
    afficher(courante - 1);
  });
  // « Entrée » dans un champ d'une ligne passe à l'étape suivante au lieu d'envoyer le formulaire trop tôt.
  form.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.tagName === 'INPUT' && courante < etapes.length - 1) {
      e.preventDefault();
      suivant.click();
    }
  });
  // Dernier contrôle avant l'envoi : une étape invalide est rouverte.
  form.addEventListener('submit', function (e) {
    for (var i = 0; i < etapes.length; i++) {
      if (!champs(etapes[i]).every(function (c) { return c.checkValidity(); })) {
        e.preventDefault();
        afficher(i);
        valide(etapes[i]);
        return;
      }
    }
  });

  nav.hidden = false;
  progression.classList.remove('hidden');
  progression.classList.add('flex');
  form.querySelectorAll('[data-etape-titre]').forEach(function (t) { t.hidden = true; });
  etapes.forEach(function (e) { e.classList.remove('mb-3'); });
  var enErreur = etapes.findIndex(function (e) { return e.querySelector('.errorlist li'); });
  afficher(enErreur >= 0 ? enErreur : 0);
})();
