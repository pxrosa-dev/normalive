// Wkleja skompilowany CSS Tailwinda do src/index.html -> dist/index.html (jeden plik, działa offline)
// oraz kopiuje pliki PWA (manifest, service worker z wersją = skrót zawartości).
const fs = require('fs');
const crypto = require('crypto');
const src = fs.readFileSync('src/index.html', 'utf8');
const css = fs.readFileSync('dist/tailwind.css', 'utf8');
if (!src.includes('/*TAILWIND_INLINE*/')) throw new Error('Brak znacznika /*TAILWIND_INLINE*/ w src/index.html');
fs.mkdirSync('dist', { recursive: true });
const html = src.replace('/*TAILWIND_INLINE*/', () => css);
fs.writeFileSync('dist/index.html', html);
fs.unlinkSync('dist/tailwind.css');

const manifest = fs.readFileSync('src/manifest.webmanifest', 'utf8');
JSON.parse(manifest); // walidacja
fs.writeFileSync('dist/manifest.webmanifest', manifest);

const hash = crypto.createHash('sha256').update(html).update(manifest)
  .update(fs.readFileSync('src/sw.js')).update(fs.readFileSync('scripts/icons.js')).digest('hex').slice(0, 10);
fs.writeFileSync('dist/sw.js', fs.readFileSync('src/sw.js', 'utf8').replace("const VERSION = '__VERSION__'", `const VERSION = '${hash}'`));
fs.writeFileSync('dist/.nojekyll', '');
console.log('dist/index.html gotowy, wersja', hash);
