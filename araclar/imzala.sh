#!/bin/bash
# Mr. Anduv! ortak imzalayıcı (5 Aralık 2026). Anahtar GitHub Secrets'tan gelir, depoya ve günlüğe girmez.
# Kullanım: K=<base64 jks> P=<şifre> bash araclar/imzala.sh aab|apk GİRDİ ÇIKTI
# Anahtar yoksa uyarı verip imzasız bırakır (derleme durmaz).
set -euo pipefail
TUR="$1"; GIR="$2"; CIK="$3"
if [ -z "${K:-}" ] || [ -z "${P:-}" ]; then echo "::warning::İmza anahtarı Secrets'ta yok; paket imzasız kalır."; exit 0; fi
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
echo "$K" | base64 -d > "$T/k.jks"
A=$(keytool -list -keystore "$T/k.jks" -storepass "$P" 2>/dev/null | grep -i "PrivateKeyEntry" | head -1 | cut -d, -f1)
[ -n "$A" ] || { echo "::error::İmza anahtarı açılamadı (şifre ya da dosya hatalı)"; exit 1; }
if [ "$TUR" = aab ]; then
  cp "$GIR" "$CIK"
  jarsigner -sigalg SHA256withRSA -digestalg SHA-256 -keystore "$T/k.jks" -storepass "$P" -keypass "$P" "$CIK" "$A" >/dev/null
  jarsigner -verify "$CIK" | grep -q "jar verified" || { echo "::error::AAB imza doğrulaması tutmadı"; exit 1; }
else
  BT=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1); IN="$GIR"
  if ! "$BT/zipalign" -c -p 4 "$IN" >/dev/null 2>&1; then "$BT/zipalign" -f -p 4 "$IN" "$T/hizali.apk"; IN="$T/hizali.apk"; fi
  "$BT/apksigner" sign --ks "$T/k.jks" --ks-pass env:P --key-pass env:P --ks-key-alias "$A" --out "$CIK" "$IN"
  "$BT/apksigner" verify "$CIK" || { echo "::error::APK imza doğrulaması tutmadı"; exit 1; }
fi
echo "İmzalandı: $(basename "$CIK") (anahtar: $A)"
