// Tailwind 3 + DaisyUI 4, thème « antares » tiré des jetons du design system Antarès : le même que l'interface des
// opérations de dams (theme/tailwind.config.js de ce dépôt-là). Seules les pages de l'interface téléphone l'emploient.
const path = require('path');
const racine = path.join(__dirname, '..');
const apps = ['interface', 'users', 'finance', 'rapports', 'cessions', 'engagements'];

module.exports = {
  content: apps.flatMap(app => [
    path.join(racine, app, 'templates/**/*.html'),
    path.join(racine, app, '**/*.py'),
    path.join(racine, app, 'static/**/*.js'),
  ]),
  theme: {
    extend: {
      fontFamily: { sans: ['"Hanken Grotesk"', 'Helvetica', 'Arial', 'sans-serif'] },
    },
  },
  plugins: [require('daisyui')],
  daisyui: {
    themes: [{
      antares: {
        'primary': '#0075a1',            // bleu de marque, texte blanc dessus
        'primary-content': '#ffffff',
        'secondary': '#005a7d',          // bleu pour texte sur fond clair
        'secondary-content': '#ffffff',
        'accent': '#f57d0f',             // orange d'action : texte ink dessus, jamais blanc
        'accent-content': '#12303d',
        'neutral': '#12303d',            // ink
        'neutral-content': '#ffffff',
        'base-100': '#ffffff',
        'base-200': '#eaf3f6',           // card
        'base-300': '#c2d8e0',           // border
        'base-content': '#12303d',
        'info': '#005a7d', 'info-content': '#ffffff',
        'success': '#1f7a4d', 'success-content': '#ffffff',
        'warning': '#a64400', 'warning-content': '#ffffff',
        'error': '#b3261e', 'error-content': '#ffffff',
        '--rounded-box': '18px',
        '--rounded-btn': '10px',
        '--rounded-badge': '999px',
        '--btn-text-case': 'none',
      },
    }],
    logs: false,
  },
};
