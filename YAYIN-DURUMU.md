# Nutuk Akışı — Yayın durumu (30 Ekim 2026)

- Bundle ID / paket: `com.anduv.nutukakisi` · Sürüm 1.0.0 · Uygulama adı: **Nutuk Akışı**
- Teknoloji: Capacitor 7 (iOS + Android), Yaşam Rehberi ile aynı hat. Uygulama **sunucusuz**: metinler `www/data/corpus.json` içinde (`npm run veri` → `data/*.json`'dan üretilir)
- Yerel özellikler (Apple 4.2'ye karşı): günün sözü bildirimi (LocalNotifications), kalıcı kayıt (Preferences), paylaş (Share), internetsiz okuma
- Canlı veri: yalnız "Tarihte bugün" → tr.wikipedia.org (ücretsiz, açık API). Haber ve OBS yayın sekmesi telefonda gizli
- Yazı tipleri uygulamanın içinde (`www/fonts/`, SIL OFL)

## Kaynak doğrulaması (30 Ekim 2026)
Nutuk'tan alınan bütün özgün satırlar tr.wikisource.org'daki tam metinle (749 sayfa) harf harf karşılaştırıldı.
Düzeltilenler: ilk cümle Rumi takvimle "1335 senesi Mayıs'ının on dokuzuncu günü…", saltanat sözünde "müzakere ile, münakaşa ile" sırası,
"Yarın Cumhuriyet ilân edeceğiz!", "…bilâkayd ü şart müstakil…", Amasya Genelgesi 2. madde, Hitabe'de "tevhid".
Kuvâ-yı Milliye ilkesi Nutuk'ta Erzurum Kongresi beyannamesinde geçtiği için o metne taşındı.
Vikikaynak'ta olmayan (karşılaştırılamayan) özgün satırlar: Onuncu Yıl Nutku, Samsun öğretmenler, İzmir İktisat, Sarayburnu,
Çanakkale emri, İnönü telgrafı, "Ordular! İlk hedefiniz Akdeniz'dir" → uygulamada "yaygın baskılardaki metin" diye işaretli.

## Yapılacaklar (sırayla)
1. [ ] GitHub deposu `emreanduv/nutuk-akisi` (public — Actions dakikaları ücretsiz) · ilk gönderim
2. [ ] Depo › Settings › Secrets › Actions → `ASC_KEY_P8` (Yaşam Rehberi'nde kullanılan App Store Connect anahtarının içeriği)
3. [ ] Depo › Settings › Pages → kaynak: `main` / `docs` → gizlilik: https://emreanduv.github.io/nutuk-akisi/gizlilik.html
4. [ ] App Store Connect → Uygulamalar › + → ad "Nutuk Akışı", bundle ID `com.anduv.nutukakisi`, SKU `nutukakisi` (son onay Emre)
5. [ ] Actions → "iOS (App Store Connect / TestFlight)" → TestFlight → testçiler
6. [ ] Play Console → Uygulama oluştur → Actions → "Android (Google Play paketi)" → `bash imzala.sh` → dahili test
7. [ ] Mağaza metinleri ve görselleri: `store/magaza-metinleri.md`, `store/gorseller/`
8. [ ] Play kapalı test: en az 12 kişi × 14 gün → üretim

## Güncelleme çıkarma
1. `data/metinler.json` vb. değişti → `npm run veri` (iş akışları da çalıştırır)
2. GitHub'a gönder → iOS ve Android iş akışlarını sürüm adını artırarak çalıştır

## 4 Kasım 2026 · Test önerileri paketi (1.0.3 · Nutuk Salonu 1.0.2)
- Rehber (`www/rehber.js`): sekme ilk açılınca ipucu kartı ("Anladım" / "Rehberi kapat"), eski kullanıcıya temel ipucu gösterilmez; ilerleme `nr.rehber` (yalnız cihazda).
- Yeni ⚙️ Ayarlar sekmesi: Nasıl kullanılır, Rehberi baştan göster, ★ Puan ver (yalnız iOS/Android), Arkadaşına öner, Bize yaz (mailto, sürüm/platform/ilerleme hazır), Verilerimi sil (localStorage `na_*`/`nr.*`, Preferences, bekleyen bildirimler).
- Metinler sekmesinde "❓ Nasıl kullanılır · 📣 Arkadaşına öner".
- Olumlu an: 8. farklı metin ya da Tam Metin'de bir bölüm bitince kutlama kartı + Paylaş; mobilde nazik puan sorusu ("Puan ver / Önerim var / Sonra"), en çok 2 kez.
- Eklenti: `@capacitor-community/in-app-review@7.1.0` (Capacitor 7 ile uyumlu; 8.0.0 Capacitor 8 ister). iş akışları `npm ci` + `cap sync` yaptığı için native projeye kendiliğinden girer. iOS mağaza yedek bağlantısı uygulama numarası bilinmediği için arama sayfası (rehber.js `MAGAZA`); numara belli olunca değiştir.
- Gizlilik politikası (docs/gizlilik.html): sahip, işlenen/işlenmeyen veriler, barındırma, silme talebi (uygulama içi + e-posta, 30 gün), TR + EN.
- Nutuk Salonu (emreanduv.github.io/nutuk-salonu + docs/salon kopyası): rehber + Nasıl kullanılır panosu (VR'da A/B/X/Y ya da bel hizasındaki ?), Verilerimi sil, framebuffer 0.9 + 72 Hz.
- Derleme: Android/iOS iş akışı sürüm adı **1.0.3** (yapı/sürüm kodu iş akışı numarasından otomatik); Quest iş akışı **1.0.2 / 3**.

## 24 Kasım 2026 · App Store: Nutuk Salonu 1.2.3 incelemede
- App Store kaydının adı Nutuk Salonu (eski Nutuk Akışı; bundle com.anduv.nutukakisi aynı). Sürüm 1.0.2 → 1.2.3, derleme 10 bağlı.
- Sayfa `asc-sayfa` iş akışıyla: TR + EN metin (`store/appstore/metin.json`), 32 yeni ekran görüntüsü (`store/appstore/ekran`, iPhone 6.9" + iPad 13"), inceleme notu.
- Emre'nin isteğiyle `asc-gonder` iş akışı gönderdi: içerik hakları "üçüncü taraf içeriği var, haklar uygun" (kamu malı Nutuk + Vikipedi), **Çin anakarası dağıtım dışı** (Apple'ın yeni uygulamalardan istediği AIGC beyanı ve güvenlik değerlendirmesi raporu olmadan gönderim kilitliydi; 174 ülke). Durum: WAITING_FOR_REVIEW.
- Onay gelince: `store/SON-SURUM` → 1.2.3. Sıradaki mağaza: Google Play (kayıt adı Nutuk Salonu yapılacak, 1.2.3 AAB imzası Emre'de, kapalı test 12 kişi × 14 gün), sonra Meta Quest güncellemesi.

## 10 Aralık 2026 · Durum
- App Store: 1.2.3 onaylandı, ardından 1.2.4 (derleme 11) de onaylandı; ikisi de satışta (kayıt adı "Nutuk Salonu: Atatürk ve Nutuk"). `store/SON-SURUM` → 1.2.4.
- Google Play: kayıt hâlâ "Nutuk Akışı", yalnız dahili test, son güncelleme 1 Kasım. Sıradaki iş: adı Nutuk Salonu yapmak, eksik formlar, 1.2.4 AAB, kapalı test (12 kişi × 14 gün), sonra üretim.
- Meta Quest: güncelleme sırada (İngilizce, Tam Metin, 1.1+ salon).

## 10 Aralık 2026 (akşam) · Google Play kurulumu tamam, 1.2.5
- Uygulama içi arma (hilal-yıldızlı kalkan) yeni simgeyle değişti (HUKUK: bayrak logoya girmez); VR salonu simgeleri de. Sürüm 1.2.5.
- Play: mağaza girişi (ad "Nutuk Salonu: Atatürk ve Nutuk", yeni simge, öne çıkan grafik, 8 yeni ekran), kategori + iletişim, finans/sağlık/hedef kitle (13+)/veri güvenliği (veri toplanmıyor)/tacirlik (evet)/IARC (herkes, PEGI 3; Emre'nin onayıyla) dolduruldu → kurulum 12/12.
- Android imzası artık Secrets'tan (araclar/imzala.sh). 1.2.5 (kod 7) dahili testte; kapalı test - Alpha sürümü hazır (177 ülke, Mr. Anduv! Testçiler). Yayın özetinde 16 değişiklik incelemeye gönderilmeyi bekliyor (gönderim Emre'nin onayıyla).
- App Store: 1.2.5 (derleme 12) sürümü açıldı, derleme bağlandı, 32 yeni ekran görüntüsü yüklendi (PREPARE_FOR_SUBMISSION). İncelemeye gönderim Emre'nin onayıyla: `asc-guncelle.yml`.

- 10 Aralık 20:45 (Emre'nin onayıyla): App Store 1.2.5 (12) incelemeye gönderildi → WAITING_FOR_REVIEW. Google Play: 16 değişiklik (kapalı test 1.2.5 + mağaza girişi + beyanlar) incelemede.

## 14 Aralık 2026 · Gece Ufku ve Apple Watch (1.2.6)
- Emre'nin onayıyla PR #1 (Gece Ufku: gece okuma, bayram modu, "Gece Ufku'nu bilgisayarına kur") ve PR #4 (Apple Watch: 29 Ekim sayacı, millî günler, 10 Kasım saygı duruşu, kadran parçası) main'e birleşti.
- iOS 1.2.6 (derleme 14) TestFlight'ta, dahili grupta (VALID, IN_BETA_TESTING). Android 1.2.6 AAB derlendi.
- App Store gönderimi Emre'nin telefon + saatte denemesinden sonra; incelemedeki sürüme dokunulmaz.
- 14 Aralık akşam (Emre: "tastamam teslimat"): PR #5 (denetim düzeltmeleri: bayrak yıldızı Tüzük m.4/G, ortak modül 1.3.0) ve PR #6 (Dinle sekmesi, gece modu okunurluğu) main'de. iOS 1.2.6 TestFlight'ta. Google Play: kapalı test 1.2.5 onaylanmıştı (10 Aralık); kapalı test - Alpha'ya 1.2.6 (9) yüklendi ve Google incelemesine gönderildi (hızlı kontroller + inceleme). App Store gönderimi Emre'nin telefon + saat denemesinden sonra.
