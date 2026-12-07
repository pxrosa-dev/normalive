// Generuje ikony PNG aplikacji (gradient + błyskawica) bez zewnętrznych bibliotek.
// Wynik: dist/icons/*.png — używane przez manifest PWA i iOS (apple-touch-icon).
const fs = require('fs');
const zlib = require('zlib');

// Błyskawica w układzie 180×180 (ten sam kształt co logo w nagłówku)
const BOLT = [[97, 40], [52, 102], [86, 102], [80, 140], [128, 78], [94, 78]];

function inPoly(x, y, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const C0 = hex('#34d399'), C1 = hex('#0ea5e9'), FG = hex('#020617');

// scale: wielkość błyskawicy względem pełnej ikony (maskable = mniejsza, w strefie bezpiecznej)
function render(size, scale) {
  const SS = 4; // supersampling (wygładzanie krawędzi)
  const raw = Buffer.alloc(size * (size * 4 + 1));
  const c = 90;
  for (let y = 0; y < size; y++) {
    raw[y * (size * 4 + 1)] = 0; // filtr: brak
    for (let x = 0; x < size; x++) {
      let cover = 0;
      for (let sy = 0; sy < SS; sy++) for (let sx = 0; sx < SS; sx++) {
        const px = ((x + (sx + 0.5) / SS) * (180 / size) - c) / scale + c;
        const py = ((y + (sy + 0.5) / SS) * (180 / size) - c) / scale + c;
        if (inPoly(px, py, BOLT)) cover++;
      }
      const a = cover / (SS * SS);
      const t = (x + y) / (2 * size);
      const o = y * (size * 4 + 1) + 1 + x * 4;
      for (let ch = 0; ch < 3; ch++) {
        const bg = C0[ch] + (C1[ch] - C0[ch]) * t;
        raw[o + ch] = Math.round(bg * (1 - a) + FG[ch] * a);
      }
      raw[o + 3] = 255;
    }
  }
  return png(size, size, raw);
}

function crc32(buf) {
  let c, crc = 0xffffffff;
  for (let n = 0; n < buf.length; n++) {
    c = (crc ^ buf[n]) & 0xff;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    crc = (crc >>> 8) ^ c;
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}

function png(w, h, raw) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0; // 8 bit RGBA
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', ihdr),
    chunk('IDAT', zlib.deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0))
  ]);
}

fs.mkdirSync('dist/icons', { recursive: true });
const out = [
  ['icon-192.png', 192, 1.15],
  ['icon-512.png', 512, 1.15],
  ['icon-maskable-512.png', 512, 0.95],
  ['apple-touch-icon.png', 180, 1.1]
];
for (const [name, size, scale] of out) fs.writeFileSync(`dist/icons/${name}`, render(size, scale));
console.log('dist/icons gotowe:', out.map(o => o[0]).join(', '));
