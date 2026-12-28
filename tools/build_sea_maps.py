#!/usr/bin/env python3
"""Sea-level-rise overlays for FLEV from AWS Terrarium elevation tiles.

Method: connected inundation (flood-fill from open water) on a DEM.
Elevation: Terrarium tiles (SRTM/GMTED-derived, approx metres above mean
sea level). Scenario water level = rise + MHHW_OFFSET (Sarasota MHHW is
roughly 0.3 m above MSL/NAVD88-ish datum; screening assumption, stated
on the pages). No erosion, subsidence, storm surge, or flood defenses.
Outputs: sea-2m.png, sea-5m.png (transparent blue overlays),
sea-stats.json (bounds, area stats, sample-point elevations).
"""
import io, json, math, pathlib, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = pathlib.Path('/tmp/flev-terrarium'); CACHE.mkdir(exist_ok=True)
Z = 12
# tile range covering Longboat/Sarasota -> Englewood, coast -> North Port/LWR
X0, X1, Y0, Y1 = 1106, 1113, 1721, 1730
MHHW_OFFSET = 0.3  # m, approx Sarasota MHHW above DEM datum

def tile_bounds(x, y, z):
    n = 2 ** z
    lng = lambda xx: xx / n * 360 - 180
    lat = lambda yy: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / n))))
    return lat(y), lng(x), lat(y + 1), lng(x + 1)  # N, W, S, E

def fetch(x, y):
    p = CACHE / f'{Z}_{x}_{y}.png'
    if not p.exists():
        url = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png'
        req = urllib.request.Request(url, headers={'User-Agent': 'FLEV-sea-maps/1.0'})
        p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return np.asarray(Image.open(io.BytesIO(p.read_bytes())).convert('RGB'), dtype=np.float64)

tiles = {}
for y in range(Y0, Y1 + 1):
    for x in range(X0, X1 + 1):
        tiles[(x, y)] = fetch(x, y)
H = (Y1 - Y0 + 1) * 256; W = (X1 - X0 + 1) * 256
rgb = np.zeros((H, W, 3))
for (x, y), t in tiles.items():
    rgb[(y - Y0) * 256:(y - Y0 + 1) * 256, (x - X0) * 256:(x - X0 + 1) * 256] = t
elev = (rgb[:, :, 0] * 256 + rgb[:, :, 1] + rgb[:, :, 2] / 256) - 32768
north, west, _, _ = tile_bounds(X0, Y0, Z)
_, _, south, east = tile_bounds(X1, Y1, Z)
print(f'DEM {W}x{H}px bounds N{north:.4f} S{south:.4f} W{west:.4f} E{east:.4f}')
print(f'elev min {elev.min():.1f} max {elev.max():.1f} median land {np.median(elev[elev>0.5]):.1f}')

def px(lat, lng):
    n = 2 ** Z
    fx = (lng + 180) / 360 * n; fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return int((fy - Y0) * 256), int((fx - X0) * 256)

def elev_at(lat, lng, r=2):
    i, j = px(lat, lng)
    return float(np.median(elev[max(0,i-r):i+r+1, max(0,j-r):j+r+1]))

# pixel ground size (m), varies little over bbox
m_per_px = 40075016.686 * math.cos(math.radians(27.2)) / (2 ** Z * 256)
px_km2 = (m_per_px / 1000) ** 2

stats = {'bounds': [[south, west], [north, east]], 'mhhw_offset_m': MHHW_OFFSET,
         'zoom': Z, 'm_per_px': round(m_per_px, 1), 'scenarios': {}}
land_today = elev > MHHW_OFFSET  # approx dry at today's high tide
for rise in (2, 5):
    level = rise + MHHW_OFFSET
    below = elev < level
    # connected inundation: label below-level regions, keep those touching
    # open water seeds (pixels at/below today's sea connected to map edge water)
    lab, n = ndimage.label(below)
    seeds = np.zeros_like(below)
    seeds[elev <= 0.05] = True
    seed_labels = set(np.unique(lab[seeds])) - {0}
    # only seed components that reach the western/southern map edge (Gulf side)
    edge = np.zeros_like(below); edge[:, :3] = True; edge[-3:, :] = True; edge[:3, :] = True
    edge_labels = set(np.unique(lab[edge & (elev <= 0.05)])) - {0}
    keep = seed_labels & edge_labels
    flooded = np.isin(lab, list(keep)) if keep else np.zeros_like(below)
    new_flood = flooded & land_today
    # overlay: deep blue where newly flooded, lighter where already water
    img = np.zeros((H, W, 4), dtype=np.uint8)
    depth = level - elev
    img[flooded & (depth > rise * 0.6)] = (8, 72, 160, 190)
    img[flooded & (depth <= rise * 0.6)] = (30, 130, 220, 165)
    img[new_flood & (depth <= 0.5)] = (90, 180, 245, 150)  # shallow fringe
    Image.fromarray(img).save(ROOT / f'sea-{rise}m.png', optimize=True)
    s = {'level_m': level,
         'newly_flooded_km2': round(float(new_flood.sum() * px_km2), 1),
         'land_today_km2': round(float(land_today.sum() * px_km2), 1),
         'pct_land_flooded': round(float(100 * new_flood.sum() / land_today.sum()), 1)}
    stats['scenarios'][str(rise)] = s
    print(rise, 'm:', s)

# sample points: neighborhoods / landmarks (lat, lng)
POINTS = {
 'Siesta Key beach': (27.267, -82.552), 'St Armands Circle': (27.319, -82.576),
 'Downtown Sarasota bayfront': (27.336, -82.545), 'Gulf Gate (3003 Gulf Gate Dr)': (27.256, -82.505),
 'Palmer Ranch (Clark Rd)': (27.240, -82.460), 'Osprey (Blackburn Pt)': (27.195, -82.495),
 'Nokomis beach': (27.115, -82.468), 'Venice island downtown': (27.100, -82.455),
 'Venice mainland (Jacaranda)': (27.075, -82.400), 'Rapalo/Bandoni area Venice': (27.045, -82.385),
 'Englewood beach': (26.955, -82.355), 'North Port (US-41)': (27.045, -82.235),
 'Lakewood Ranch south': (27.400, -82.400), 'The Meadows Sarasota': (27.355, -82.440),
 'Fruitville east': (27.335, -82.360), 'Myakka River State Park': (27.240, -82.310),
 'Casey Key': (27.155, -82.490), 'Longboat Key': (27.400, -82.635),
 'Port Charlotte': (26.980, -82.100), 'Warm Mineral Springs': (27.055, -82.255),
}
stats['points'] = {k: round(elev_at(*v), 1) for k, v in POINTS.items()}
for k, v in stats['points'].items(): print(f'{k}: {v} m')

# FLEV houses with coords: elevation + scenario fate
houses = json.load(open(ROOT / 'houses.json'))
stats['houses'] = []
for h in sorted(houses, key=lambda x: -x['overall']):
    if h.get('lat') and h.get('lng'):
        e = elev_at(h['lat'], h['lng'])
        stats['houses'].append({'address': h['address'], 'area': h['area'],
            'overall': h['overall'], 'lat': h['lat'], 'lng': h['lng'],
            'elev_m': round(e, 1), 'flood_2m': e < 2 + MHHW_OFFSET,
            'flood_5m': e < 5 + MHHW_OFFSET})
        print(h['overall'], h['address'], round(e, 1), 'm')
json.dump(stats, open(ROOT / 'sea-stats.json', 'w'), indent=1)
print('wrote sea-2m.png sea-5m.png sea-stats.json')

# --- dynamic slider DEM: downsample x2, encode elevation in R,G channels ---
# value = round((elev + 5) * 20)  -> 0.05 m steps, range -5..~3276 m
small = elev.reshape(H // 2, 2, W // 2, 2).mean(axis=(1, 3))
v = np.clip(np.round((small + 5) * 20), 0, 65535).astype(np.uint16)
enc = np.zeros((H // 2, W // 2, 3), dtype=np.uint8)
enc[:, :, 0] = (v >> 8).astype(np.uint8); enc[:, :, 1] = (v & 255).astype(np.uint8)
Image.fromarray(enc).save(ROOT / 'sea-dem.png', optimize=True)
print('sea-dem.png', W // 2, 'x', H // 2)

# --- all FLEV houses: geocoded coords (Nominatim/Census, cached by builder) ---
geo_path = ROOT / 'tools' / 'sea-geocoded.json'
if geo_path.exists():
    geo = json.loads(geo_path.read_text())
    rows = []
    for h in sorted(houses, key=lambda x: -x['overall']):
        c = geo.get(h['address']) or ([h['lat'], h['lng']] if h.get('lat') else None)
        if not c: continue
        e = elev_at(c[0], c[1])
        rows.append({'address': h['address'], 'area': h['area'], 'overall': h['overall'],
                     'price': h['price'], 'url': h['listing_url'],
                     'lat': round(c[0], 6), 'lng': round(c[1], 6), 'elev_m': round(e, 1)})
    json.dump(rows, open(ROOT / 'sea-houses.json', 'w'), indent=1)
    print('sea-houses.json', len(rows), 'houses')
    for r in rows[:10]: print(r['overall'], r['address'], r['elev_m'], 'm')
