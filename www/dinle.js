/* Nutuk Salonu — Sesli okumalar: "Dinle" sekmesi, ana sayfa kartı, alttaki oynatıcı.
   Kayıtlar: ses/<id>.mp3 (TR), ses/en/<id>.mp3 (EN); liste ve süreler ses/liste.json.
   Seslendiren yapımcının kendi sesi (ElevenLabs ses klonu); Atatürk'ün sesi değildir (HUKUK.md). */
window.Dinle = (function () {
  const T = (s) => (window.DIL ? DIL.t(s) : s);
  const dil = () => (window.DIL && DIL.kod === 'en') ? 'en' : 'tr';
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let liste = null, calar = null, simdiki = '', sira = [], bekle = [];
  const DUR = '⏹︎', OYNA = '▶︎', MOLA = '❚❚', ILERI = '⏭︎';

  const var_ = (id) => !!(liste && (liste[dil()] || []).includes(id));
  const sure = (id) => (liste && liste.sure && liste.sure[dil()] && liste.sure[dil()][id]) || 0;
  const dk = (s) => s ? Math.floor(s / 60) + ':' + String(Math.round(s % 60)).padStart(2, '0') : '';
  const metinler = () => (window.NA && NA.metinler ? NA.metinler() : []).filter((m) => var_(m.id));
  const baslik = (id) => { const m = window.NA && NA.metin(id); return m ? m.baslik : id; };

  // ── oynatıcı çubuğu (alttaki kronoloji şeridinin üstünde) ──
  function cubuk() {
    let c = document.getElementById('oynatici');
    if (!c) {
      c = document.createElement('div'); c.id = 'oynatici'; c.hidden = true;
      c.innerHTML = '<div class="oy-ilerle"><i></i></div><div class="oy-ic"><span class="oy-ikon">🎧</span>' +
        '<div class="oy-yazi"><b></b><small></small></div>' +
        '<button class="oy-btn" data-oy="oynat" aria-label="Oynat / Duraklat"></button>' +
        '<button class="oy-btn" data-oy="ileri" aria-label="Sonraki">' + ILERI + '</button>' +
        '<button class="oy-btn kapat" data-oy="kapat" aria-label="Durdur">✕</button></div>';
      document.body.appendChild(c);
      c.addEventListener('click', (e) => {
        const b = e.target.closest('[data-oy]');
        if (!b) { if (simdiki && e.target.closest('.oy-yazi')) document.dispatchEvent(new CustomEvent('dinle:ac', { detail: simdiki })); return; }
        if (b.dataset.oy === 'oynat') { if (!calar) return; calar.paused ? calar.play().catch(() => {}) : calar.pause(); }
        if (b.dataset.oy === 'ileri') sonraki();
        if (b.dataset.oy === 'kapat') durdur();
      });
    }
    return c;
  }
  function guncelle() {
    const c = cubuk();
    c.hidden = !simdiki; document.body.classList.toggle('oynatici-acik', !!simdiki);
    if (simdiki) {
      c.querySelector('.oy-yazi b').textContent = baslik(simdiki);
      c.querySelector('.oy-yazi small').textContent = T('Seslendiren: anlatıcı. Atatürk\'ün kendi sesi değildir.');
      c.querySelector('[data-oy="oynat"]').textContent = calar && !calar.paused ? MOLA : OYNA;
      c.querySelector('[data-oy="ileri"]').hidden = !bekle.length;
    }
    document.querySelectorAll('[data-dinle]').forEach((b) => {
      const on = b.dataset.dinle === simdiki;
      b.classList.toggle('on', on);
      b.textContent = on ? DUR + ' ' + T('Durdur') : '🔊 ' + T('Dinle');
    });
  }
  function ilerleme() {
    const i = document.querySelector('#oynatici .oy-ilerle i');
    if (i && calar && calar.duration) i.style.width = (100 * calar.currentTime / calar.duration).toFixed(1) + '%';
  }

  function cal(id, kuyruk) {
    if (!var_(id)) return;
    if (calar) { try { calar.pause(); } catch (e) {} }
    simdiki = id; bekle = kuyruk || [];
    calar = new Audio((dil() === 'en' ? 'ses/en/' : 'ses/') + encodeURIComponent(id) + '.mp3');
    calar.onended = sonraki; calar.onerror = durdur;
    calar.onplay = calar.onpause = guncelle; calar.ontimeupdate = ilerleme;
    calar.play().catch(() => guncelle());
    guncelle();
  }
  function sonraki() { if (bekle.length) { const n = bekle.shift(); cal(n, bekle); } else durdur(); }
  function durdur() { if (calar) { try { calar.pause(); } catch (e) {} } calar = null; simdiki = ''; bekle = []; guncelle(); }
  function hepsi(basla) {
    const ids = metinler().map((m) => m.id); const i = Math.max(0, ids.indexOf(basla));
    if (ids.length) cal(ids[i], ids.slice(i + 1));
  }

  // ── "🎧 Dinle" sekmesi ve ana sayfa kartı ──
  function ciz() {
    const M = metinler();
    const toplam = M.reduce((a, m) => a + sure(m.id), 0);
    const p = document.getElementById('p-dinle');
    if (p) {
      p.innerHTML = '<div class="dn-bas"><h3>🎧 ' + esc(T('Sesli okumalar')) + '</h3>' +
        '<p>' + esc(T('Nutuk\'tan bölümler, Gençliğe Hitabe, Onuncu Yıl Nutku ve söylevler; önce özgün söz, ardından bugünün Türkçesi.')) + '</p>' +
        '<p class="hint">' + esc(T('Seslendiren: anlatıcı. Atatürk\'ün kendi sesi değildir.')) + '</p>' +
        (M.length ? '<button class="dn-hepsi" data-dn-hepsi>' + OYNA + ' ' + esc(T('Hepsini sırayla dinle')) + ' · ' + M.length + ' ' + esc(T('metin')) + (toplam ? ' · ' + Math.round(toplam / 60) + ' ' + esc(T('dk')) : '') + '</button>' : '') +
        '</div><ol class="dn-liste">' + M.map((m, i) =>
          '<li><button class="dn-sat" data-dinle="' + esc(m.id) + '"></button><div class="dn-yazi" role="button" tabindex="0" onkeydown="if(event.key===\'Enter\'){event.preventDefault();this.click()}" data-t="' + esc(m.id) + '"><b>' + esc(m.baslik) + '</b><small>' +
          esc([m.yer, m.tarih ? (window.NA && NA.dateLabel ? NA.dateLabel(m.tarih) : m.tarih) : ''].filter(Boolean).join(' · ')) + (sure(m.id) ? ' · ' + dk(sure(m.id)) : '') +
          '</small></div></li>').join('') + '</ol>';
    }
    const ev = document.getElementById('dinleKart');
    if (ev) {
      ev.hidden = !M.length;
      ev.innerHTML = '<span class="dk-ikon">🎧</span><span class="dk-yazi"><b>' + esc(T('Sesli okumalar')) + '</b><small>' +
        esc(T('Gençliğe Hitabe, Onuncu Yıl Nutku ve Nutuk\'tan bölümler; dinle')) + (M.length ? ' · ' + M.length + ' ' + esc(T('metin')) : '') + '</small></span><span class="dk-ok">' + OYNA + '</span>';
    }
    guncelle();
  }

  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-dinle]');
    if (b) { e.preventDefault(); e.stopPropagation(); b.dataset.dinle === simdiki ? durdur() : (b.classList.contains('dn-sat') ? hepsi(b.dataset.dinle) : cal(b.dataset.dinle)); return; }
    if (e.target.closest('[data-dn-hepsi]')) { hepsi(); return; }
    if (e.target.closest('#dinleKart')) { const t = document.querySelector('#tabs [data-tab="dinle"]'); if (t) t.click(); }
  }, true);

  fetch('ses/liste.json').then((r) => r.ok ? r.json() : null).then((j) => { liste = j; ciz(); }).catch(() => {});
  if (window.NA && NA.onUpdate) NA.onUpdate(ciz);

  return { var: var_, cal, durdur, hepsi, ciz, get simdiki() { return simdiki; } };
})();
