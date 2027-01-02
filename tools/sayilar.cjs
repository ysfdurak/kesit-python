// Projenin dışarıda yazılan sayıları (ysfdurak.com ve Kesit ana sayfası) buradan okunur: sayilar.json. Sayılar içerikten çıkar, elle yazılmaz.
//   node tools/sayilar.cjs            sayilar.json'ı yazar
//   node tools/sayilar.cjs --kontrol  dosya ya da belgedeki sayı içerikten gerideyse durur (CI)
// Anlatım: https://github.com/ysfdurak/ysfdurak.com/blob/main/docs/SAYILAR.md
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const kok = path.join(__dirname, '..'), oku = (f) => fs.readFileSync(path.join(kok, f), 'utf8');
const tr = (n) => n.toLocaleString('tr-TR'), en = (n) => n.toLocaleString('en-US');

function say() {
  const w = { console }; w.window = w; vm.createContext(w);
  for (const f of ['levels.js', 'paths.js', 'dersler.js', 'bank.js']) vm.runInContext(oku(f), w, { filename: f });
  return { ders: w.PY_LESSONS.length, alistirma: w.PY_LESSONS.reduce((n, l) => n + l.ex.length, 0), pratik: w.PY_BANK.length };
}

// Belgede yazan hâli: sayı değişince belge de değişsin
const belge = (s) => ({ 'README.md': [`${tr(s.ders)} ders, ${tr(s.alistirma)} ders içi alıştırma, ${tr(s.pratik)} pratik görevi`], 'en-tour.js': [`${en(s.ders)} lessons, ${en(s.alistirma)} in-lesson exercises`, `${en(s.pratik)} practice tasks`] });

(async () => {
  const s = await say(), metin = JSON.stringify(s, null, 2) + '\n';
  for (const [k, n] of Object.entries(s)) if (!Number.isInteger(n) || n < 1) throw new Error(`${k}: sayılamadı (${n})`);
  if (!process.argv.includes('--kontrol')) { fs.writeFileSync(path.join(kok, 'sayilar.json'), metin); console.log(metin.trim()); return; }
  const hata = [];
  if (oku('sayilar.json') !== metin) hata.push('sayilar.json içerikten geride: node tools/sayilar.cjs');
  for (const [f, l] of Object.entries(belge(s))) for (const x of l) if (!oku(f).includes(x)) hata.push(`${f}: "${x}" yazmıyor (içerikten sayılan)`);
  if (hata.length) { console.error(hata.join('\n')); process.exit(1); }
  console.log('Sayılar içerikle aynı: ' + JSON.stringify(s));
})();
