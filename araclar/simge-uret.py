# Nutuk Salonu: assets/icon.svg'den bütün simge ve açılış görsellerini üretir.
# iOS AppIcon, Android mipmap (eski + uyarlanır katmanlar), açılış ekranları (iOS + Android, gece dahil),
# www/icon.svg, Play simgesi ve öne çıkan grafik. Bayrak, arma, kişi yüzü yok (HUKUK.md).
# Kullanım: python3 araclar/simge-uret.py   (rsvg-convert ve Pillow gerekir)
import io, os, re, shutil, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SVG = os.path.join(KOK, 'assets', 'icon.svg')
YAZI = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
LAC1, LAC2, ALTIN, KREM = (36, 63, 110), (12, 24, 48), (240, 196, 98), (214, 224, 244)

def svg_png(svg_metin, boy):
    p = subprocess.run(['rsvg-convert', '-w', str(boy), '-h', str(boy)], input=svg_metin.encode(), capture_output=True, check=True)
    return Image.open(io.BytesIO(p.stdout)).convert('RGBA')

kaynak = open(SVG, encoding='utf-8').read()
# Yalnız çizim (zemin ve ışık yok), uyarlanır simge güvenli alanına sığacak kadar küçük
ic = re.search(r'</defs>(.*)</svg>', kaynak, re.S).group(1)
ic = re.sub(r'\s*<rect width="512" height="512"[^>]*/>', '', ic, count=1)
ic = re.sub(r'\s*<circle cx="256" cy="200" r="230"[^>]*/>', '', ic, count=1)
defs = re.search(r'<defs>.*</defs>', kaynak, re.S).group(0)
on_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">' + defs + \
    '<g transform="translate(256 256) scale(.56) translate(-256 -286)">' + ic + '</g></svg>'
zemin_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">' + defs + \
    '<rect width="512" height="512" fill="url(#bg)"/><circle cx="256" cy="200" r="230" fill="url(#isik)"/></svg>'

tam = svg_png(kaynak, 1024)
tam.convert('RGB').save(os.path.join(KOK, 'assets', 'icon-only.png'))
svg_png(on_svg, 1024).save(os.path.join(KOK, 'assets', 'icon-foreground.png'))
svg_png(zemin_svg, 1024).convert('RGB').save(os.path.join(KOK, 'assets', 'icon-background.png'))
shutil.copyfile(SVG, os.path.join(KOK, 'www', 'icon.svg'))

# iOS
tam.convert('RGB').save(os.path.join(KOK, 'ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png'))

# Android mipmap
on, arka = Image.open(os.path.join(KOK, 'assets', 'icon-foreground.png')), Image.open(os.path.join(KOK, 'assets', 'icon-background.png'))
res = os.path.join(KOK, 'android/app/src/main/res')
for d in sorted(os.listdir(res)):
    if not d.startswith('mipmap-') or d.endswith('-v26'): continue
    for ad in ('ic_launcher', 'ic_launcher_round', 'ic_launcher_foreground', 'ic_launcher_background'):
        p = os.path.join(res, d, ad + '.png')
        if not os.path.exists(p): continue
        n = Image.open(p).size[0]
        if ad == 'ic_launcher_foreground': im = on.resize((n, n), Image.LANCZOS)
        elif ad == 'ic_launcher_background': im = arka.resize((n, n), Image.LANCZOS).convert('RGB')
        else:
            # eski (v26 öncesi) simge: zemin + çizim; yuvarlakta daire maskesi
            k = tam.resize((n, n), Image.LANCZOS)
            m = Image.new('L', (n, n), 0)
            if ad == 'ic_launcher_round': ImageDraw.Draw(m).ellipse((0, 0, n - 1, n - 1), fill=255)
            else: ImageDraw.Draw(m).rounded_rectangle((0, 0, n - 1, n - 1), int(n * .18), fill=255)
            im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); im.paste(k, (0, 0), m)
        im.save(p)

def zemin(W, H):
    im = Image.new('RGB', (W, H), LAC2)
    g = Image.new('L', (W, H), 0); r = max(W, H) * .42
    ImageDraw.Draw(g).ellipse((W / 2 - r, H * .42 - r, W / 2 + r, H * .42 + r), fill=255)
    g = g.filter(ImageFilter.GaussianBlur(max(W, H) * .16))
    return Image.composite(Image.new('RGB', (W, H), LAC1), im, g)

def kart(boy):
    """Altın çerçeveli, yuvarlak köşeli simge kartı (gölgesiyle)."""
    ic = tam.resize((boy, boy), Image.LANCZOS)
    m = Image.new('L', (boy, boy), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, boy - 1, boy - 1), int(boy * .22), fill=255)
    c = Image.new('RGBA', (boy, boy), (0, 0, 0, 0)); c.paste(ic, (0, 0), m)
    ImageDraw.Draw(c).rounded_rectangle((1, 1, boy - 2, boy - 2), int(boy * .22), outline=ALTIN + (150,), width=max(2, boy // 70))
    return c

def ad_ciz(d, x, y, boy, ortala=True):
    f = ImageFont.truetype(YAZI, boy)
    a, b = 'Nutuk ', 'Salonu'
    wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
    x0 = x - (wa + wb) / 2 if ortala else x
    d.text((x0, y), a, font=f, fill=(255, 255, 255)); d.text((x0 + wa, y), b, font=f, fill=ALTIN)

def acilis(W, H):
    im = zemin(W, H); d = ImageDraw.Draw(im)
    s = min(W, H); k = int(s * (.34 if H >= W else .3))
    y = int(H * .5 - k * (.95 if H >= W else 1.0))
    golge = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(golge).rounded_rectangle((W // 2 - k // 2, y + k // 18, W // 2 + k // 2, y + k + k // 18), int(k * .22), fill=(0, 0, 0, 120))
    im.paste(golge.filter(ImageFilter.GaussianBlur(k // 14)), (0, 0), golge.filter(ImageFilter.GaussianBlur(k // 14)))
    c = kart(k); im.paste(c, (W // 2 - k // 2, y), c)
    ty = y + k + int(k * .14)
    ad_ciz(d, W / 2, ty, int(k * .2))
    f2 = ImageFont.truetype(YAZI, int(k * .075)); t = 'Bir Mr. Anduv! yapımıdır.'
    d.text((W / 2 - d.textlength(t, font=f2) / 2, ty + int(k * .3)), t, font=f2, fill=KREM)
    return im

usta = acilis(2732, 2732)
usta.save(os.path.join(KOK, 'assets', 'splash.png')); usta.save(os.path.join(KOK, 'assets', 'splash-dark.png'))
iosd = os.path.join(KOK, 'ios/App/App/Assets.xcassets/Splash.imageset')
for f in os.listdir(iosd):
    if f.endswith('.png'): acilis(*Image.open(os.path.join(iosd, f)).size).save(os.path.join(iosd, f))
for d in os.listdir(res):
    p = os.path.join(res, d, 'splash.png')
    if os.path.exists(p): acilis(*Image.open(p).size).save(p)

# Play: simge ve öne çıkan grafik
play = os.path.join(KOK, 'store/gorseller/play')
tam.convert('RGB').resize((512, 512), Image.LANCZOS).save(os.path.join(play, 'simge-512.png'))
W, H = 1024, 500
im = zemin(W, H); d = ImageDraw.Draw(im)
c = kart(276); im.paste(c, (64, (H - 276) // 2 - 6), c)
ad_ciz(d, 386, 132, 54, ortala=False)
f = ImageFont.truetype(YAZI, 25)
d.text((388, 222), 'Nutuk ve söylevler özgün hâliyle,', font=f, fill=KREM)
d.text((388, 256), 'altında bugünün Türkçesiyle', font=f, fill=KREM)
d.text((388, 312), 'Bir Mr. Anduv! yapımıdır.', font=ImageFont.truetype(YAZI, 19), fill=ALTIN)
d.rectangle((0, H - 8, W, H), fill=(200, 16, 46))
im.save(os.path.join(play, 'one-cikan-grafik-1024x500.png'))
print('tamam')
