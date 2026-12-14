/* Mr. Anduv! ortak modül — açılış mührü, dil sorusu, imza ve bayram modu.
   Tek dosya, bağımlılık yok. Kullanım:
     <link rel="stylesheet" href="anduv-ortak.css"> + <script src="anduv-ortak.js"> (betik etiketi)
     AnduvOrtak.acilis({ diller: ["tr","en"] }).then(dil => oyunuBaslat(dil));
     AnduvOrtak.imza(document.querySelector("#ana-ekran"));
     const b = AnduvOrtak.bayram(); // { anahtar, ad, tur } ya da null
     AnduvOrtak.bayramModu();       // <html data-bayram="..."> koyar
   Kaynak: emreanduv/turkiye-yuzyil · mr-anduv-1923/ortak */
(function (kok) {
  "use strict";
  var DILLER = {
    tr: "Türkçe", en: "English", az: "Azərbaycanca", kk: "Қазақша", uz: "Oʻzbekcha", ky: "Кыргызча",
    tk: "Türkmençe", de: "Deutsch", ar: "العربية"
  };
  var ANAHTAR = "anduv-dil";
  function oku(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function yaz(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  var MUHUR = '<svg viewBox="0 0 256 256" width="128" height="128" aria-hidden="true"><defs>' +
    '<radialGradient id="ao-bg" cx=".3" cy=".25" r=".9"><stop offset="0" stop-color="#2E3F72"/><stop offset=".6" stop-color="#1E2A4F"/><stop offset="1" stop-color="#0E1428"/></radialGradient>' +
    '<radialGradient id="ao-gl" cx=".85" cy=".9" r=".6"><stop offset="0" stop-color="#E30A17" stop-opacity=".55"/><stop offset="1" stop-color="#E30A17" stop-opacity="0"/></radialGradient>' +
    '<mask id="ao-h"><circle cx="108.2" cy="112" r="50" fill="#fff"/><circle cx="120.7" cy="112" r="40" fill="#000"/></mask></defs>' +
    '<rect width="256" height="256" rx="56" fill="url(#ao-bg)"/><rect width="256" height="256" rx="56" fill="url(#ao-gl)"/>' +
    '<circle class="ao-hilal" cx="108.2" cy="112" r="50" fill="#E30A17" mask="url(#ao-h)"/>' +
    '<polygon points="147.8,112.0 165.1,106.4 165.1,88.2 175.7,102.9 193.0,97.3 182.3,112.0 193.0,126.7 175.7,121.1 165.1,135.8 165.1,117.6" fill="#fff"/>' +
    '<text x="128" y="222" text-anchor="middle" font-family="\'Barlow Condensed\',\'Arial Narrow\',sans-serif" font-weight="700" font-size="40" letter-spacing="6" fill="#FFCC00">1923</text></svg>';

  function el(html) { var d = document.createElement("div"); d.innerHTML = html; return d.firstChild; }

  /** Açılış: mühür (≈1.4 sn) → dil sorusu (her açılışta; önceki seçim işaretli). Promise<dilKodu>. */
  function acilis(ayar) {
    ayar = ayar || {};
    var diller = (ayar.diller || Object.keys(DILLER)).filter(function (k) { return DILLER[k]; });
    var onceki = oku(ANAHTAR);
    var sure = ayar.muhurSuresi == null ? 1400 : ayar.muhurSuresi;
    return new Promise(function (coz) {
      var kat = el('<div class="ao-kat" role="dialog" aria-label="Dil / Language"><div class="ao-muhur">' + MUHUR + '</div></div>');
      document.body.appendChild(kat);
      setTimeout(function () {
        var liste = diller.map(function (k) {
          return '<button class="ao-dil' + (k === onceki ? ' ao-secili' : '') + '" data-dil="' + k + '"' + (k === "ar" ? ' dir="rtl"' : "") +
            '><span class="ao-kod">' + k.toUpperCase() + '</span>' + DILLER[k] + '</button>';
        }).join("");
        kat.innerHTML = '<div class="ao-kutu"><div class="ao-muhur ao-kucuk">' + MUHUR + '</div>' +
          '<div class="ao-baslik">Dil / Language</div><div class="ao-liste">' + liste + '</div>' +
          '<div class="ao-imza">Bir Mr. Anduv<b>!</b> yapımıdır. <span>1923</span></div></div>';
        var ilk = kat.querySelector(".ao-secili") || kat.querySelector(".ao-dil");
        if (ilk) ilk.focus();
        kat.addEventListener("click", function (e) {
          var b = e.target.closest ? e.target.closest(".ao-dil") : null;
          if (!b) return;
          var d = b.getAttribute("data-dil");
          yaz(ANAHTAR, d);
          document.documentElement.lang = d;
          kat.classList.add("ao-cik");
          setTimeout(function () { kat.remove(); coz(d); }, 250);
        });
      }, sure);
    });
  }

  /** "Bir Mr. Anduv! yapımıdır. 1923" imzasını hedefin sonuna ekler (zaten varsa eklemez). */
  function imza(hedef) {
    hedef = hedef || document.body;
    if (hedef.querySelector(".ao-imza")) return;
    hedef.appendChild(el('<div class="ao-imza">Bir Mr. Anduv<b>!</b> yapımıdır. <span>1923</span></div>'));
  }

  // ---- Bayram takvimi ----
  var MILLI = {
    "03-12": { anahtar: "12-mart", tur: "anma", ad: { tr: "İstiklal Marşı'nın Kabulü", en: "Adoption of the National Anthem" } },
    "03-18": { anahtar: "18-mart", tur: "anma", ad: { tr: "Çanakkale Zaferi ve Şehitleri Anma Günü", en: "Çanakkale Victory and Martyrs' Day" } },
    "07-15": { anahtar: "15-temmuz", tur: "anma", ad: { tr: "Demokrasi ve Millî Birlik Günü", en: "Democracy and National Unity Day" } },
    "04-23": { anahtar: "23-nisan", ad: { tr: "Ulusal Egemenlik ve Çocuk Bayramı", en: "National Sovereignty and Children's Day" } },
    "05-19": { anahtar: "19-mayis", ad: { tr: "Atatürk'ü Anma, Gençlik ve Spor Bayramı", en: "Commemoration of Atatürk, Youth and Sports Day" } },
    "08-30": { anahtar: "30-agustos", ad: { tr: "Zafer Bayramı", en: "Victory Day" } },
    "10-28": { anahtar: "29-ekim-arife", ad: { tr: "Cumhuriyet Bayramı arifesi", en: "Republic Day eve" } },
    "10-29": { anahtar: "29-ekim", ad: { tr: "Cumhuriyet Bayramı", en: "Republic Day" } },
    "11-10": { anahtar: "10-kasim", tur: "anma", ad: { tr: "Atatürk'ü Anma Günü", en: "Atatürk Memorial Day" } }
  };
  var hicriBicim = null;
  function hicri(t) {
    try {
      hicriBicim = hicriBicim || new Intl.DateTimeFormat("en-u-ca-islamic-umalqura-nu-latn", { day: "numeric", month: "numeric", year: "numeric", timeZone: "Europe/Istanbul" });
      var p = {}; hicriBicim.formatToParts(t).forEach(function (x) { p[x.type] = parseInt(x.value, 10); });
      return p.month ? { ay: p.month, gun: p.day } : null;
    } catch (e) { return null; }
  }
  function gunEkle(t, n) { return new Date(t.getTime() + n * 86400000); }
  /** Dinî günler Ümmü'l-Kurâ takvimiyle hesaplanır; Diyanet takvimiyle ±1 gün fark olabilir. Kandiller, gecesi o akşam olan gün döner. */
  function dini(t) {
    var h = hicri(t); if (!h) return null;
    var y = hicri(gunEkle(t, 1)) || {};
    if (h.ay === 10 && h.gun <= 3) return { anahtar: "ramazan-bayrami", ad: { tr: "Ramazan Bayramı", en: "Eid al-Fitr" } };
    if (h.ay === 12 && h.gun >= 10 && h.gun <= 13) return { anahtar: "kurban-bayrami", ad: { tr: "Kurban Bayramı", en: "Eid al-Adha" } };
    if (h.ay === 9 && h.gun === 30 || (h.ay === 9 && y.ay === 10)) return { anahtar: "ramazan-arife", ad: { tr: "Ramazan Bayramı arifesi", en: "Eid al-Fitr eve" } };
    if (h.ay === 12 && h.gun === 9) return { anahtar: "kurban-arife", ad: { tr: "Kurban Bayramı arifesi", en: "Eid al-Adha eve" } };
    if (y.ay === 3 && y.gun === 12) return { anahtar: "mevlid-kandili", ad: { tr: "Mevlid Kandili", en: "Mawlid night" } };
    if (y.ay === 7 && y.gun === 27) return { anahtar: "mirac-kandili", ad: { tr: "Miraç Kandili", en: "Isra and Mi'raj night" } };
    if (y.ay === 8 && y.gun === 15) return { anahtar: "berat-kandili", ad: { tr: "Berat Kandili", en: "Bara'at night" } };
    if (y.ay === 9 && y.gun === 27) return { anahtar: "kadir-gecesi", ad: { tr: "Kadir Gecesi", en: "Laylat al-Qadr" } };
    // Regaib: Recep ayının ilk cumasından önceki perşembe gecesi
    if (y.ay === 7 && y.gun <= 7 && gunEkle(t, 1).getDay() === 5) return { anahtar: "regaib-kandili", ad: { tr: "Regaib Kandili", en: "Raghaib night" } };
    if (h.ay === 9) return { anahtar: "ramazan", tur: "ay", gun: h.gun, ad: { tr: "Ramazan'ın " + h.gun + ". günü", en: "Ramadan, day " + h.gun } };
    return null;
  }
  function ikiHane(n) { return (n < 10 ? "0" : "") + n; }
  /**
   * Bugün (ya da verilen gün) özel bir gün mü? { anahtar, ad:{tr,en}, tur: "milli"|"dini"|"anma"|"ay" } ya da null.
   * secenek.dini = false verilirse dinî günler atlanır (oyunlarda varsayılan: yalnız millî günler).
   */
  function bayram(t, secenek) {
    t = t || new Date(); secenek = secenek || {};
    var ist = new Date(t.toLocaleString("en-US", { timeZone: "Europe/Istanbul" }));
    var m = MILLI[ikiHane(ist.getMonth() + 1) + "-" + ikiHane(ist.getDate())];
    if (m) return { anahtar: m.anahtar, ad: m.ad, tur: m.tur || "milli" };
    if (secenek.dini) { var d = dini(t); if (d) return { anahtar: d.anahtar, ad: d.ad, tur: d.tur || "dini" }; }
    return null;
  }
  /** <html data-bayram="anahtar" data-bayram-tur="milli|dini|anma|ay"> koyar; CSS vurguları anduv-ortak.css'te. */
  function bayramModu(secenek) {
    var b = bayram(null, secenek), h = document.documentElement;
    if (b) { h.setAttribute("data-bayram", b.anahtar); h.setAttribute("data-bayram-tur", b.tur); }
    else { h.removeAttribute("data-bayram"); h.removeAttribute("data-bayram-tur"); }
    return b;
  }
  /** 10 Kasım 09:05–09:06 (Türkiye saati): saygı duruşu dakikası. Oyunlar bu dakikada sesi kısar, animasyonu durdurur. */
  function saygiDurusu(t) {
    t = t || new Date();
    var ist = new Date(t.toLocaleString("en-US", { timeZone: "Europe/Istanbul" }));
    return ist.getMonth() === 10 && ist.getDate() === 10 && ist.getHours() === 9 && ist.getMinutes() === 5;
  }
  /** 29 Ekim'e kalan gün (bugün 29 Ekim ise 0). */
  function bayramaKalanGun(t) {
    t = t || new Date();
    var ist = new Date(t.toLocaleString("en-US", { timeZone: "Europe/Istanbul" }));
    var bugun = new Date(ist.getFullYear(), ist.getMonth(), ist.getDate());
    var hedef = new Date(bugun.getFullYear(), 9, 29);
    if (hedef < bugun) hedef = new Date(bugun.getFullYear() + 1, 9, 29);
    return Math.round((hedef - bugun) / 86400000);
  }

  var api = { acilis: acilis, imza: imza, bayram: bayram, bayramModu: bayramModu, bayramaKalanGun: bayramaKalanGun, saygiDurusu: saygiDurusu, diller: DILLER, surum: "1.1.0" };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else kok.AnduvOrtak = api;
})(typeof window !== "undefined" ? window : globalThis);
