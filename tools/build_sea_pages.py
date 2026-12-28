#!/usr/bin/env python3
"""Generate sea-2m.html, sea-5m.html, sea-level.html (slider) for FLEV.
Data: sea-stats.json, sea-areas.json, sea-houses.json, sea-*.png overlays,
sea-dem.png (encoded DEM for client-side slider). Run build_sea_maps.py first.
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
stats = json.load(open(ROOT / 'sea-stats.json'))
areas = json.load(open(ROOT / 'sea-areas.json'))
houses = json.load(open(ROOT / 'sea-houses.json'))
BOUNDS = stats['bounds']

CSS = """
:root{--ink:#17202a;--mut:#5b6b7a;--line:#d9e1e8;--bg:#f7f9fb;--card:#fff;--link:#0b62c4;color-scheme:light}
html[data-theme="dark"]{--ink:#e8eef4;--mut:#9fb0bf;--line:#2c3a46;--bg:#10161c;--card:#1a232c;--link:#6db3f2;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,system-ui,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:14px 16px 4px}h1{font-size:20px;margin:0}.sub{color:var(--mut);font-size:12.5px;margin-top:2px}
.tabs{display:flex;gap:8px;padding:8px 12px;flex-wrap:wrap;align-items:center}
.tabs a button,.tabs button{padding:8px 12px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font-size:13.5px;cursor:pointer}
.tabs button.on{background:var(--ink);color:var(--bg)}
#map{height:68vh;margin:8px;border-radius:12px;z-index:0}
.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:8px;padding:12px 14px;font-size:14px;line-height:1.5}
.panel h2{font-size:16px;margin:4px 0 6px}.panel ul{margin:6px 0;padding-left:20px}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);padding:2px 16px}
.sw{display:inline-block;width:14px;height:14px;border-radius:3px;vertical-align:-2px;margin-right:4px}
table{border-collapse:collapse;font-size:13px;width:100%}th,td{padding:5px 8px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}
a{color:var(--link);text-decoration:none}
.sliderwrap{display:flex;gap:12px;align-items:center;padding:10px 16px;flex-wrap:wrap}
input[type=range]{flex:1;min-width:180px;height:32px}
#lvl{font-size:20px;font-weight:800;min-width:150px}
.preset{padding:8px 14px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font-size:14px;cursor:pointer}
"""

THEME_JS = """
function applyTheme(){var t=localStorage.getItem('flev-theme')||'auto';var d=t==='dark'||(t==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.dataset.theme=d?'dark':'light';var b=document.getElementById('tTheme');if(b)b.textContent=t==='auto'?'◐ Auto':t==='dark'?'☾ Dark':'☀ Light';}
function cycleTheme(){var t=localStorage.getItem('flev-theme')||'auto';localStorage.setItem('flev-theme',t==='auto'?'light':t==='light'?'dark':'auto');applyTheme();}
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',applyTheme);
"""

def head(title):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<script>(function(){{var t=localStorage.getItem('flev-theme')||'auto';var d=t==='dark'||(t==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.dataset.theme=d?'dark':'light';}})();</script>
<title>{title} — FLEV</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>{CSS}</style></head><body>"""

def tabs(active):
    items = [('index.html', '🏡 Houses'), ('sea-level.html', '🌊 Sea slider'),
             ('sea-2m.html', '+2 m'), ('sea-5m.html', '+5 m')]
    out = '<div class="tabs">'
    for href, label in items:
        cls = ' class="on"' if href == active else ''
        out += f'<a href="{href}"><button type="button"{cls}>{label}</button></a>'
    out += '<button id="tTheme" type="button" onclick="cycleTheme()"></button></div>'
    return out

ASSUMPTIONS = """<div class="panel"><h2>How this was made, and its limits</h2>
<p>Real elevation data: AWS Terrarium DEM tiles (SRTM/GMTED-derived, zoom 12, ~34 m/pixel),
Sarasota to Englewood, coast to North Port / Lakewood Ranch. Inundation is
<b>connected</b>: water floods in from the Gulf, bays, Intracoastal and creeks
(flood-fill), not a pure bathtub, so isolated low spots behind high ground stay dry.</p>
<p>Water level = sea-level rise + 0.3 m for today's mean higher high water
(Sarasota MHHW is roughly 0.3 m above the DEM's mean-sea-level datum; NAVD88 vs
MHHW here is a few tenths of a metre, small next to 2–5 m scenarios).
Screening level only: no erosion, subsidence, storm surge, rainfall, seawalls,
or future defenses. DEM includes tree canopy/buildings in places, so treat any
single house elevation as ±1 m. Not a survey, not insurance advice.</p></div>"""

LEGEND = """<div class="legend">
<span><span class="sw" style="background:#0848a0"></span>deep new water</span>
<span><span class="sw" style="background:#1e82dc"></span>flooded</span>
<span><span class="sw" style="background:#5ab4f5"></span>shallow fringe (&lt;0.5 m)</span>
<span>● house pin, color = FLEV score, tap for elevation</span></div>"""

def area_table():
    rows = ''.join(
        f"<tr><td>{k}</td><td>{v['median_m']}</td><td>{v['flood2_pct']}%</td><td>{v['flood5_pct']}%</td></tr>"
        for k, v in areas.items())
    return f"""<div class="panel"><h2>Neighborhood elevation scoreboard</h2>
<p>Median ground elevation (m) and share of today's land flooded, per area box, from the same DEM.</p>
<table><tr><th>Area</th><th>Median m</th><th>+2 m flooded</th><th>+5 m flooded</th></tr>{rows}</table></div>"""

PINS_JS = f"""
const HOUSES={json.dumps(houses)};
HOUSES.forEach(h=>{{
 const col=h.overall>=70?'#2e9e4f':h.overall>=55?'#f5d13d':'#e5484d';
 L.circleMarker([h.lat,h.lng],{{radius:9,color:'#fff',weight:2,fillColor:col,fillOpacity:.95}}).addTo(map)
  .bindPopup(`<b>${{h.address}}</b><br>${{h.area}} · $${{Math.round(h.price/1000)}}K · score <b>${{h.overall}}/100</b><br>Ground ≈ <b>${{h.elev_m}} m</b> above sea level<br><a href="${{h.url}}" target="_blank">Listing ↗</a>`);
}});
"""

def static_page(rise, title, body_html):
    s = stats['scenarios'][str(rise)]
    return f"""{head(title)}
<header><h1>🌊 {title}</h1>
<div class="sub">Sarasota–Venice coast if sea level rises {rise} m ({rise*3.281:.1f} ft) above today.
{ s['newly_flooded_km2'] } km² of today's land in this map floods ({s['pct_land_flooded']}% of land shown).</div></header>
{tabs(f'sea-{rise}m.html')}
<div id="map"></div>
{LEGEND}
{body_html}
{area_table()}
{ASSUMPTIONS}
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
{THEME_JS}applyTheme();
const map=L.map('map').fitBounds({json.dumps(BOUNDS)});
L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'© OpenStreetMap'}}).addTo(map);
L.imageOverlay('sea-{rise}m.png',{json.dumps(BOUNDS)},{{opacity:0.85}}).addTo(map);
{PINS_JS}
</script></body></html>"""

BODY_2M = """<div class="panel"><h2>What goes under at +2 m</h2>
<ul>
<li><b>Barrier islands mostly go:</b> Lido/St Armands 83% flooded, Siesta Key 60%, Casey Key 42%, Longboat Key 44%. What remains is dune-ridge scraps, cut off at high tide. Beachfront as we know it is gone; the beach moves to the mainland shore.</li>
<li><b>Bayfront and creek corridors:</b> downtown Sarasota bayfront floods (20% of the downtown box, the low western edge), Phillippi Creek, Whitaker Bayou, Blackburn Bay and the Intracoastal widen into real estuaries.</li>
<li><b>Venice island 29% flooded, Nokomis 37%, Port Charlotte 53%.</b> Venice's downtown ridge (median 3.4 m) survives as an island; its edges and the airport side go.</li>
<li><b>Our FLEV houses:</b> only 4 of 34 sit below the +2 m water level, all low condos (Laguna Dr Venice 1.1 m, Clipper Way Nokomis 1.2 m, Main St and S Osprey downtown ~2 m). The top of the list (Bandoni 4.2 m, Conchfish 4.8 m, Meadow Run 3.7 m, Palmaria 4.1 m) stays dry.</li>
</ul>
<h2>Sweet spots: dry land that becomes waterfront</h2>
<ul>
<li><b>Gulf Gate / South Sarasota (median 4.9 m, 13% flooded):</b> the mainland ridge facing a drowned Siesta. Phillippi Creek becomes a wide bay on its west side. This is the best +2 m bet in our search area: real neighborhood, now effectively bayfront.</li>
<li><b>Palmer Ranch west edge (median 5.0 m, 2% flooded):</b> barely touched, and Little Sarasota Bay/Intracoastal shoreline moves to its doorstep.</li>
<li><b>Venice mainland, Jacaranda/Rapalo (median 3.8 m, 4% flooded):</b> Bandoni country. Dry, with the Myakka River and Intracoastal widening nearby. Becomes near-waterfront without being in the water.</li>
<li><b>Osprey mainland east of US-41 (median 4.0 m, 14% flooded):</b> Blackburn Bay eats the west side; the ridge along the trail stays and gains a shoreline.</li>
<li><b>Downtown Sarasota ridge (median 5.4 m):</b> bayfront floods, the ridge a few blocks east becomes the new waterfront downtown.</li>
<li><b>Englewood mainland (median 4.6 m, 12% flooded)</b> similar story south.</li>
</ul>
<p>Rule of thumb at +2 m: buy the mainland ridge at 3.5–6 m facing today's barrier islands. That is exactly Gulf Gate, Osprey, Palmer Ranch west, and Venice mainland, which is where our list already sits.</p></div>"""

BODY_5M = """<div class="panel"><h2>What goes under at +5 m</h2>
<ul>
<li><b>The coast moves miles inland.</b> 1,099 km² floods, a third of the land on this map. Barrier islands are gone (84–98% flooded), Nokomis 99%, Venice island 97%, Osprey 95%, Venice mainland 90%, Port Charlotte 99%.</li>
<li><b>Our whole current search area is mostly water:</b> Gulf Gate 60% flooded, Palmer Ranch 57%, Englewood 60%, North Port 66%, downtown Sarasota 49%. Sarasota Bay, Phillippi Creek and the Myakka merge into one big estuary system.</li>
<li><b>Our FLEV houses:</b> 25 of 34 sit below the +5 m water level, including the entire top 5 (Bandoni 4.2 m, Conchfish 4.8 m). Only 9 stay dry, all inland Palmer Ranch / Palm Aire / downtown ridge: Donnington Ct 6.6 m, Fairlinks Ct 5.8 m, Cinnamon Dr and Prosperity Cir 6.2 m, Jefferson Ave 9.2 m among them.</li>
</ul>
<h2>Sweet spots: the new waterfront at +5 m</h2>
<ul>
<li><b>The Meadows / east Sarasota (median 8.9 m, 0% flooded)</b> and <b>Fruitville–I-75 corridor (median 11.5 m, 0%)</b>: high, dry, and the flooded Phillippi/Bowlees creek system puts shoreline at their western edge. This is the +5 m Gulf Gate.</li>
<li><b>Lakewood Ranch south (median 12.0 m, 3% flooded):</b> the high ground. Its southern/western edges gain estuary frontage; the interior stays a normal suburb, now the coastal city.</li>
<li><b>Palm Aire / University (median 5.8 m, 36% flooded)</b> and <b>Deer Hollow / north Sarasota (median 6.3 m, 24%)</b>: Anne's two houses sit in exactly this band. Partially flooded, ridges become peninsulas and islands with real waterfront.</li>
<li><b>Myakka area (median 7.7 m, 26% flooded):</b> river becomes a wide tidal estuary; high banks east of it become waterfront ranch country.</li>
<li><b>East Palmer Ranch remnants:</b> the higher eastern pockets (Donnington 6.6 m) survive as islands in the new bay. Scenic, but access and services are the question.</li>
</ul>
<p>Rule of thumb at +5 m: the Izmir-like life moves to the 7–14 m ridge: Meadows, Fruitville east, Lakewood Ranch, Palm Aire. Everything we are shopping for today at 3–5 m is a +2 m house, not a +5 m house. That is fine for a vacation home horizon, but it prices the long-term risk honestly.</p></div>"""

SLIDER = f"""{head('Sea level slider')}
<header><h1>🌊 Sea level slider</h1>
<div class="sub">Drag from 0 to 10 m. Blue is connected flooding from the Gulf/bays/creeks, computed live in your browser from the same elevation grid as the +2 m / +5 m maps.</div></header>
{tabs('sea-level.html')}
<div class="sliderwrap">
 <span id="lvl">+2.0 m · 6.6 ft</span>
 <input type="range" id="rise" min="0" max="10" step="0.1" value="2" aria-label="Sea level rise in metres">
 <button class="preset" onclick="setRise(0)">Today</button>
 <button class="preset" onclick="setRise(2)">+2 m</button>
 <button class="preset" onclick="setRise(5)">+5 m</button>
</div>
<div id="map"></div>
{LEGEND}
<div class="panel"><h2>Reading it</h2>
<p>At <b>+2 m</b> the barrier islands largely drown and the mainland ridge
(Gulf Gate, Palmer Ranch west, Osprey, Venice mainland) becomes the waterfront.
At <b>+5 m</b> most of today's search area is water and the new coast sits at
the Meadows / Fruitville / Lakewood Ranch ridge. Full write-ups:
<a href="sea-2m.html">+2 m map</a> · <a href="sea-5m.html">+5 m map</a>.</p></div>
{area_table()}
{ASSUMPTIONS}
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
{THEME_JS}applyTheme();
const BOUNDS={json.dumps(BOUNDS)};
const map=L.map('map').fitBounds(BOUNDS);
L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'© OpenStreetMap'}}).addTo(map);
{PINS_JS}
// --- client-side connected inundation on encoded DEM (sea-dem.png) ---
// elevation encoded: value=(R<<8|G), elev = value/20 - 5 metres. Grid 1024x1280 (~68 m/px).
let GW=0,GH=0,ELEV=null,overlay=null,pending=false;
const cvs=document.createElement('canvas');
function loadDEM(){{
 const img=new Image();
 img.onload=()=>{{
  GW=img.width;GH=img.height;cvs.width=GW;cvs.height=GH;
  const cx=cvs.getContext('2d');cx.drawImage(img,0,0);
  const d=cx.getImageData(0,0,GW,GH).data;
  ELEV=new Float32Array(GW*GH);
  for(let i=0;i<GW*GH;i++)ELEV[i]=(((d[i*4]<<8)|d[i*4+1])/20)-5;
  overlay=L.imageOverlay(cvs.toDataURL(),BOUNDS,{{opacity:0.85}}).addTo(map);
  render(+document.getElementById('rise').value);
 }};
 img.src='sea-dem.png';
}}
function render(rise){{
 if(!ELEV)return;
 const level=rise+0.3, N=GW*GH;
 const flooded=new Uint8Array(N), queue=new Int32Array(N); let qh=0,qt=0;
 const seed=i=>{{if(!flooded[i]&&ELEV[i]<level){{flooded[i]=1;queue[qt++]=i;}}}};
 // seeds: open water today (elev<=0.05) touching west/north/south edges (Gulf side)
 for(let y=0;y<GH;y++){{seed(y*GW);seed(y*GW+1);seed(y*GW+2);}}
 for(let x=0;x<GW;x++){{seed(x);seed((GH-1)*GW+x);}}
 // also seed any below-level pixel that is open water today and connected via BFS handles rest
 while(qh<qt){{
  const i=queue[qh++],x=i%GW;
  if(x>0)seed(i-1); if(x<GW-1)seed(i+1);
  if(i>=GW)seed(i-GW); if(i<N-GW)seed(i+GW);
 }}
 const cx=cvs.getContext('2d'),out=cx.createImageData(GW,GH),od=out.data;
 for(let i=0;i<N;i++){{
  if(!flooded[i])continue;
  const depth=level-ELEV[i],o=i*4;
  if(ELEV[i]<=0.3){{od[o]=8;od[o+1]=72;od[o+2]=160;od[o+3]=120;}}
  else if(depth<=0.5){{od[o]=90;od[o+1]=180;od[o+2]=245;od[o+3]=150;}}
  else if(depth>rise*0.6){{od[o]=8;od[o+1]=72;od[o+2]=160;od[o+3]=190;}}
  else{{od[o]=30;od[o+1]=130;od[o+2]=220;od[o+3]=165;}}
 }}
 cx.putImageData(out,0,0);
 if(overlay)overlay.setUrl(cvs.toDataURL());
}}
function setRise(v){{const s=document.getElementById('rise');s.value=v;onSlide();}}
function onSlide(){{
 const v=+document.getElementById('rise').value;
 document.getElementById('lvl').textContent='+'+v.toFixed(1)+' m · '+(v*3.281).toFixed(1)+' ft';
 if(pending)return;pending=true;
 requestAnimationFrame(()=>{{pending=false;render(v);}});
}}
document.getElementById('rise').addEventListener('input',onSlide);
loadDEM();
</script></body></html>"""

(ROOT / 'sea-2m.html').write_text(static_page(2, 'Sea level +2 m', BODY_2M))
(ROOT / 'sea-5m.html').write_text(static_page(5, 'Sea level +5 m', BODY_5M))
(ROOT / 'sea-level.html').write_text(SLIDER)
print('wrote sea-2m.html sea-5m.html sea-level.html')
