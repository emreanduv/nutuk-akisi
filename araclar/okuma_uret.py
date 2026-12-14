#!/usr/bin/env python3
"""Nutuk Salonu sesli okuma: 27 metni yapımcının kendi ElevenLabs ses klonuyla okur.

Çıktı: www/ses/<id>.mp3 (Türkçe; yayın kipi ve okuyucu bunu çalar), www/ses/en/<id>.mp3 (İngilizce).
Türkçe: başlık, sonra her satır; özgün söz varsa önce özgün, ardından bugünün Türkçesi.
İngilizce: başlık ve İngilizce satırlar (Türkçe özgün sözler okunmaz).
Anahtar yalnız ortam değişkeninden okunur (ELEVENLABS_API_KEY, GitHub Secrets). Hiçbir yere yazılmaz.
Seslendiren bir anlatıcıdır; Atatürk'ün sesi taklit edilmez (HUKUK.md).

Ortam: DILLER=tr,en  IDLER=(boş: hepsi)  MODEL=(boş: en yeni v4, yoksa v3, yoksa multilingual v2)
       VOICE_TR / VOICE_EN (boş: "Emre Anduv" adlı profesyonel klonlardan seçilir)  ZORLA=1 (var olanı yeniden üret)
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://api.elevenlabs.io/v1'
ANAHTAR = os.environ.get('ELEVENLABS_API_KEY', '').strip()
if not ANAHTAR:
    sys.exit('ELEVENLABS_API_KEY yok (GitHub Secrets).')
import re as _re
if not _re.fullmatch(r'sk_[0-9a-f]{20,}', ANAHTAR):
    sys.exit(f'ELEVENLABS_API_KEY biçimi yanlış (uzunluk {len(ANAHTAR)}, sk_ ile başlamıyor ya da başka karakter var). '
             'ElevenLabs anahtarını yeniden yapıştırın.')


def istek(yol, veri=None, ham=False):
    r = urllib.request.Request(API + yol, data=json.dumps(veri).encode() if veri is not None else None,
                               headers={'xi-api-key': ANAHTAR, 'Content-Type': 'application/json',
                                        'Accept': 'audio/mpeg' if ham else 'application/json'})
    for deneme in range(4):
        try:
            with urllib.request.urlopen(r, timeout=300) as y:
                b = y.read()
                return b if ham else json.loads(b)
        except urllib.error.HTTPError as e:
            govde = e.read().decode('utf-8', 'replace')[:400]
            if e.code in (429, 500, 502, 503) and deneme < 3:
                time.sleep(8 * (deneme + 1)); continue
            raise RuntimeError(f'{e.code} {yol}: {govde}')


def model_sec():
    m = os.environ.get('MODEL', '').strip()
    if m:
        return m
    try:
        ids = [x['model_id'] for x in istek('/models')]
    except Exception as e:
        print('model listesi okunamadı:', e)
        ids = []
    print('modeller:', ids)
    for aday in ('eleven_v4', 'eleven_v4_preview', 'eleven_v3', 'eleven_multilingual_v2'):
        if aday in ids:
            return aday
    v4 = [i for i in ids if 'v4' in i]
    return v4[0] if v4 else 'eleven_v4'  # model listesi okunamazsa (izin yok) v4 varsayılır


def ses_sec():
    V = istek('/voices')['voices']
    benim = [v for v in V if 'emre anduv' in v.get('name', '').lower() and v.get('category') in ('professional', 'cloned')]
    for v in benim:
        print('ses:', v['voice_id'], v.get('category'), v.get('labels'), (v.get('description') or '')[:60])
    def dil_of(v):
        L = v.get('labels') or {}
        return (L.get('language') or (v.get('verified_languages') or [{}])[0].get('language') or '').lower()
    tr = os.environ.get('VOICE_TR') or next((v['voice_id'] for v in benim if dil_of(v).startswith('tr') and 'standard' in json.dumps(v.get('labels') or {}).lower()), None) \
        or next((v['voice_id'] for v in benim if dil_of(v).startswith('tr')), None)
    en = os.environ.get('VOICE_EN') or next((v['voice_id'] for v in benim if dil_of(v).startswith('en') and v.get('category') == 'professional' and 'turkish' in json.dumps(v.get('labels') or {}).lower()), None) \
        or next((v['voice_id'] for v in benim if dil_of(v).startswith('en') and v.get('category') == 'professional'), None) or tr
    if not tr:
        sys.exit('Emre Anduv Türkçe ses klonu bulunamadı; VOICE_TR verin.')
    return {'tr': tr, 'en': en}


AYLAR = {'tr': ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'],
         'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']}
ETIKET = os.environ.get('ETIKET', '[Solemn, measured documentary narration; deep, steady and serious]').strip()


def tarih_yaz(t, dil):
    try:
        y, a, g = (int(x) for x in str(t).split('-')[:3])
        return f'{g} {AYLAR[dil][a - 1]} {y}'
    except Exception:
        return ''


def metin_yap(m, dil):
    bas = m['baslik'].strip().rstrip('.') + '.'
    alt = ', '.join(x for x in ((m.get('yer') or '').strip(), tarih_yaz(m.get('tarih'), dil)) if x)
    parca = [bas + (' ' + alt + '.' if alt else ''), '…']
    for s in m['satirlar']:
        if isinstance(s, str):
            parca.append(s.strip()); continue
        o, sd = (s.get('o') or '').strip(), (s.get('s') or '').strip()
        if dil == 'tr':
            if o: parca.append(o)
            if sd and sd != o: parca.append(sd)
        else:
            parca.append(sd or o)
    parca = [p for p in parca if p]
    if ETIKET:  # v4 ses etiketi: tonu başta kurar, uzun metinde her 6 paragrafta bir tazelenir
        parca = [(ETIKET + ' ' + p) if i % 6 == 0 else p for i, p in enumerate(parca)]
    return '\n\n'.join(parca)


def esitle(ham_mp3, hedef):
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
        f.write(ham_mp3); gir = f.name
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', gir, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                    '-ar', '44100', '-ac', '1', '-b:a', '64k', hedef], check=True)
    os.unlink(gir)


def liste_yaz():
    liste = {}
    for d in ('tr', 'en'):
        k = os.path.join(KOK, 'www/ses' if d == 'tr' else f'www/ses/{d}')
        liste[d] = sorted(f[:-4] for f in os.listdir(k) if f.endswith('.mp3')) if os.path.isdir(k) else []
    liste['sure'] = {}
    for d in ('tr', 'en'):
        k = os.path.join(KOK, 'www/ses' if d == 'tr' else f'www/ses/{d}')
        liste['sure'][d] = {}
        for i in liste[d]:
            try:
                liste['sure'][d][i] = round(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(k, i + '.mp3')])), 1)
            except Exception:
                pass
    json.dump(liste, open(os.path.join(KOK, 'www/ses/liste.json'), 'w'), ensure_ascii=False)


def gecmisten_al():
    """Daha önce üretilmiş ama kaydedilememiş okumaları ElevenLabs geçmişinden indirir (kredi harcanmaz).
    Anahtarda 'History: Read' izni gerekir. Metin birebir aynıysa eşleşir."""
    diller = [d.strip() for d in os.environ.get('DILLER', 'tr,en').split(',') if d.strip()]
    beklenen = {}
    for dil in diller:
        corpus = json.load(open(os.path.join(KOK, 'www/data', 'corpus.json' if dil == 'tr' else f'corpus-{dil}.json'), encoding='utf-8'))
        for m in corpus['metinler']:
            beklenen[metin_yap(m, dil)] = (dil, m['id'])
    bulunan, sonra = {}, None
    for _ in range(40):
        q = '/history?page_size=1000' + (f'&start_after_history_item_id={sonra}' if sonra else '')
        d = istek(q)
        H = d.get('history', [])
        if not sonra:
            print('geçmiş öğesi (ilk sayfa):', len(H))
            for h in H[:4]:
                print('  örnek:', h.get('voice_id'), h.get('model_id'), h.get('date_unix'), repr((h.get('text') or '')[:90]), len(h.get('text') or ''))
        for h in H:
            k = beklenen.get(h.get('text')) or beklenen.get((h.get('text') or '').strip())
            if not k:
                t0 = (h.get('text') or '').replace(ETIKET, '').strip()[:120]
                k = next((v for x, v in beklenen.items() if x.replace(ETIKET, '').strip()[:120] == t0), None)
            if k and k not in bulunan:  # en yeni önce gelir
                bulunan[k] = h['history_item_id']
        if not d.get('has_more'):
            break
        sonra = d.get('last_history_item_id')
    _p = (os.environ.get('GECMIS_PENCERE') or ',').split(',')
    bas, son = int(_p[0] or 0), int(_p[1] or 0)
    if not bulunan and bas and son:
        # Metin geçmişte boş dönüyor: üretim penceresindeki kayıtlar üretim sırasıyla eşleştirilir (önce tr, sonra en).
        hepsi, sonra = [], None
        for _ in range(40):
            d = istek('/history?page_size=1000' + (f'&start_after_history_item_id={sonra}' if sonra else ''))
            hepsi += d.get('history', [])
            if not d.get('has_more'): break
            sonra = d.get('last_history_item_id')
        P = sorted((h for h in hepsi if bas <= (h.get('date_unix') or 0) <= son), key=lambda h: h['date_unix'])
        print('pencere içindeki kayıt:', len(P), 'alanlar:', sorted(P[0].keys()) if P else [])
        sira = list(beklenen.values())  # corpus sırası: tr hepsi, sonra en hepsi
        metinler = list(beklenen.keys())
        if len(P) != len(sira):
            sys.exit(f'pencerede {len(P)} kayıt var, {len(sira)} bekleniyordu; eşleştirme yapılmadı.')
        for h, k, t in zip(P, sira, metinler):
            c = (h.get('character_count_change_to') or 0) - (h.get('character_count_change_from') or 0)
            print(f'  {k[0]}/{k[1]}: beklenen {len(t)} karakter, kayıt {c}')
            bulunan[k] = h['history_item_id']
    print(f'geçmişte bulunan: {len(bulunan)} / {len(beklenen)}')
    for (dil, i), hid in sorted(bulunan.items()):
        klasor = os.path.join(KOK, 'www/ses' if dil == 'tr' else f'www/ses/{dil}')
        os.makedirs(klasor, exist_ok=True)
        r = urllib.request.Request(f'{API}/history/{hid}/audio', headers={'xi-api-key': ANAHTAR})
        with urllib.request.urlopen(r, timeout=300) as y:
            esitle(y.read(), os.path.join(klasor, i + '.mp3'))
        print(f'✓ geçmişten {dil}/{i}', flush=True)
    eksik = [f'{d}/{i}' for (d, i) in beklenen.values() if (d, i) not in bulunan]
    print('geçmişte olmayan:', eksik)


def main():
    if os.environ.get('GECMISTEN') == '1':
        gecmisten_al(); liste_yaz(); return
    diller = [d.strip() for d in os.environ.get('DILLER', 'tr,en').split(',') if d.strip()]
    idler = {i.strip() for i in os.environ.get('IDLER', '').split(',') if i.strip()}
    zorla = os.environ.get('ZORLA') == '1'
    model = model_sec(); sesler = ses_sec()
    print('model:', model, 'sesler:', sesler)
    rapor = {'model': model, 'uretilen': [], 'atlanan': [], 'karakter': 0}
    for dil in diller:
        corpus = json.load(open(os.path.join(KOK, 'www/data', 'corpus.json' if dil == 'tr' else f'corpus-{dil}.json'), encoding='utf-8'))
        klasor = os.path.join(KOK, 'www/ses' if dil == 'tr' else f'www/ses/{dil}')
        os.makedirs(klasor, exist_ok=True)
        for m in corpus['metinler']:
            if idler and m['id'] not in idler:
                continue
            ek = os.environ.get('DENEME_EK', '').strip()
            hedef = os.path.join(KOK, 'deneme-ses', f"{dil}-{m['id']}-{ek}.mp3") if ek else os.path.join(klasor, m['id'] + '.mp3')
            os.makedirs(os.path.dirname(hedef), exist_ok=True)
            if os.path.exists(hedef) and not zorla:
                rapor['atlanan'].append(f'{dil}/{m["id"]}'); continue
            yazi = metin_yap(m, dil)
            STAB = float(os.environ.get('STABILITE') or 0.9)
            ayar = {'stability': STAB, 'similarity_boost': 0.85} if 'v4' in model else {'stability': 0.5, 'similarity_boost': 0.85, 'style': 0.15, 'use_speaker_boost': True}
            govde = {'text': yazi, 'model_id': model, 'voice_settings': ayar, 'language_code': dil}
            try:
                b = istek(f'/text-to-speech/{sesler[dil]}?output_format=mp3_44100_128', govde, ham=True)
            except RuntimeError as e:
                if 'language_code' in str(e):
                    govde.pop('language_code'); b = istek(f'/text-to-speech/{sesler[dil]}?output_format=mp3_44100_128', govde, ham=True)
                else:
                    raise
            esitle(b, hedef)
            rapor['karakter'] += len(yazi); rapor['uretilen'].append(f'{dil}/{m["id"]}')
            print(f'✓ {dil}/{m["id"]}  {len(yazi)} karakter', flush=True)
    liste_yaz()
    json.dump(rapor, open(os.path.join(KOK, 'okuma-rapor.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in rapor.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
