/* anlatim-oncelik.js � anlatım/okuma uygulamalarında "kendi müziğinle" kuralı (Gelişim Defteri G140, 16 Aralık 2026)
   ses-kurtarici.js v4 dışarıda müzik (Spotify, YouTube) çalarken oturumu karışan türe ('ambient') alır: uygulama açılınca
   kullanıcının müziği durmaz. Ama okuma ve meal uygulamasında içerik sesin kendisidir: kullanıcı  dediğinde anlatım
   duyulmalı ('ambient' iPhone'un sessiz anahtarına uyar, anlatım sessiz kalabilirdi). Bu yüzden uygulama bir ses
   dosyası çaldığı sürece oturum 'playback' olur (kullanıcının seçimi: dış müzik bekler), duraklatılınca ya da bitince
   karar yeniden ses-kurtarici'ya bırakılır. ses-kurtarici.js'ten sonra yüklenir. */
(function () {
  'use strict';
  if (typeof HTMLMediaElement === 'undefined') return;
  var P = HTMLMediaElement.prototype, oyna = P.play, calan = 0;
  function birak() {
    calan = Math.max(0, calan - 1);
    if (calan) return;
    try { var k = window.SesKurtarici; if (k && k.disMuzikAyar) k.disMuzikAyar(k.disMuzikAyar()); } catch (e) {}
  }
  function bitti(el) { if (el.__anlatim) { el.__anlatim = 0; birak(); } }
  P.play = function () {
    var el = this;
    if (!el.__anlatimDinle) {
      el.__anlatimDinle = 1;
      el.addEventListener('pause', function () { bitti(el); });
      el.addEventListener('ended', function () { bitti(el); });
      el.addEventListener('error', function () { bitti(el); });
    }
    if (!el.__anlatim) { el.__anlatim = 1; calan++; }
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) {}
    return oyna.apply(this, arguments);
  };
})();
