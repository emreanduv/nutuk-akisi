#!/bin/sh
# Nutuk Salonu — yayın öncesi kontrol (CLAUDE.md "Yayın güvenliği"). Her derleme iş akışının başında çalışır; bir madde tutmazsa derleme durur.
#   sh araclar/yayin-kontrol.sh <sürüm>      örn. sh araclar/yayin-kontrol.sh 1.1.0
set -e
cd "$(dirname "$0")/.."
SURUM="${1:?sürüm adı ver: sh araclar/yayin-kontrol.sh 1.1.0}"
hata=0; kotu(){ echo "✗ $1"; hata=1; }; iyi(){ echo "✓ $1"; }

# 1) yalnız main dalından
DAL="${GITHUB_REF_NAME:-$(git rev-parse --abbrev-ref HEAD)}"
[ "$DAL" = "main" ] && iyi "dal: main" || kotu "dal '$DAL' — mağazaya giden derleme yalnız main'den alınır"

# 2) imza ana ekranlarda
grep -q "Bir Mr. Anduv! yapımıdır." www/index.html && iyi "telefon ana ekranı: Bir Mr. Anduv! yapımıdır." || kotu "www/index.html'de 'Bir Mr. Anduv! yapımıdır.' yok"
grep -q "Bir Mr. Anduv! yapımıdır." docs/salon/index.html && iyi "salon giriş kartı: Bir Mr. Anduv! yapımıdır." || kotu "docs/salon/index.html'de 'Bir Mr. Anduv! yapımıdır.' yok"

# 3) test geri bildirim standardı (rehber, nasıl kullanılır, puan, paylaş, bize yaz, verilerimi sil)
for x in "Nasıl kullanılır" "Puan ver" "Arkadaşına öner" "Bize yaz" "Verilerimi sil"; do grep -q "$x" www/rehber.js && iyi "telefon: $x" || kotu "telefon: '$x' yok (www/rehber.js)"; done
grep -q "in-app-review" package.json && iyi "uygulama içi puan eklentisi" || kotu "@capacitor-community/in-app-review yok"
grep -q "@capacitor/share" package.json && iyi "paylaş eklentisi" || kotu "@capacitor/share yok"
for x in "Rehberi baştan göster" "Verilerimi sil"; do grep -q "$x" docs/salon/yardim.js && iyi "salon: $x" || kotu "salon: '$x' yok (docs/salon/yardim.js)"; done

# 3b) dil seçimi (ilk ekranda Türkçe / English) ve İngilizce içerik
grep -q 'dil.js' www/index.html && [ -f www/dil.js ] && [ -f www/dil-en.js ] && iyi "dil seçimi: dil.js + dil-en.js" || kotu "dil paketi yok (www/dil.js, www/dil-en.js, index.html)"
[ -f www/data/nutuk-tam-en.json ] && [ -f www/data/corpus-en.json ] && iyi "İngilizce içerik: nutuk-tam-en.json + corpus-en.json" || kotu "İngilizce içerik dosyası eksik (www/data)"

# 4) tek isim: her yerde Nutuk Salonu
grep -q '"appName": "Nutuk Salonu"' capacitor.config.json && iyi "uygulama adı: Nutuk Salonu" || kotu "capacitor.config.json appName 'Nutuk Salonu' değil"
grep -q "Nutuk Salonu" android/app/src/main/res/values/strings.xml && iyi "Android adı" || kotu "Android app_name 'Nutuk Salonu' değil"
grep -q "Nutuk Salonu" ios/App/App/Info.plist && iyi "iOS adı" || kotu "iOS görünen ad 'Nutuk Salonu' değil"

# 5) Türkçe yazı (iOS): fontsource'ta "ı" (U+0131) latin dosyasındadır; latin @font-face aralığında U+0131 olmalı. ◀ ▶ ⏵ ⏸ işaretlerinin arkasında U+FE0E olmalı (yoksa iOS emoji resmi çizer).
if python3 araclar/turkce-yazi-kontrol.py www docs/salon docs/gizlilik.html >/dev/null 2>&1 || python3 araclar/turkce-yazi-kontrol.py www docs; then iyi "Türkçe yazı: ı aralığı ve işaretler iOS'ta doğru"; else kotu "Türkçe yazı / iOS işaret denetimi tutmadı (yukarıya bak)"; fi

# 5) sürüm geri gitmez
SON=$(tr -d ' \n' < store/SON-SURUM 2>/dev/null || echo 0.0.0)
EN=$(printf '%s\n%s\n' "$SON" "$SURUM" | sort -V | tail -1)
[ "$EN" = "$SURUM" ] && iyi "sürüm $SURUM ≥ son yayınlanan $SON" || kotu "sürüm $SURUM, son yayınlanandan ($SON) küçük"

# Ses koruyucu (CLAUDE.md "Ses koruyucu"): arka plandan dönünce ses geri gelsin
if grep -q 'ses-kurtarici.js' www/index.html && grep -q 'W.sesKurtar = later' www/ses-kurtarici.js && grep -q 'SesKoruyucu.shared.baslat' ios/App/App/AppDelegate.swift && grep -q 'window.sesKurtar' android/app/src/main/java/com/anduv/nutukakisi/MainActivity.java; then echo "✓ ses koruyucu (JS + iOS + Android)"; else echo "::error::Ses koruyucu eksik (ses-kurtarici.js, AppDelegate SesKoruyucu, MainActivity onResume)"; HATA=1; hata=1; fi
# G150 (Emre, 19 Ara 2026): Ayarlar'da Müzik / Ses efektleri / Konuşmalar aç-kapa (ortak ses-ayar.js; Spotify dinleyen müziği kapatır)
if grep -q 'ses-ayar.js' www/index.html && grep -q 'window.SesAyar' www/ses-ayar.js 2>/dev/null; then echo "✓ ses ayarları: Müzik / Ses efektleri aç-kapa (G150)"; else echo "::error::Ses ayarları eksik (G150: ses-ayar.js yüklenmiyor; Ayarlar'da Müzik / Ses efektleri aç-kapa olmalı)"; HATA=1; hata=1; fi
# G152 (Emre, 21 Ara 2026): Ayarlar'da Grafik: Otomatik / Düşük / Orta / Yüksek (ortak grafik-ayar.js)
_GK="$(git rev-parse --show-toplevel 2>/dev/null || echo .)"; if grep -rqs "grafik-ayar.js" --include=*.html --exclude-dir=node_modules "$_GK" && grep -rqs "window.GrafikAyar" --include=grafik-ayar.js --exclude-dir=node_modules "$_GK"; then echo "✓ grafik ayarı: Otomatik / Düşük / Orta / Yüksek (G152)"; else echo "::error::Grafik ayarı eksik (G152: grafik-ayar.js yüklenmiyor)"; exit 1; fi
# ses koruyucu sonu
# Tanımsız isim (10 Aralık 2026; Malazgirt dersi: 8 Aralık'ta silinen bir tanım 696 bölümü açılmaz yapmıştı, node --check görmez)
if bash araclar/tanimsiz-denetimi.sh www; then echo "✓ tanımsız isim yok"; else echo "::error::Tanımsız isim var (araclar/tanimsiz-denetimi.sh)"; HATA=1; hata=1; fi
# Marka denetimi (HUKUK 6, G162; Emre, 24 Aralık 2026): başka oyun/marka adı ve "X hissi" yok. Bulgu ya da araç hatası derlemeyi durdurur.
_MD=$(mktemp 2>/dev/null || echo marka-denetimi.txt); if python3 "$(dirname "$0")/marka-denetimi.py" --liste "$(dirname "$0")/YASAK-ADLAR.txt" . >"$_MD" 2>&1; then echo "✓ marka denetimi (G162)"; else tail -25 "$_MD"; echo "::error::Başka oyun/marka adı var ya da denetim çalışmadı (araclar/marka-denetimi.py)"; exit 1; fi
[ $hata -eq 0 ] && echo "Yayın öncesi kontrol geçti." || { echo "Yayın öncesi kontrol TUTMADI — derleme durduruldu."; exit 1; }
