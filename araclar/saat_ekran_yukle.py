# Apple Watch ekran görüntülerini App Store'daki düzenlenebilir sürüme yükler (yalnız saat setleri; telefon/iPad setlerine dokunmaz).
# Girdi: store/appstore/ekran/saat-{tr,en}-*.png ; ortam SAAT_TIPI (ör. APP_WATCH_SERIES_10)
import jwt, time, json, os, glob, hashlib, urllib.request, urllib.error
KID=os.environ['ASC_KEY_ID']; ISS=os.environ['ASC_ISSUER_ID']; BUNDLE='com.anduv.nutukakisi'; TIP=os.environ['SAAT_TIPI']
KEY=open(os.path.expanduser(f'~/private_keys/AuthKey_{KID}.p8')).read()
def tok(): return jwt.encode({'iss':ISS,'exp':int(time.time())+900,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID})
def api(m,p,b=None):
    r=urllib.request.Request('https://api.appstoreconnect.apple.com/'+p,method=m,data=json.dumps(b).encode() if b is not None else None,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(r) as f: t=f.read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: print(m,p.split('?')[0],e.code,e.read().decode()[:400]); return None
AID=api('GET',f'v1/apps?filter[bundleId]={BUNDLE}')['data'][0]['id']
vs=api('GET',f'v1/apps/{AID}/appStoreVersions?filter[platform]=IOS&limit=10')['data']
v=next(x for x in vs if x['attributes']['appStoreState'] in ('PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED'))
print('sürüm',v['attributes']['versionString'])
for l in api('GET',f"v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
    lc='tr' if l['attributes']['locale'].startswith('tr') else 'en'
    sets=api('GET',f"v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")['data']
    print(l['attributes']['locale'],'setler:',[s['attributes']['screenshotDisplayType'] for s in sets])
    for s in sets:
        if 'WATCH' in s['attributes']['screenshotDisplayType']:
            for sc in api('GET',f"v1/appScreenshotSets/{s['id']}/appScreenshots?limit=50")['data']: api('DELETE',f"v1/appScreenshots/{sc['id']}")
            if s['attributes']['screenshotDisplayType']!=TIP: api('DELETE',f"v1/appScreenshotSets/{s['id']}")
    SID=next((s['id'] for s in sets if s['attributes']['screenshotDisplayType']==TIP),None)
    if not SID: SID=api('POST','v1/appScreenshotSets',{'data':{'type':'appScreenshotSets','attributes':{'screenshotDisplayType':TIP},'relationships':{'appStoreVersionLocalization':{'data':{'type':'appStoreVersionLocalizations','id':l['id']}}}}})['data']['id']
    n=0
    for f in sorted(glob.glob(f'store/appstore/ekran/saat-{lc}-*.png')):
        bb=open(f,'rb').read()
        r=api('POST','v1/appScreenshots',{'data':{'type':'appScreenshots','attributes':{'fileName':os.path.basename(f),'fileSize':len(bb)},'relationships':{'appScreenshotSet':{'data':{'type':'appScreenshotSets','id':SID}}}}})
        if not r: continue
        for op in r['data']['attributes']['uploadOperations']:
            urllib.request.urlopen(urllib.request.Request(op['url'],method=op['method'],data=bb[op['offset']:op['offset']+op['length']],headers={h['name']:h['value'] for h in op['requestHeaders']})).read()
        if api('PATCH',f"v1/appScreenshots/{r['data']['id']}",{'data':{'type':'appScreenshots','id':r['data']['id'],'attributes':{'uploaded':True,'sourceFileChecksum':hashlib.md5(bb).hexdigest()}}}) is not None: n+=1
    print(l['attributes']['locale'],TIP,n,'görsel yüklendi')
time.sleep(30)
for l in api('GET',f"v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
    for s in api('GET',f"v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")['data']:
        st=[(sc['attributes'].get('assetDeliveryState') or {}).get('state') for sc in api('GET',f"v1/appScreenshotSets/{s['id']}/appScreenshots?limit=50")['data']]
        print(l['attributes']['locale'],s['attributes']['screenshotDisplayType'],st)
