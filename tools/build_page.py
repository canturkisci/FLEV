#!/usr/bin/env python3
"""Rebuild index.html from houses.json + feedback.json using tools/template.html."""
import json, re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = json.load(open(root/'houses.json'))
feedback = json.load(open(root/'feedback.json')).get('houses', {})
def short(k,a,r):
    a=str(a or '')
    if k=='price': return f"${r['price']//1000}K"
    if k=='hoa':
        m=re.search(r'\$[\d,]+/mo',a); return m.group(0) if m else a[:18]
    if k=='tax':
        m=re.search(r'\$[\d,]+/yr',a); return m.group(0) if m else a[:18]
    if k=='flood': return ('Zone '+a)[:18] if len(a)<4 else a[:18]
    if k=='space': return f"{r.get('beds')}bd {r.get('sqft')}sf"
    if k=='beach': return a.split('/')[0].strip()[:20]
    if k=='insurance': return a.replace('est. ','').split('(')[0].strip()[:20]
    if k=='roof': return a.split(';')[0].split(',')[0][:20]
    if k=='condition': return f"Built {r.get('year_built')}"
    if k=='life': return r['area'][:20]
    return a[:20]
keymap={'beach':'beach','life':'daily_life','space':'space','flood':'flood','insurance':'insurance','roof':'roof','hoa':'hoa_fees','tax':'tax','price':'price_value','condition':'condition'}
out=[]
for r in rows:
    parts=r['address'].rsplit(',',2)
    addr=parts[0]; city=', '.join(parts[1:]).strip()
    fb=feedback.get(r['address'],{})
    h={'addr':addr,'city':city,'area':r['area'],'price':f"${r['price']//1000}K",'priceNum':r['price'],
       'url':r['listing_url'],'lat':r.get('lat'),'lng':r.get('lng'),'photo':r.get('photo_url') or '',
       'scores':{k:r['scores'][v] for k,v in keymap.items()},
       'actuals':{k:[short(k,r['actuals'].get(v),r), str(r['actuals'].get(v,''))+' | '+str(r.get('source_notes',''))] for k,v in keymap.items()},
       'beds':r.get('beds'),'baths':r.get('baths'),'pool':r.get('pool','unknown'),
       'hoaMo':(lambda m:int(m.group(1).replace(',','')) if m else None)(re.search(r'\$([\d,]+)/mo',str(r['actuals'].get('hoa_fees','')))),
       'floodFree':(True if re.match(r'^(X\b|X500|Outside high-risk)',str(r['actuals'].get('flood',''))) else False if re.match(r'^(AE|VE|A\b|V\b)',str(r['actuals'].get('flood',''))) else None),
       'feedback':fb}
    h['overall']=sum(h['scores'].values())
    out.append(h)
out.sort(key=lambda x:-x['overall'])
tpl=open(root/'tools/template.html').read()
maps_link=(root/'maps_link.txt').read_text().strip() if (root/'maps_link.txt').exists() else 'https://www.google.com/maps'
html=tpl.replace('__DATA__',json.dumps(out)).replace('__MAPS_LINK__',maps_link)
open(root/'index.html','w').write(html)
print(f"built index.html with {len(out)} houses")
