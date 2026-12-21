// Copie dans interface/static/theme/vendor/ les ressources servies en local (aucun CDN) : police Hanken Grotesk et
// Font Awesome (CSS + polices). Lancé par `npm run build`.
const fs = require('fs');
const path = require('path');
const nm = path.join(__dirname, 'node_modules');
const dest = path.join(__dirname, '..', 'interface', 'static', 'theme', 'vendor');

function copier(de, vers) {
  fs.mkdirSync(path.dirname(vers), { recursive: true });
  fs.copyFileSync(de, vers);
}

// Police : graisses 400, 500, 600, 700, sous-ensemble latin (français).
const graisses = [400, 500, 600, 700];
let css = '/* Hanken Grotesk (OFL), servie en local. */\n';
for (const g of graisses) {
  const fichier = `hanken-grotesk-latin-${g}-normal.woff2`;
  copier(path.join(nm, '@fontsource/hanken-grotesk/files', fichier), path.join(dest, 'fonts', fichier));
  css += `@font-face{font-family:"Hanken Grotesk";font-style:normal;font-display:swap;font-weight:${g};` +
         `src:url("fonts/${fichier}") format("woff2");}\n`;
}
fs.writeFileSync(path.join(dest, 'hanken-grotesk.css'), css);

// Font Awesome 6 : CSS et polices webfonts.
const fa = path.join(nm, '@fortawesome/fontawesome-free');
copier(path.join(fa, 'css/all.min.css'), path.join(dest, 'fontawesome/css/all.min.css'));
for (const f of fs.readdirSync(path.join(fa, 'webfonts'))) {
  copier(path.join(fa, 'webfonts', f), path.join(dest, 'fontawesome/webfonts', f));
}
console.log('Ressources copiées dans', dest);
