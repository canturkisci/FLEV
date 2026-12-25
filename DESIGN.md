# FL Homes Page — Design v1
Cano direction Dec 25, 2026.

## Core view: heatmap table
- One row per house, ranked by overall score (sum of 10 dimensions, max 100).
- Columns: Photo | Location/Area | Overall | 10 dimension cells.
- Each dimension cell: score 1-10, heatmap color red (1-3) -> yellow (4-6) -> light green (7-8) -> green (9-10).
- Simple actual values fit in the cell under the score when short: price, HOA $/mo, tax $/yr, flood zone, roof age.
- Tap/click a cell: detail panel opens with actual value, source, date checked, ? flags, notes.
- Photo cell: house photo, tap opens Zillow/listing. Address + area under or beside photo.
- Location column: area name (Gulf Gate, Venice...), city, beach drive. Tap opens Google Maps pin.

## Mobile
- Sticky first columns (photo + overall) while dimension cells scroll sideways.
- Dimension headers abbreviated: Beach, Life, Space, Flood, Insur, Roof, HOA, Tax, Price, Cond.
- Tap cell = bottom sheet with details. No hover dependence.
- Big tap targets, score number always visible (color alone is not enough).

## Desktop
- Full table, each cell shows score + short actual value together.
- Detail panel on click, same data as mobile.

## Map view
- Toggle: Table | Map.
- Map: pins for every house, pin color by overall score, tap pin = mini card (photo, price, overall, Zillow link, Google Maps link).
- Implementation: Leaflet + OpenStreetMap tiles, no API key needed. Fallback link per house: Google Maps search/pin URL.
- Google Maps saved list "FL homes" in Cano's account: no connector exists for Maps lists.
  Options: (a) Cano creates the list in Google Maps and shares the link, we keep a matching
  list of links on the page; (b) browser sign-in to Cano's Google account to create/edit the list.
  Prep needed from Cano: pick (a) or (b). Page map works either way.

## Data
- houses.json is the single source: address, area, price, photo, listing URL, lat/lng,
  scores {dimension: 1-10}, actuals {dimension: {value, detail, source, checked, provisional}}.
- Daily crawl updates houses.json, page re-renders, dated snapshot archived (canoreads pattern).
- GitHub Pages repo to create (e.g. canturkisci/fl-homes), deploy key like canoreads/footy.
  Creating the repo needs Cano's GitHub web sign-in once, or he creates empty repo and adds deploy key.

## v2 (Dec 25, 2026, Cano request)
- Compact mobile view (default): one card per house, photo/address/area/price/overall on top,
  all 10 dimensions as a single heat strip in one view (label + score, no sideways scroll).
  Tap card or any mini cell: expands to a 2-column detail grid with actual values; tapped dimension highlighted.
- Table view: Photo/address | Area (2nd column) | Overall | 10 dimension cells (score + short value).
- Filters planned and prototyped: Area, min overall, max price, dimension-at-least (e.g. Beach >= 7).
  Later: type house/condo, beds, HOA max, flood zone, sort by any dimension.
- Map view unchanged.

## LOCKED Dec 25, 2026 (Cano)
Compact view (mobile default, heat strip, tap to expand) + separate Table view
(Area 2nd column) + Map view. Ship it, iterate later. Filters: area, min score,
max price, dimension-at-least.
