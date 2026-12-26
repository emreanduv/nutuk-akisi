// Uygulama yalnız oyun koluyla kullanılabiliyor mu: node araclar/oyun-kolu-deneme.cjs [görüntü klasörü]
// Sayfaya sahte kol takılır, bütün gezinme koldan yapılır (fare ve klavye kullanılmaz). Gerçek kolla deneme değildir.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const KOK = path.join(__dirname, '..', 'www'), F = process.argv[2] || 'kol-goruntu'; fs.mkdirSync(F, { recursive: true });
const TUR = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', webp: 'image/webp', woff2: 'font/woff2', mp3: 'audio/mpeg', m4a: 'audio/mp4' };
let hata = 0; const h = (ok, m) => { console.log((ok ? 'tamam  ' : 'HATA   ') + m); if (!ok) hata++; };
(async () => {
  const b = await chromium.launch(), s = await b.newPage({ viewport: { width: 1280, height: 760 }, locale: 'tr-TR' }), ph = [];
  s.on('pageerror', (e) => ph.push(e.message));
  await s.route('**/*', (r) => { const u = new URL(r.request().url()); if (u.host !== 'localhost') return r.abort(); const f = path.join(KOK, decodeURIComponent(u.pathname)); fs.existsSync(f) && fs.statSync(f).isFile() ? r.fulfill({ body: fs.readFileSync(f), contentType: TUR[path.extname(f).slice(1)] || 'application/octet-stream' }) : r.fulfill({ status: 404, body: '' }); });
  await s.addInitScript(() => { if (window === top) window.__kol = { connected: true, id: 'deneme', index: 0, mapping: 'standard', axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) }; Object.defineProperty(navigator, 'getGamepads', { value: () => [top.__kol] }); });
  const D = { a: 0, b: 1, lb: 4, rb: 5, yuk: 12, asa: 13, sol: 14, sag: 15 }, bekle = (ms) => s.waitForTimeout(ms);
  const tut = (t, v) => s.evaluate(([i, v]) => { __kol.buttons[i] = { pressed: v, value: +v }; }, [D[t], v]);
  const bas = async (t) => { await tut(t, true); await bekle(70); await tut(t, false); await bekle(130); };
  const cubuk = (i, v) => s.evaluate(([i, v]) => { __kol.axes[i] = v; }, [i, v]);
  const foto = (ad) => s.screenshot({ path: path.join(F, ad + '.png') });
  const cer = () => s.frames().find((f) => f !== s.mainFrame() && /moduller/.test(f.url()));
  // Seçiciye uyan ilk görünür düğmeye yalnız yön tuşlarıyla gider; varınca true
  const git = async (sec, yer = s, enCok = 60) => {
    for (let i = 0, ayni = 0, eski = ''; i < enCok; i++) {
      const y = await yer.evaluate((sec) => {
        const o = document.querySelector('.kol-odak'), l = [...document.querySelectorAll(sec)].filter((x) => x.getClientRects().length); if (!l.length) return { yok: 1 };
        if (o && l.includes(o)) return { tamam: 1 }; const a = o ? o.getBoundingClientRect() : { left: 0, top: 0, width: 0, height: 0 }, c = l[0].getBoundingClientRect();
        return { dx: c.left + c.width / 2 - a.left - a.width / 2, dy: c.top + c.height / 2 - a.top - a.height / 2, b: c.height / 2 + 4, iz: [a.left, a.top, scrollY].join() };
      }, sec);
      if (y.tamam) return true; if (y.yok) return false;
      ayni = y.iz === eski ? ayni + 1 : 0; eski = y.iz; const dik = Math.abs(y.dy) > y.b;
      await bas((ayni % 2 ? !dik : dik) ? (y.dy > 0 ? 'asa' : 'yuk') : (y.dx > 0 ? 'sag' : 'sol'));
    } return false;
  };
  const sec = async (q, ad, yer = s) => { const v = await git(q, yer); if (v) await bas('a'); h(v, ad); await bekle(350); return v; };
  await s.goto('http://localhost/index.html'); await bekle(1800);
  await tut('a', true); await bekle(300); await tut('a', false); await bekle(1500); h(await s.evaluate(() => !document.getElementById('dilSoru') && window.DIL.kod === 'tr'), 'dil seçildi (Türkçe)');
  await sec('.rh-kart .ana', 'ipucu kapatıldı');
  await bas('asa'); await bas('asa'); if (await s.evaluate(() => !document.querySelector('.kol-odak').matches('[data-rh=nasil]'))) await bas('sol'); await sec('[data-rh=nasil]', 'Nasıl kullanılır açıldı');
  h(await s.evaluate(() => document.querySelector('#sheet').open && /Oyun kolu: yön tuşu/.test(document.querySelector('#sheet').innerText)), 'yardımda oyun kolu yazıyor');
  await cubuk(3, 1); await bekle(900); await cubuk(3, 0); h(await s.evaluate(() => document.querySelector('#sheet').scrollTop) > 50, 'yardım sağ çubukla kaydı'); await foto('1-yardim');
  await bas('b'); await bekle(300); h(await s.evaluate(() => !document.querySelector('#sheet').open), 'B yardımı kapattı');
  await sec('.tcard', 'bir metin açıldı'); h(await s.evaluate(() => document.querySelector('#sheet').open), 'okuyucu açık'); await foto('2-okuyucu');
  const t0 = await s.evaluate(() => document.querySelector('#sheet').scrollTop); await tut('asa', true); await bekle(1500); await tut('asa', false); await bekle(200); h(await s.evaluate(() => document.querySelector('#sheet').scrollTop) > t0, 'okuyucu yön tuşuyla kaydı');
  await bas('b'); await bekle(300); h(await s.evaluate(() => !document.querySelector('#sheet').open), 'B okuyucuyu kapattı');
  if (await s.$('.rh-kart .ana')) await sec('.rh-kart .ana', 'okuyucu ipucu kapatıldı');
  const sekme = () => s.evaluate(() => document.querySelector('#tabs .on').textContent.trim()), gez = [await sekme()];
  for (let i = 0; i < 7; i++) { await bas('rb'); await bekle(500); gez.push(await sekme()); await foto('3-sekme-' + i); } h(new Set(gez).size === 8, 'RB bütün sekmeleri gezdi: ' + gez.join(' → '));
  while (!/Keşfet/.test(await sekme())) { await bas('rb'); await bekle(300); }
  for (let i = 0; i < 4 && await s.$('.rh-kart .ana'); i++) await sec('.rh-kart .ana', 'ipucu kapatıldı');
  if (await sec('[data-salon]:not(button)', 'Salon kartına basıldı')) {
    await bekle(6000); const c = s.frames().find((f) => /\/salon\//.test(f.url())); h(!!c && !!(await c.$('.kol-odak')), 'kol 3B salonun düğmelerinde geziyor'); await foto('4-salon');
    await bas('b'); await bekle(500); h(await s.evaluate(() => document.querySelector('#salonKatman').hidden), 'B salondan çıktı');
    const kapali = () => s.evaluate(() => document.querySelector('#salonKatman').hidden), ac = async () => { await s.evaluate(() => NA.salonAc()); await bekle(700); };
    const yardimAcik = () => c.evaluate(() => [...document.querySelectorAll('[data-yh=kapatYardim]')].some((x) => x.getClientRects().length));
    await ac(); await s.evaluate(() => { document.querySelector('#salonCerceve').blur(); window.focus(); }); h(await s.evaluate(() => document.activeElement === document.body), 'odak uygulamada'); await s.keyboard.press('Escape'); await bekle(300); h(await kapali(), 'Esc salondan çıktı (odak uygulamada)');
    await ac(); h(await s.evaluate(() => document.activeElement.id === 'salonCerceve'), 'odak salonun içinde');
    await c.evaluate(() => dispatchEvent(new KeyboardEvent('keydown', { key: '?' }))); await bekle(300); h(await yardimAcik(), 'salonda yardım açıldı'); await foto('5-salon-yardim');
    await s.keyboard.press('Escape'); await bekle(300); h(!(await kapali()), 'Esc önce yardımı kapattı, salon açık kaldı'); await foto('6-salon');
    await s.keyboard.press('Escape'); await bekle(300); h(await kapali(), 'Esc salondan çıktı (odak salonun içinde)');
    h(await s.evaluate(() => document.activeElement.id !== 'salonCerceve'), 'salondan çıkınca odak uygulamaya döndü');
    const yer = () => c.evaluate(() => localStorage.getItem('ns.konum')), y1 = await yer(); for (let i = 0; i < 5; i++) await s.keyboard.press('ArrowRight'); await bekle(300); h(await yer() === y1, 'gizli salonun kaldığı yer değişmedi');
    await ac(); await c.evaluate(() => dispatchEvent(new KeyboardEvent('keydown', { key: '?' }))); await bekle(300); await s.evaluate(() => { document.querySelector('#salonCerceve').blur(); window.focus(); });
    await s.keyboard.press('Escape'); await bekle(300); h(!(await kapali()) && !(await yardimAcik()), 'Esc önce yardımı kapattı (odak uygulamada)'); await s.keyboard.press('Escape'); await bekle(300); h(await kapali(), 'sonra salondan çıktı');
    const giz = await c.evaluate(() => { const a = document.createElement('a'); a.href = 'gizlilik.html'; document.body.appendChild(a); a.addEventListener('click', (e) => e.preventDefault()); a.click(); const h = a.href; a.remove(); return h; }); h(giz === 'https://emreanduv.github.io/nutuk-akisi/gizlilik.html', 'salonda gizlilik bağlantısı siteye gidiyor');
  }
  h(ph.length === 0, 'sayfa hatasız ' + ph.slice(0, 3).join(' | '));
  await b.close(); console.log('oyun-kolu-deneme hata=' + hata); process.exit(hata ? 1 : 0);
})().catch((e) => { console.log('HATA   ' + e.message); process.exit(1); });
