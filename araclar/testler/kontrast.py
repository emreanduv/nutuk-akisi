#!/usr/bin/env python3
"""Okunurluk denetimi (G154): görünen her yazı, gerçekte üstünde durduğu zemine göre ölçülür. Normal yazı en az 4,5:1, büyük/kalın en az 3:1.
Gündüz ve gece okuma; Türkçe ve İngilizce; 390x844, 844x390, 1280x800. Bütün sekmeler, okuyucu (her metin türü), Tam Metin (her yazı boyu, arama),
Dinle ve oynatıcı, kaydedilenler, ipuçları, kutlama ve uyarılar, Ayarlar, Yardım, vitrin penceresi, dil sorusu, bayram ve anma günleri, sunuculu web görünümü
ve üç boyutlu Salon (docs/salon; uygulamadaki www/salon onun kopyasıdır, burada aynı dosyalar /salon/ altında sunulur).
Nasıl ölçer (gövde emreanduv/denge araclar/testler/kontrast.py ile ortak):
- Gradyanda renk durakları tek tek denenir, yarı saydam katmanlar ve opacity üst üste bindirilir; en kötüsü sayılır. Madde işaretleri de ölçülür.
- Resim ve 3B tuval üstündeki yazıda yazının bastığı piksellerin altı okunur.
- Her ekranda düğmeler bir de fare üstü ve klavye odağı hâliyle ölçülür; odağın görünür bir işareti olmalı (çerçeve en az 3:1).
- Salonun tuvale çizilen yazıları (perde, panolar, kartlar, Tam Metin panosu) çizildiği anda altındaki piksellere göre ölçülür (hepsi en az 4,5:1).
- Her ekran ve pencere kendi seçicisiyle görünür olmalı, yalnız onun yazıları sayılır; açılmazsa çıkış 1.
Ölçülmeyen: salonun "?" yardım panosu (yardim.js yerine boş bir taklit sunulur), sahne ışığı altındaki levha/kitap/masa yazılarının ışıklı hâli (gözle bakılır).
Kullanım: python3 araclar/testler/kontrast.py   (KARE=klasör ekran görüntüsü bırakır; BOY=390x844, DIL=tr, TEMA=gece tek düzen ölçer)"""
import base64, collections, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOYLAR = [tuple(map(int, b.split("x"))) for b in os.environ.get("BOY", "390x844 844x390 1280x800").split()]
DILLER = os.environ.get("DIL", "tr en").split()
TEMALAR = os.environ.get("TEMA", "gun gece").split()
ADRES = ""
ARANAN = {"tr": "sakarya", "en": "samsoon"}   # Tam Metin aramasında sonucu olan kelime
JS = r"""([kok, durum]) => {   // durum: "" | "hover" | "focus" (son ikisinde yalnız dokunulabilen öğeler ölçülür)
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2]); };
  const oranla = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const renkler = (s) => [...s.matchAll(/rgba?\(([^)]+)\)|color\(srgb ([^)]+)\)/g)].map((m) => { const p = (m[1] || m[2]).split(/[ ,\/]+/).filter(Boolean).map(Number), k = m[1] ? 1 : 255; return [p[0]*k, p[1]*k, p[2]*k, p.length > 3 ? p[3] : 1]; });   // color-mix() sonucu color(srgb …) olarak gelir
  const kar = (u, a) => [0, 1, 2].map((i) => u[i]*u[3] + a[i]*(1-u[3]));
  const karis = (u, a, o) => [0, 1, 2].map((i) => u[i]*o + a[i]*(1-o));
  const tekil = (l) => l.filter((v, i) => l.findIndex((o) => o.join() === v.join()) === i).slice(0, 48);
  const bol = (s) => { const r = []; let d = 0, b = 0; for (let i = 0; i < s.length; i++) { if (s[i] === "(") d++; else if (s[i] === ")") d--; else if (s[i] === "," && !d) { r.push(s.slice(b, i)); b = i + 1; } } r.push(s.slice(b)); return r.map((x) => x.trim()); };
  const onb = new Map();
  function bilgi(e) {   // öğenin kendi zemin katmanları (alttan üste), saydamlığı, resimli mi
    if (onb.has(e)) return onb.get(e);
    const cs = getComputedStyle(e), kat = [], c = renkler(cs.backgroundColor)[0]; let resim = false;
    if (c && c[3] > 0) kat.push([c]);
    for (const x of bol(cs.backgroundImage).reverse()) {
      if (/gradient/.test(x)) kat.push(renkler(x));
      else if (/^url\(/.test(x) && !/^url\("data:image\/svg/.test(x)) resim = true;   // gömülü SVG yalnız ince süs örgüsü
    }
    const b = { e, kat, kirpar: /^(HTML|BODY)$/.test(e.tagName) || cs.overflowX !== "visible" || cs.overflowY !== "visible", op: +cs.opacity, sabit: cs.position === "fixed", resim, dolu: kat.some((k) => k.every((r) => r[3] >= .99)) };
    onb.set(e, b); return b;
  }
  const gorunur = (e) => { for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.display === "none" || +s.opacity === 0) return false; } return e.checkVisibility() && getComputedStyle(e).visibility !== "hidden"; };   // checkVisibility: kapalı <details> içi
  // Üst öğenin zemini, yazı onun kutusundan taşıyorsa (çubuğun altındaki etiket) yazının altında değildir; kaydırılan/kırpan kutudan yazı taşamaz
  const altinda = (b, r) => { const q = b.e.getBoundingClientRect(), x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2; return b.kirpar || (x >= q.left - 1 && x <= q.right + 1 && y >= q.top - 1 && y <= q.bottom + 1) ? b : { ...b, kat: [], dolu: false, resim: false }; };
  // Ekranı kaplayan pencere perdesi açıkken yalnız pencerenin içi görünür; arkadaki ekran kendi adımında ölçülür
  const perde = [...document.querySelectorAll("body *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width >= innerWidth * .95 && r.height >= innerHeight * .95 && getComputedStyle(e).position === "fixed" && bilgi(e).kat.length && gorunur(e); }).pop();
  function ciftler(zincir, y) {   // [yazı, zemin] renk çiftleri: her katmanın her rengi, üst üste
    const n = zincir.length, m = zincir.findIndex((b) => b.op < 1); let s = 0, taban = [[255, 255, 255]];
    for (let i = 0; i < n && (m < 0 || i < m); i++) if (zincir[i].dolu) s = i;
    zincir.forEach((b, i) => { if (b.sabit && i > s && (m < 0 || i <= m)) { s = i; taban = [[255, 255, 255], [0, 0, 0]]; } });   // sabit katman her şeyin üstüne gelebilir
    const git = (i, p) => {
      let z = [p]; for (const k of zincir[i].kat) z = tekil(z.flatMap((a) => k.map((u) => kar(u, a))));
      let c = i === n - 1 ? z.map((b) => [kar(y, b), b]) : z.flatMap((b) => git(i + 1, b));
      if (zincir[i].op < 1) c = c.map(([t, b]) => [karis(t, p, zincir[i].op), karis(b, p, zincir[i].op)]);
      return c;
    };
    return taban.flatMap((p) => git(s, p));
  }
  const cizimler = [...document.querySelectorAll("img, canvas, video, svg")].filter((e) => !e.parentElement.closest("svg") && gorunur(e)).map((e) => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width > 40 && r.height > 40);
  function cizimUstu(el, r) {   // yazının altında (kardeş) fotoğraf/tuval/çizim var ve arada dolu zemin yok mu
    if (el.closest("svg")) return true;
    for (const [c, q] of cizimler) {
      if (el.contains(c)) continue;
      const en = Math.min(r.right, q.right) - Math.max(r.left, q.left), boy = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
      if (en <= 0 || boy <= 0 || en * boy < r.width * r.height * .25) continue;
      let dolu = false; for (let e = el; e && !e.contains(c); e = e.parentElement) if (altinda(bilgi(e), r).dolu) { dolu = true; break; }
      if (!dolu) return true;
    }
    return false;
  }
  const ETK = "button, a[href], summary, input, select, textarea, [role=button], [tabindex]", sorun = [], piksel = [], gorulen = new Set(); let olculen = 0;
  document.querySelectorAll("[data-okz]").forEach((e) => e.removeAttribute("data-okz"));
  function olc(el, t, cs, ek = "") {
    const yazi = t.replace(/\p{Emoji_Presentation}|\p{Emoji}\uFE0F|[\s\u200d]/gu, ""); if (!yazi) return;   // renkli emoji yazı rengini kullanmaz
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || r.right + scrollX <= 0 || !gorunur(el) || (perde && !perde.contains(el)) || (kok && !el.closest(kok)) || (durum && !el.closest(ETK))) return;
    const svg = el.closest("svg"), boya = svg ? cs.fill : cs.color, y = renkler(boya)[0];
    const px = parseFloat(cs.fontSize) * (svg && el.getScreenCTM ? el.getScreenCTM().a : 1), esik = px >= 24 || (+cs.fontWeight >= 700 && px >= 18.66) ? 3 : 4.5;
    const k = { yazi: (ek + t).slice(0, 60), esik, renk: boya, sinif: el.tagName.toLowerCase() + "." + (el.getAttribute("class") || "").slice(0, 40) };
    if (!y) { sorun.push({ ...k, oran: 0, zemin: "yazı rengi çözülemedi" }); return; }
    if (y[3] === 0) return;
    olculen++;
    const zincir = []; for (let e = el, q = r; e; e = e.parentElement) { const b = bilgi(e); zincir.unshift(altinda(b, q)); if (b.kirpar) q = e.getBoundingClientRect(); }   // kırpan kutunun üstündekiler kutuya göre bakılır (kayan yazı)
    if (cizimUstu(el, r) || zincir.some((b, i) => b.resim && !zincir.slice(i + 1).some((x) => x.dolu))) {
      const op = zincir.reduce((o, b) => o * b.op, 1); el.setAttribute("data-okz", piksel.length); piksel.push({ ...k, y: [y[0], y[1], y[2], y[3] * op] }); return;
    }
    let kotu = null; for (const [a, b] of ciftler(zincir, y)) { const o = oranla(a, b); if (!kotu || o < kotu[0]) kotu = [o, b]; }
    if (kotu[0] < esik) sorun.push({ ...k, oran: +kotu[0].toFixed(2), zemin: `rgb(${kotu[1].map(Math.round)})` });
  }
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = w.nextNode());) {
    const t = n.textContent.trim(), el = n.parentElement;
    if (!t || !el || gorulen.has(el) || /^(SCRIPT|STYLE|OPTION|TITLE|TEXTAREA)$/i.test(el.tagName)) continue;
    gorulen.add(el); olc(el, t, getComputedStyle(el));
  }
  for (const el of document.querySelectorAll("input, textarea, select")) {
    if (/^(checkbox|radio|range|color|file|hidden|button)$/.test(el.type)) continue;
    const v = el.tagName === "SELECT" ? el.selectedOptions[0]?.textContent.trim() : el.value;
    if (v) olc(el, v, getComputedStyle(el), "[değer] ");
    if (el.placeholder) { const ps = getComputedStyle(el, "::placeholder"); olc(el, el.placeholder, { color: ps.color, fontSize: ps.fontSize, fontWeight: ps.fontWeight }, "[ipucu] "); }
  }
  for (const el of document.querySelectorAll("body *")) for (const p of ["::before", "::after"]) {
    const cs = getComputedStyle(el, p), m = /^"(.*[\p{L}\p{N}].*)"$/u.exec(cs.content); if (m) olc(el, m[1], cs, `[${p}] `);
  }
  for (const el of document.querySelectorAll("li")) {   // madde işareti ve sıra numarası
    const ls = getComputedStyle(el), m = getComputedStyle(el, "::marker"); if (ls.display !== "list-item" || (ls.listStyleType === "none" && /^(normal|none)$/.test(m.content))) continue;
    olc(el, /^"/.test(m.content) ? m.content.slice(1, -1) : ls.listStyleType, m, "[::marker] ");
  }
  // Klavye odağı: dokunulabilen her öğede görünür bir işaret olmalı; kendi çizdiğimiz çerçeve arkasındaki zemine göre en az 3:1
  const iz = (cs) => [cs.backgroundColor, cs.backgroundImage, cs.boxShadow, cs.borderColor, cs.color].join("|");
  if (durum !== "hover") for (const el of document.querySelectorAll(ETK)) {
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || !gorunur(el) || (perde && !perde.contains(el)) || (kok && !el.closest(kok)) || el.closest("#dilSoru")) continue;   // dil sorusu odağı kendi boyar (ilk düğme çerçeveli)
    const cs = getComputedStyle(el); if (!durum) { (window.__iz ||= new WeakMap()).set(el, iz(cs)); continue; }
    const k = { yazi: "[odak] " + (el.getAttribute("aria-label") || el.textContent.trim() || el.id).slice(0, 50), esik: 3, renk: cs.outlineColor, sinif: el.tagName.toLowerCase() + "." + (el.getAttribute("class") || "") };
    if (cs.outlineStyle === "none" || cs.outlineWidth === "0px") { if (window.__iz?.get(el) === iz(cs)) sorun.push({ ...k, oran: 0, zemin: "odak işareti yok" }); continue; }
    if (cs.outlineStyle === "auto") continue;   // tarayıcının kendi çift renkli çerçevesi
    const zincir = []; for (let e = parseFloat(cs.outlineOffset) < 0 ? el : el.parentElement; e; e = e.parentElement) zincir.unshift(bilgi(e));
    if (zincir.some((b, i) => b.resim && !zincir.slice(i + 1).some((x) => x.dolu))) continue;
    let kotu = null; for (const [a, b] of ciftler(zincir, renkler(cs.outlineColor)[0])) { const o = oranla(a, b); if (!kotu || o < kotu[0]) kotu = [o, b]; }
    if (kotu[0] < 3) sorun.push({ ...k, oran: +kotu[0].toFixed(2), zemin: `rgb(${kotu[1].map(Math.round)})` });
  }
  return { olculen, sorun, piksel };
}"""
PIKSEL = r"""async ([cekim, kutular, liste]) => {
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2]); };
  const oku = async (k) => { const im = new Image(); im.src = "data:image/png;base64," + k; await im.decode(); const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0); return x; };
  const sonuc = [], ac = []; for (const c of cekim) ac.push(await Promise.all(c.map(oku)));
  for (let i = 0; i < liste.length; i++) {
    if (!kutular[i]) { sonuc.push(null); continue; }
    const [n, ...q] = kutular[i], [m, d] = ac[n].map((x) => x.getImageData(...q).data), y = liste[i].y, o = [], mor = (p, j) => Math.abs(p[j] - 255) + p[j+1] + Math.abs(p[j+2] - 255);
    for (let j = 0; j < d.length; j += 4) { if (mor(d, j) - mor(m, j) < 120) continue; const b = [d[j], d[j+1], d[j+2]], a = lum([0,1,2].map((k) => y[k]*y[3] + b[k]*(1-y[3]))), z = lum(b); o.push([(Math.max(a, z) + .05) / (Math.min(a, z) + .05), b]); }
    o.sort((p, q) => p[0] - q[0]); sonuc.push(o[Math.floor(o.length * .1)]);
  }
  return sonuc;
}"""


# yazı bir kez parlak mor (hangi piksellere bastığı), bir kez saydam (altında ne var) çekilir; sabit/yapışkan parçalar kendi yazıları ölçülmüyorsa gizlenir
GIZLE = "[data-okz], [data-okz] * { color: var(--okz) !important; fill: var(--okz) !important; text-shadow: none !important } :root { --okz: #f0f } " + \
    ", ".join(f"{s}:not([data-okz]):not(:has([data-okz]))" for s in ("#toast", ".rh-kart", ".ticker", "#oynatici", ".tm-bar-ust")) + " { visibility: hidden !important } .app > .band { position: static !important }"


class Olcum:
    def __init__(self, dil, boy, tema):
        self.dil, self.boy, self.tema, self.sorun, self.say = dil, boy, tema, [], collections.Counter()
        self.ad = f"{dil} {tema} {boy[0]}x{boy[1]}"

    def ekle(self, ekran, yazi, zemin): self.sorun.append((ekran, dict(yazi=yazi, oran=0, esik=1, renk="", zemin=zemin, sinif="")))

    def olc(self, pg, ekran, en_az, sart, kok=None, f=None):
        """sart: görünür olması gereken seçici (ekran/pencere gerçekten açıldı mı). kok: yalnız bu öğenin içi sayılır. en_az: en az kaç yazı. f: çerçeve (iframe)."""
        ana = f is None; f = f or pg.main_frame
        pg.wait_for_timeout(120)
        if not f.locator(sart).first.is_visible(): self.ekle(ekran, "EKRAN AÇILMADI", sart); return
        if os.environ.get("KARE"):
            pg.screenshot(path=os.path.join(os.environ["KARE"], "".join(c if c.isalnum() else "-" for c in f"{self.ad} {ekran}") + ".png"))
        n = self.gecis(pg, f, ekran, kok, "")
        self.say[ekran] += n
        if n < en_az: self.ekle(ekran, "EKRAN ÖLÇÜLEMEDİ", f"{n} yazı, en az {en_az} bekleniyordu")
        if not ana: return
        f.evaluate("(kok) => document.querySelectorAll('button, a[href], summary, input, select, textarea, [role=button], [tabindex]').forEach((e) => e.toggleAttribute('data-dk', e.checkVisibility() && (!kok || !!e.closest(kok))))", kok)
        c = pg.context.new_cdp_session(pg)   # düğmelerin fare üstü ve klavye odağı: tarayıcıya durum zorla verilir, bütün düğmeler birden
        c.send("DOM.enable"); c.send("CSS.enable"); kk = c.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
        ogeler = c.send("DOM.querySelectorAll", {"nodeId": kk, "selector": "[data-dk]"})["nodeIds"]
        for durum, sinif in (("hover", ["hover"]), ("focus", ["focus", "focus-visible"])):
            for i in ogeler:
                try: c.send("CSS.forcePseudoState", {"nodeId": i, "forcedPseudoClasses": sinif})
                except Exception: pass   # bu arada yeniden çizilen öğe
            self.gecis(pg, f, f"{ekran} [{'fare üstü' if durum == 'hover' else 'odak'}]", kok, durum)
        c.send("CSS.disable"); c.detach()

    def cek(self, pg):   # 3B sahnenin sürekli çizimi yavaş makinede ekran çekimini bekletir: çekim boyunca durur
        for f in pg.frames: f.evaluate("window.__dur && __dur()")
        try: return pg.screenshot()
        finally:
            for f in pg.frames: f.evaluate("window.__devam && __devam()")

    def gecis(self, pg, f, ekran, kok, durum):
        s = f.evaluate(JS, [kok, durum]); sorun = s["sorun"]
        if s["piksel"]:
            stil = f.add_style_tag(content=GIZLE); renk = lambda c: f.evaluate("c => document.documentElement.style.setProperty('--okz', c)", c)
            kalan = list(range(len(s["piksel"]))); neden = {}
            for zorla in (False, True):   # önce aynı kaydırma konumundakiler tek çekimi paylaşır; tutmayan tek tek ortaya kaydırılıp yeniden ölçülür
                cekim, kutular = [], []
                for i in kalan:
                    try:
                        e = f.query_selector(f'[data-okz="{i}"]'); k = e.bounding_box()
                        if zorla or not cekim or k["x"] < 0 or k["y"] < 0 or k["x"] + k["width"] > self.boy[0] or k["y"] + k["height"] > self.boy[1]:
                            e.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })"); k = e.bounding_box(); cift = []
                            for c in ("#f0f", "transparent"): renk(c); cift.append(base64.b64encode(self.cek(pg)).decode())
                            cekim.append(cift)
                        x, y = max(0, int(k["x"])), max(0, int(k["y"])); en, by = min(self.boy[0], int(k["x"] + k["width"]) + 1) - x, min(self.boy[1], int(k["y"] + k["height"]) + 1) - y
                        kutular.append([len(cekim) - 1, x, y, en, by] if en >= 1 and by >= 1 else None)
                    except Exception as h: kutular.append(None); neden[i] = str(h).split("\n")[0][:120]   # ölçülürken yeniden çizilen öğe ya da çekilemeyen ekran
                sonuc = pg.evaluate(PIKSEL, [cekim, kutular, [s["piksel"][i] for i in kalan]])
                for i, r in zip(kalan, sonuc):
                    k = s["piksel"][i]
                    if zorla and r and r[0] < k["esik"]: sorun.append({**k, "oran": round(r[0], 2), "zemin": f"görsel rgb({','.join(map(str, r[1]))})"})
                kalan = [i for i, r in zip(kalan, sonuc) if not r or (not zorla and r[0] < s["piksel"][i]["esik"])]
                if not kalan: break
            for i in kalan: self.ekle(ekran, "YAZI ÖLÇÜLEMEDİ", s["piksel"][i]["yazi"] + (f" ({neden[i]})" if i in neden else ""))   # başka öğenin altında kalmış ya da ölçülürken kaldırılmış
            stil.evaluate("e => { e.remove(); document.documentElement.style.removeProperty('--okz') }")
        for x in sorun: self.sorun.append((ekran, x))
        return s["olculen"]


# Mağaza uygulamasının kabuğu yerine geçen taklit (hiçbir şey dışarı gitmez)
KABUK = """window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'ios', Plugins: {
  Preferences: { get: async () => ({ value: null }), set: async () => {}, remove: async () => {} }, Share: { share: async () => {} }, InAppReview: { requestReview: async () => {} },
  LocalNotifications: { addListener() {}, getPending: async () => ({ notifications: [] }), checkPermissions: async () => ({ display: 'denied' }), requestPermissions: async () => ({ display: 'denied' }) } } };"""
# Denetim tarayıcısında mp3 çözücü olmayabilir: çalar taklidi, oynatıcı çubuğu gerçek akıştaki gibi açık kalsın
CALAR = """window.Audio = function () { return Object.assign(new EventTarget(), { paused: true, duration: 100, currentTime: 40, volume: 1, src: '', load() {}, setAttribute() {}, removeAttribute() {},
  play() { this.paused = false; setTimeout(() => { this.onplay && this.onplay(); this.ontimeupdate && this.ontimeupdate(); }); return Promise.resolve(); }, pause() { this.paused = true; this.onpause && this.onpause(); } }); };"""
# Sayfanın çizim döngüsünü (requestAnimationFrame) ekran çekilirken durdurur; readPixels bekleyen kareleri bitirtir
DURDUR = """(() => { const asil = requestAnimationFrame.bind(window); let dur = false, kuyruk = [];
  window.requestAnimationFrame = (f) => asil((t) => dur ? kuyruk.push(f) : f(t)); window.__dur = () => { dur = true; document.querySelectorAll('canvas').forEach((c) => { const g = c.getContext('webgl2'); if (g) g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); }); }; window.__devam = () => { dur = false; kuyruk.splice(0).forEach((f) => window.requestAnimationFrame(f)); }; })();"""
# Tuvale yazılan her yazı, yazılmadan hemen önce altındaki piksellere göre ölçülür (en kötü %10'luk dilim)
TUVAL = """(() => { const P = CanvasRenderingContext2D.prototype, asil = P.fillText, bol = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), S = window.__tuval = { say: 0, sorun: {} };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2]); };
  P.fillText = function (yazi, x, y, ...k) {
    const t = String(yazi).replace(/\\p{Emoji_Presentation}|\\p{Emoji}\\uFE0F|[\\s\\u200d]/gu, ''), W = this.canvas.width, H = this.canvas.height;
    if (t && typeof this.fillStyle === 'string' && W > 40) {
      const m = this.measureText(yazi), M = this.getTransform(), X0 = Math.max(0, Math.floor(M.e + x - m.actualBoundingBoxLeft)), X1 = Math.min(W, Math.ceil(M.e + x + m.actualBoundingBoxRight)), Y0 = Math.max(0, Math.floor(M.f + y - m.actualBoundingBoxAscent)), Y1 = Math.min(H, Math.ceil(M.f + y + m.actualBoundingBoxDescent));
      if (X1 > X0 && Y1 > Y0) {
        bol.clearRect(0, 0, 1, 1); bol.fillStyle = this.fillStyle; bol.fillRect(0, 0, 1, 1); const r = bol.getImageData(0, 0, 1, 1).data, a = r[3] / 255 * this.globalAlpha, d = this.getImageData(X0, Y0, X1 - X0, Y1 - Y0).data, o = [];
        for (let i = 0; i < d.length; i += 4 * 37) { const s = d[i+3] / 255, z = [0,1,2].map((j) => d[i+j] * s), l = lum([0,1,2].map((j) => r[j]*a + z[j]*(1-a))), b = lum(z); o.push([(Math.max(l, b) + .05) / (Math.min(l, b) + .05), z.map(Math.round)]); }
        o.sort((p, q) => p[0] - q[0]); const [oran, zemin] = o[Math.floor(o.length * .1)]; S.say++;
        if (oran < 4.5) S.sorun[this.fillStyle + zemin] = { yazi: '[tuval] ' + String(yazi).slice(0, 50), oran: +oran.toFixed(2), esik: 4.5, renk: this.fillStyle, zemin: `rgb(${zemin})`, sinif: this.font };
      }
    }
    return asil.call(this, yazi, x, y, ...k);
  }; })();"""


DURGUN = "*, *::before, *::after { transition: none !important; animation: none !important }"   # yarı saydam geçişteyken ölçülmesin
SONHAL = "*, *::before, *::after { transition: none !important; animation-duration: 0s !important; animation-delay: 0s !important; animation-iteration-count: 1 !important } #mRev .gl, #mName .nt { animation: none !important }"   # yazı canlandırmayla beliriyorsa: son hâli


def sayfa(o, b, yol="/index.html", saat="2026-12-24T14:10:00+03:00", dil=True, kabuk=True, ipucu=False, tuval=False, calar=True, stil=DURGUN):
    ctx = b.new_context(viewport={"width": o.boy[0], "height": o.boy[1]}, locale="tr-TR" if o.dil == "tr" else "en-GB", timezone_id="Europe/Istanbul", service_workers="block")
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith((ADRES, "data:", "blob:")) else r.abort())
    ctx.add_init_script("if (!localStorage.na_tema) { localStorage.na_tema = '%s'; %s %s }" % (o.tema, f"localStorage['mranduv.dil'] = '{o.dil}';" if dil else "", "" if ipucu else "localStorage['nr.rehber'] = JSON.stringify({ gor: { metin: 1 }, kapali: true });"))
    ctx.add_init_script(DURDUR)
    if calar: ctx.add_init_script(CALAR)
    if kabuk: ctx.add_init_script(KABUK)
    if tuval: ctx.add_init_script(TUVAL)
    pg = ctx.new_page(); pg.clock.install(time=saat)
    pg.on("pageerror", lambda e: o.ekle("sayfa hatası", str(e)[:200], ""))
    pg.goto(ADRES + yol)
    pg.add_style_tag(content=stil)
    return ctx, pg, lambda s: (pg.evaluate("async () => { " + s + " }"), pg.wait_for_timeout(150))


def uygulama(o, b):
    ctx, pg, js = sayfa(o, b); m = lambda ad, n, sart, kok=None: o.olc(pg, ad, n, sart, kok)
    pg.wait_for_selector("#list .tcard"); pg.wait_for_selector("#dinleKart:not([hidden])"); pg.evaluate("document.fonts.ready")
    sekme = lambda s: js(f"document.querySelector('#tabs [data-tab={s}]').click()")
    m("metinler", 60, "#p-metin.on .daily"); js("document.querySelector('#kinds [data-k=ozgun]').click()"); m("metinler, süzgeç", 40, "#kinds .on[data-k=ozgun]")
    js("document.querySelector('#kinds button').click()"); pg.fill("#q", "sakarya"); m("arama", 25, "#list .tcard"); pg.fill("#q", "zzzz"); m("arama, sonuç yok", 15, "#list .empty"); pg.fill("#q", "")
    sekme("kayit"); m("kaydedilenler, boş", 10, "#p-kayit #saveHint")
    sekme("dinle"); m("dinle", 60, "#p-dinle .dn-hepsi"); js("Dinle.hepsi()"); m("dinle, çalarken", 60, "#p-dinle .dn-sat.on"); m("oynatıcı", 5, "#oynatici", "#oynatici"); js("document.querySelector('[data-oy=oynat]').click()"); m("oynatıcı, duraklatılmış", 5, "#oynatici", "#oynatici")
    js("Dinle.durdur()"); sekme("kesfet"); pg.fill("#myName", "Ayşe"); js("document.querySelectorAll('#p-kesfet details').forEach((d) => d.open = true)"); m("keşfet", 150, "#p-kesfet .kf-bildirim")
    js("NA.state.corpus.bugun = { gun: NA.tarihteBugun().key, url: 'https://tr.wikipedia.org/', items: [{ yil: 1919, metin: 'Deneme olay', tur: 'olay', ozel: true }, { yil: 1930, metin: 'Deneme olay', tur: 'olay' }] }; NA.state.listeners.forEach((f) => f(NA.state))")
    m("keşfet, tarihte bugün", 60, "#bugunBox .ozel")
    sekme("kadro"); m("kadro", 45, "#p-kadro .god"); sekme("kron"); m("kronoloji", 80, "#p-kron .tl"); sekme("ayar"); m("ayarlar", 30, "#p-ayar .ay-sat")
    js("document.querySelector('.ay-sat.sil').click(); if (SesAyar.konusma()) document.querySelectorAll('[data-rh=konusma]')[0]"); m("ayarlar, silme onayı", 30, ".ay-sat.sil.onay"); js("document.querySelector('.ay-sat[data-rh=grafik]').click()")
    # okuyucu: her metin türü (başlık rengi türe göre), çalarken ve kayıtlıyken; Wikipedia özeti sunucudan gelmiş gibi
    js("const x = NA.metinler()[0]; x.live = { ...x.live, wiki: { lang: 'tr', extract: 'Deneme özeti.', url: 'https://tr.wikipedia.org/' } }; const k = NA.kadro()[0]; k.live = { wiki: x.live.wiki }")
    for i, t in enumerate(pg.evaluate("[...new Map(NA.metinler().map((m) => [m.tur, m.id])).values(), NA.metinler()[0].id]")):
        js(f"document.dispatchEvent(new CustomEvent('dinle:ac', {{ detail: '{t}' }}))"); m(f"okuyucu {t}", 20, "#sheet .reader", "#sheet")
        if i < 2: js(f"document.querySelector('#sheet [data-save]').click(); Dinle.cal('{t}')"); m(f"uyarı {t}", 1, "#toast.on", "#toast"); m(f"okuyucu {t}, kayıtlı ve çalıyor", 20, "#sheet .sh-actions", "#sheet")
        js("document.querySelector('#sheet').close(); Dinle.durdur()")
    sekme("kayit"); m("kaydedilenler", 15, "#saved .tcard"); m("metinler, kayıtlı", 15, "#saved .star")
    for k in pg.evaluate("NA.kadro().map((k) => k.id)"):
        js(f"document.querySelector('[data-g={k}]').click()"); m(f"kadro {k}", 4, "#sheet .sh-body h4", "#sheet"); js("document.querySelector('#sheet').close()")
    js("NR.nasil()"); m("yardım", 30, "#sheet .rh-liste", "#sheet"); js("document.querySelector('#sheet').close(); Vitrin.ac()"); m("vitrin", 20, ".vtPerde .vtKart", ".vtPerde"); js("Vitrin.kapat()")
    js("NR.bolumBitti({ romen: 'I', baslik: 'Deneme' })"); pg.wait_for_timeout(700); m("kutlama ve puan", 5, ".rh-basari [data-rh=puan]", ".rh-basari")
    js("localStorage['nr.puan'] = JSON.stringify({ n: 2, tamam: true }); NR.bolumBitti({ romen: 'I', baslik: 'Deneme' })"); pg.wait_for_timeout(700); m("kutlama", 4, ".rh-basari [data-rh=bpaylas]", ".rh-basari"); js("document.querySelector('[data-rh=sonra]').click()")
    # Tam Metin
    sekme("tam"); pg.wait_for_selector("#p-tam .tm-kapak"); m("tam metin, içindekiler", 60, "#tmBolum summary"); js("NA.tamAc('1-1')"); pg.wait_for_selector(".tm-oku")
    for i in range(8):   # A− A+: 14 pikselden 28'e her yazı boyu
        if i == 0: js("for (let k = 0; k < 8; k++) document.querySelector('[data-boyut=\"-1\"]').click()")
        else: js("document.querySelector('[data-boyut=\"1\"]').click()")
        m(f"tam metin, {14 + 2 * i} piksel", 12, f".tm-oku[style*='{14 + 2 * i}px']")
    js("NA.tamAc('1-2')"); m("tam metin, belge bağlantısı", 12, ".tm-oku .vs")
    js("document.querySelector('.tm-oku').insertAdjacentHTML('beforeend', '<h4>Ara başlık</h4><ol class=\"tm-not\"><li>Dipnot</li></ol>')"); m("tam metin, ara başlık ve dipnot", 12, ".tm-not")   # biçimi var, bugünkü metinde örneği yok
    for k in ("15-11", "20-330"): js(f"NA.tamAc('{k}')"); m(f"tam metin, kısım {k}", 8, ".tm-oku h2")
    m("tam metin, son", 8, ".tm-son"); js("document.querySelector('[data-tam-geri]').click(); document.querySelector('.tm-b').open = true; document.querySelector('.tm-b:last-child').open = true"); m("tam metin, okunanlar", 100, ".tm-k .ok")
    pg.fill("#tmQ", ARANAN[o.dil]); pg.wait_for_selector(".tm-sonuc button"); m("tam metin, arama", 40, ".tm-sonuc mark"); js("document.querySelector('.tm-sonuc button').click()"); m("tam metin, aranan yer", 10, ".tm-oku .hedef mark")
    js("document.querySelector('[data-tam-geri]').click()"); pg.fill("#tmQ", "zzzzz"); pg.wait_for_timeout(400); m("tam metin, sonuç yok", 5, "#tmSonuc .hint"); ctx.close()


def digerleri(o, b):
    ctx, pg, js = sayfa(o, b, dil=False); m = lambda ad, n, sart, kok=None: o.olc(pg, ad, n, sart, kok)
    pg.wait_for_selector("#dilSoru"); m("dil sorusu", 4, "#dilSoru button", "#dilSoru"); ctx.close()
    ctx, pg, js = sayfa(o, b, ipucu=True); pg.wait_for_selector(".rh-kart")
    for k in ("metin", "okuyucu", "salon", "tam", "kesfet", "kadro", "kron", "kayit", "ayar"):
        if k != "metin": js(f"NR.ipucu('{k}')")
        m(f"ipucu {k}", 5, f".rh-kart[data-ekran={k}]", ".rh-kart"); js("document.querySelector('[data-rh=tamam]').click()")
    ctx.close()
    for ad, gun, sart in (("bayram", "2026-10-29", "milli"), ("10 Kasım", "2026-11-10", "anma")):
        ctx, pg, js = sayfa(o, b, saat=gun + "T10:00:00+03:00"); pg.wait_for_selector("#list .tcard"); m("gün: " + ad, 60, f"html[data-bayram-tur={sart}] .bayram-serit"); ctx.close()
    # sunuculu web görünümü: yayın bağlantısı, gündem, haber eşleşmeleri, kaynak durumu
    ctx, pg, js = sayfa(o, b, kabuk=False); pg.wait_for_selector("#list .tcard"); m("web, metinler", 60, ".tab-yayin")
    js("""Object.assign(NA.state.corpus, { demo: true, esle: [{ haber: { source: 'Kaynak', time: Date.now() / 1000 - 900, title: 'Deneme başlık' }, soz: 'Deneme', kaynak: 'Nutuk', yil: 1927 }] });
      NA.state.news = { items: [{ source: 'Kaynak', time: Date.now() / 1000 - 900, title: 'Deneme haber', link: 'https://example.com', summary: 'Özet' }], health: [{ ok: true, name: 'Kaynak', count: 3 }, { ok: false, name: 'Kaynak', err: 'hata' }] };
      NA.state.listeners.forEach((f) => f(NA.state)); document.querySelector('.health').open = true; document.querySelector('#tabs [data-tab=kron]').click()""")
    m("web, gündem", 80, "#news .art"); js("document.querySelector('#tabs [data-tab=kesfet]').click()"); m("web, bugün ve Gazi", 60, "#esleList .tcard"); ctx.close()


def yayin(o, b):   # OBS görünümü (?yayin=1) hep 1920x1080 çizilir; saat durdurulur ki mesaj ölçülürken değişmesin. Yanında yayın paneli.
    boy, o.boy = o.boy, (1920, 1080)
    try:
        ctx, pg, js = sayfa(o, b, "/index.html?yayin=1&sayfa=1.5", kabuk=False, calar=False, stil=SONHAL); m = lambda ad, n, sart, kok=None: (js("document.querySelectorAll('html, body, #mgr, #mgr *').forEach((e) => { if (e.scrollLeft) e.scrollLeft = 0; })"), o.olc(pg, "yayın, " + ad, n, sart, kok))
        pg.wait_for_selector("#mgr .m-article"); pg.evaluate("document.fonts.ready"); pg.clock.pause_at("2026-12-24T15:00:00+03:00")
        gonder = lambda x: js("window.__k = (window.__k || 0) + 1; __veri(); NA.state.canli = { isimler: [], ...(%s) }; NA.state.listeners.forEach((f) => f(NA.state))" % x)
        komut = lambda ad: gonder("{ komut: { id: __k, ad: '%s' } }" % ad)
        js("""window.__veri = () => { const C = NA.state.corpus, t = Date.now() / 1000 - 900; Object.assign(C, { demo: true, esle: [{ id: 'e1', haber: { source: 'Kaynak', time: t, title: 'Deneme başlık' }, soz: 'Deneme', kaynak: 'Nutuk', yil: 1927, kopru: 'Deneme' }],
          sayfa: [{ title: 'Nutuk', para: 'Deneme cümlesi. İkinci deneme cümlesi.', url: 'https://example.com' }],
          dogrumu: ['belgesiz', 'tartismali', 'belgeli'].map((h) => ({ soz: 'Deneme', nerede: 'Deneme', kanit: 'Deneme', tarihci: 'Deneme', kisaca: 'Deneme', hukum: h })) });
          for (const x of C.metinler) x.live = { vk: { ok: true, esles: 1, toplam: 2 }, wiki: { thumb: 'icon.svg' } }; NA.state.news = { items: [{ id: 'n1', source: 'Kaynak', time: t, title: 'Deneme haber', summary: 'Özet', link: 'https://example.com', key: 'deneme' }], health: [] }; }""")   # dakikada bir yenilenen arşivin üstüne deneme verisi
        gonder("{}"); komut("yok"); gorulen = set()
        for _ in range(60):   # her mesaj türü bir kez: alarm perdesi, sonra bütün satırları inmiş mesaj ve kartı
            tur = pg.evaluate("document.querySelector('#mgr').classList.contains('ix-on') ? '' : document.querySelector('.m-row.cur .m-kind').textContent.trim()")
            if tur and tur not in gorulen:
                gorulen.add(tur); komut("alarm")
                if pg.locator("#mRev .gl").is_visible(): m(f"alarm {tur}", 3, "#mRev .gl", "#mRev")
                for _ in range(150):
                    pg.clock.run_for(1000)
                    if pg.evaluate("!document.querySelector('#mLines') || document.querySelector('#mLines').classList.contains('end')"): break
                m(f"mesaj {tur}", 60, "#mMsg .m-article")
            komut("sonraki")
        if len(gorulen) < 13: o.ekle("yayın", "MESAJ TÜRÜ EKSİK", f"{len(gorulen)} tür: {', '.join(sorted(gorulen))}")
        pg.clock.run_for(8000); m("takvim şeridi", 8, "#mCal .m-mk", "#mCal"); js("document.querySelector('#mSes').hidden = false"); m("seslendiren notu", 1, "#mSes", "#mSes"); js("document.querySelector('#mSes').hidden = true")
        for ad in ("dogrumu", "dogrumu", "dogrumu", "harita", "bugun", "isim", "kadro", "oylama", "vecize", "sayfa", "kronoloji", "terimler", "devrimler", "gundem", "abone"):
            komut("sahne:" + ad); kart = {"dogrumu": ".ef", "harita": ".mp", "bugun": ".tb", "isim": ".nm", "kadro": ".pn", "oylama": ".pl", "vecize": ".as", "sayfa": ".sy", "kronoloji": ".kr", "terimler": ".is", "devrimler": ".il", "gundem": ".nw", "abone": ".ab"}[ad]
            m("sahne " + ad + (" " + pg.evaluate("document.querySelector('.ef-stamp').textContent") if ad == "dogrumu" else ""), 5, "#mIx " + kart, "#mIx")
        gonder("{ isimler: [{ id: 5, ad: 'Ayşe' }], oylama: { id: 1, kalan: 100, oy: [2, 1], kazanan: null, secenekler: NA.metinler().slice(0, 2).map((x) => x.id) } }"); m("isim kartı", 3, "#mName .nt", "#mName"); komut("sonraki")
        gonder("{ oylama: { id: 1, kalan: 100, oy: [2, 1], kazanan: null, secenekler: NA.metinler().slice(0, 2).map((x) => x.id) } }"); m("oylama şeridi", 4, "#mPoll", "#mPoll")
        komut("sahne:isim"); js("NA.state.corpus = null; NA.state.listeners.forEach((f) => f(NA.state))"); m("yükleniyor notu", 1, "#mNote.stale", "#mNote"); ctx.close()
    finally: o.boy = boy
    ctx, pg, js = sayfa(o, b, "/panel.html", kabuk=False); pg.wait_for_selector("#o1 option", state="attached"); pg.clock.pause_at("2026-12-24T15:00:00+03:00")
    for i, d in enumerate(("bağlı", "hata", "bekliyor")):
        js("NA.state.canli = { yt: { durum: '%s', not: 'Deneme' }, isimler: [{ id: 1, ad: 'Ayşe', kaynak: 'panel' }], oylama: { id: 1, kalan: %d, oy: [2, 1], kazanan: 0, secenekler: NA.metinler().slice(0, 2).map((x) => x.id) } }; NA.state.listeners.forEach((f) => f(NA.state)); document.querySelector('#adMsg').textContent = 'Deneme'" % (d, 100 if i else 0))
        o.olc(pg, f"yayın paneli, {d}", 30, ".nm button")
    ctx.close()


def tuval_topla(o, pg, ekran, en_az):
    t = pg.evaluate("() => { const t = window.__tuval, r = { say: t.say, sorun: Object.values(t.sorun) }; t.say = 0; t.sorun = {}; return r; }"); o.say[ekran] += t["say"]
    if t["say"] < en_az: o.ekle(ekran, "TUVAL ÖLÇÜLEMEDİ", f"{t['say']} yazı")
    for x in t["sorun"]: o.sorun.append((ekran, x))


def salon(o, b):
    ctx, pg, js = sayfa(o, b, "/salon/index.html?cekim=1", kabuk=False, tuval=True); m = lambda ad, n, sart, kok=None: o.olc(pg, "salon, " + ad, n, sart, kok)
    pg.wait_for_function("window.__salon && !document.querySelector('#yuk') && document.querySelector('#bolum option')", timeout=60000); m("giriş kartı", 10, "#basla", "#giris")
    js("const e = document.querySelector('#basla'), i = e.innerHTML; e.innerHTML = '<span class=\"yuk\" id=\"yuk\">Salon hazırlanıyor…</span>'; window.__eski = i"); m("yükleniyor", 10, "#yuk", "#giris"); js("__hataGoster('Deneme')"); m("yüklenemedi", 10, "#yuk .hata", "#giris"); js("document.querySelector('#basla').innerHTML = window.__eski")
    js("document.querySelector('#ipucu').remove = () => {}; document.querySelector('#basla').click()"); pg.wait_for_timeout(800); m("HUD", 10, "#ipucu"); tuval_topla(o, pg, "salon tuvali, perde ve panolar", 60)
    for ad, i, n in (("başlık", 0, 0), ("özgün söz", 0, 3), ("bölüm 9", 8, 2), ("son bölüm", 17, 4)): js(f"__salon.bolumAc({i}); __salon.ileri({n})"); tuval_topla(o, pg, "salon tuvali, " + ad, 4); m("bölüm " + ad, 8, "#bolum")
    js("document.querySelector('#oto').click(); document.querySelector('#dinle').click()"); m("oto ve dinle açık", 8, "#oto.on"); js("document.querySelector('#oto').click(); document.querySelector('#dinle').click(); const v = document.querySelector('#vr'); v.disabled = false; v.textContent = '🥽 VR\\'a gir'"); m("VR düğmesi açık", 8, "#vr:enabled")
    for i in range(5):
        js("window.__yazi = []; const P = CanvasRenderingContext2D.prototype; window.__asil = P.fillText; P.fillText = function (...a) { __yazi.push(a[0]); return __asil.apply(this, a); }")
        js(f"__salon.kart({i})"); js("CanvasRenderingContext2D.prototype.fillText = __asil")
        if i == 1 and "HÂKİMİYET BİLÂKAYDÜŞART MİLLETİNDİR" not in pg.evaluate("__yazi"): o.ekle("salon, levha kartı", "ÖZGÜN SÖZÜN BÜYÜK HARFİ BOZUK", str(pg.evaluate("__yazi"))[:200])
        if i == 1:   # kart her iki yönde de ekrana sığar; açıkken döndürülünce de
            for en, boy, guvenli in ((*o.boy, 0), (*o.boy[::-1], 0), (844, 390, 0), (844, 390, 21), (667, 375, 0), (1280, 800, 0), (1920, 1080, 0), (*o.boy, 0)):   # guvenli: iPhone'un alt çizgisi
                js("document.querySelector('.alt').style.bottom = %s" % (f"'{12 + guvenli}px'" if guvenli else "''"))
                pg.set_viewport_size({"width": en, "height": boy}); pg.wait_for_function(f"innerWidth === {en}"); pg.wait_for_timeout(300); js("dispatchEvent(new Event('resize'))"); kart = pg.evaluate("__salon.kartEn()")
                if os.environ.get("KARE"): print(en, boy, guvenli, {a: round(v, 3) for a, v in kart.items()}); pg.screenshot(path=os.path.join(os.environ["KARE"], f"{o.dil}-kart-{en}x{boy}-{guvenli}.png"))
                if kart["en"] > 1: o.ekle("salon, hikâye kartı", "KART EKRANDAN TAŞIYOR", f"{en}x{boy}: {kart['en']:.2f}")
                if en > boy and (kart["alt"] > kart["cubuk"] or kart["ust"] < kart["bant"]): o.ekle("salon, hikâye kartı", "KART BANDIN YA DA ÇUBUĞUN ALTINDA", f"{en}x{boy}+{guvenli}: kart {kart['ust']:.0f}-{kart['alt']:.0f}, boş yer {kart['bant']:.0f}-{kart['cubuk']:.0f}")
        tuval_topla(o, pg, f"salon tuvali, hikâye {i + 1}", 8)
        if os.environ.get("KARE"): m(f"hikâye {i + 1}", 5, "#bolum")
        js("__salon.kapat()")
    js("__salon.bilek()"); tuval_topla(o, pg, "salon tuvali, bilek panosu", 5)
    js("__salon.tam()"); pg.wait_for_function("window.__tuval.say > 40", timeout=60000); tuval_topla(o, pg, "salon tuvali, tam metin", 40); m("tam metin açık", 3, "body.tam-acik #vr")
    for ad, xy in (("kısımlar", (300, 250)), ("okuma", (300, 270))): js(f"__salon.tamPx({xy[0]}, {xy[1]})"); tuval_topla(o, pg, "salon tuvali, tam metin " + ad, 12); m("tam metin " + ad, 3, "body.tam-acik #vr")
    js("__salon.tamPx(1350, 60); for (const h of '%s') __salon.tamTus(h)" % ARANAN[o.dil].upper())
    if o.dil == "en":   # I, i, ı ve İ hangi klavyeyle yazılırsa yazılsın aynı yeri bulur
        say = {h: pg.evaluate("(h) => { for (let i = 0; i < 28; i++) __salon.tamTus('Backspace'); for (const k of 's' + h + 'vas') __salon.tamTus(k); return __salon.tamSonuc(); }", h) for h in "iIıİ"}
        if not say["i"] or len(set(say.values())) > 1: o.ekle("salon, tam metin arama", "I/i/ı/İ AYNI SONUCU VERMİYOR", str(say))
        js("for (let i = 0; i < 28; i++) __salon.tamTus('Backspace'); for (const h of '%s') __salon.tamTus(h)" % ARANAN["en"].upper())
    tuval_topla(o, pg, "salon tuvali, tam metin arama", 40); m("tam metin arama", 3, "body.tam-acik #vr"); js("__salon.tamPx(300, 500)"); tuval_topla(o, pg, "salon tuvali, tam metin aranan yer", 12); ctx.close()


def uygulamada_salon(o, b):   # uygulamanın içindeki salon (iframe) ve temayla değişen "Uygulamaya dön" düğmesi
    ctx, pg, js = sayfa(o, b); pg.wait_for_selector("#list .tcard"); js("document.querySelector('#tabs [data-tab=salon]').click()"); pg.wait_for_selector("#salonKatman:not([hidden])")
    f = pg.query_selector("#salonCerceve").content_frame(); f.wait_for_function("!document.querySelector('#yuk') && document.querySelector('#bolum option')", timeout=60000); o.olc(pg, "uygulamada salon, giriş", 10, "#basla", "#giris", f)
    f.evaluate("document.querySelector('#ipucu').remove = () => {}; document.querySelector('#basla').click()"); pg.wait_for_timeout(500); o.olc(pg, "uygulamada salon, HUD", 8, ".geri-uyg", None, f)
    js("document.querySelector('#salonKatman').classList.add('yedek')"); o.olc(pg, "uygulamada salon, yedek düğme", 1, "#salonKapat", "#salonKapat"); ctx.close()


def kos(is_):
    o = Olcum(*is_)
    with sync_playwright() as p:
        yol = os.environ.get("CHROMIUM", "/opt/pw-browsers/chromium"); b = p.chromium.launch(args=["--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"], **({"executable_path": yol} if os.path.isfile(yol) else {}))
        for bolum in (uygulama, digerleri, uygulamada_salon) + ((salon,) if o.tema == TEMALAR[0] else ()) + ((yayin,) if o.boy == (390, 844) else ()):   # salonun kendisinin gece/gündüz teması yok, tek geçiş yeter; yayın görünümü ekran boyuna bağlı değil
            try: bolum(o, b)
            except Exception as e: o.ekle(bolum.__name__, "GEZİNTİ YARIDA KALDI", str(e)[:300])
        b.close()
    return o


class Sunucu(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, yol):
        yol = yol.split("?")[0].split("#")[0].lstrip("/"); d = os.path.join(KOK, "docs", "salon") if yol.startswith("salon/") else os.path.join(KOK, "www")
        return os.path.join(d, *[p for p in yol.removeprefix("salon/").split("/") if p not in ("", "..")])
    def do_GET(self):
        if self.path.split("?")[0].endswith("/salon/yardim.js"):   # yardım panosu ölçülmez, yerine boş taklit
            v = b"export const yardimKur = () => ({ etkile: () => false, ipucu() {}, acikMi: () => false, dongu() {}, basla() {} });"
            self.send_response(200); self.send_header("Content-Type", "text/javascript"); self.send_header("Content-Length", str(len(v))); self.end_headers(); self.wfile.write(v); return
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError): pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Sunucu); threading.Thread(target=srv.serve_forever, daemon=True).start()
    ADRES = f"http://127.0.0.1:{srv.server_port}"
    toplam, gorulen = 0, collections.Counter()
    with ThreadPoolExecutor(int(os.environ.get("IS", "2"))) as h:
        for o in h.map(kos, [(d, boy, t) for boy in BOYLAR for d in DILLER for t in TEMALAR]):
            toplam += len(o.sorun); print(f"== {o.ad}: {len(o.say)} ekranda {sum(o.say.values())} yazı ölçüldü, {len(o.sorun)} bulgu")
            for ekran, x in o.sorun:
                a = (x["sinif"], x["renk"], x["zemin"], x["oran"]) if x["oran"] else (ekran, x["yazi"], x["zemin"]); gorulen[a] += 1   # aynı biçim ve zemin bir kez yazılır
                if gorulen[a] == 1: print(f"   {ekran}: {x['oran']} < {x['esik']}  {x['sinif']}  \"{x['yazi']}\"  {x['renk']} / {x['zemin']}")
            sys.stdout.flush()
    print("okunurluk:", "sorun yok" if not toplam else f"{toplam} bulgu ({len(gorulen)} ayrı)")
    sys.exit(1 if toplam else 0)
