# Meta Horizon mağaza kapaklarını store/meta/kapak.html'den üretir (Playwright, yerel dosya).
# Kullanım: python3 araclar/meta-kapak.py
import asyncio, os
from playwright.async_api import async_playwright
from PIL import Image

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
M = os.path.join(KOK, 'store', 'meta')
# dosya, genişlik, yükseklik, sorgu
KAPAKLAR = [
    ('kapak-yatay-2560x1440', 2560, 1440, 's=210'),
    ('kapak-hero-3000x900', 3000, 900, 's=200'),
    ('kapak-kare-1440x1440', 1440, 1440, 's=150'),
    ('kapak-dikey-1008x1440', 1008, 1440, 's=150&dikey'),
    ('kapak-mini-1080x360', 1080, 360, 's=86'),
    ('logo-2400x600', 2400, 600, 's=230&logo'),
]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for ad, w, h, q in KAPAKLAR:
            pg = await b.new_page(viewport={'width': w, 'height': h})
            await pg.goto('file://' + os.path.join(M, 'kapak.html') + '?' + q)
            await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(300)
            await pg.screenshot(path=os.path.join(M, ad + '.png'), omit_background='logo' in q)
            await pg.close()
        await b.close()
    Image.open(os.path.join(KOK, 'assets', 'icon-only.png')).resize((512, 512), Image.LANCZOS).save(os.path.join(M, 'simge-512x512.png'))
    print('tamam')

asyncio.run(main())
