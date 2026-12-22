// Ajoute un bouton « œil » à chaque champ mot de passe : afficher ou masquer ce qui est tapé.
// Sans dépendance (Bootstrap ou DaisyUI) ; le bouton se place dans le champ, à droite.
(function () {
  var OEIL = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  var OEIL_BARRE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 19c-7 0-11-7-11-7a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 7 11 7a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>';

  function equiper(champ) {
    if (champ.dataset.oeil) return;
    champ.dataset.oeil = '1';
    var enveloppe = document.createElement('div');
    enveloppe.style.position = 'relative';
    champ.parentNode.insertBefore(enveloppe, champ);
    enveloppe.appendChild(champ);
    champ.style.paddingRight = '2.75rem';
    var bouton = document.createElement('button');
    bouton.type = 'button';
    bouton.setAttribute('aria-label', 'Afficher le mot de passe');
    bouton.innerHTML = OEIL;
    bouton.style.cssText = 'position:absolute;top:50%;right:.5rem;transform:translateY(-50%);background:none;border:0;' +
      'padding:.5rem;color:#6b7280;cursor:pointer;line-height:0;min-width:44px;min-height:44px;display:flex;align-items:center;justify-content:center';
    bouton.addEventListener('click', function () {
      var visible = champ.type === 'text';
      champ.type = visible ? 'password' : 'text';
      bouton.innerHTML = visible ? OEIL : OEIL_BARRE;
      bouton.setAttribute('aria-label', visible ? 'Afficher le mot de passe' : 'Masquer le mot de passe');
      champ.focus();
    });
    enveloppe.appendChild(bouton);
  }

  function tout() { document.querySelectorAll('input[type="password"]').forEach(equiper); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tout); else tout();
})();
