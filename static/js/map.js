/* ─────────────────────────────────────────────
   MARITIME AI  –  Google Maps integration
   Handles: map init, vessel markers, boundary
   polygons, fallback panel, queued updates
───────────────────────────────────────────── */

let map = null;
let vesselMarkers   = [];
let boundaryPolys   = [];
let infoWindows     = [];

// Queued data waiting for map to be ready
let _pendingVessels    = null;
let _pendingBoundaries = null;

const STATUS_COLORS = {
  Compliant : '#00c853',
  Violation : '#ff5252',
  Conflict  : '#ffab00',
  default   : '#00bcd4'
};

/* ── public: called by dashboard.js after data load ── */
window.updateMapVessels = function (vessels) {
  if (!map) { _pendingVessels = vessels; updateFallbackList(vessels); return; }
  _renderVessels(vessels);
};

window.updateMapBoundaries = function (boundaries) {
  if (!map) { _pendingBoundaries = boundaries; return; }
  _renderBoundaries(boundaries);
};

/* ── Google Maps callback (global, called by the API loader) ── */
window.onMapReady = function () {
  map = new google.maps.Map(document.getElementById('map'), {
    center           : { lat: 13.05, lng: 80.26 },
    zoom             : 11,
    mapTypeId        : 'roadmap',
    backgroundColor  : '#0a1628',
    styles: [
      { elementType: 'geometry',              stylers: [{ color: '#0d1f35' }] },
      { elementType: 'labels.text.stroke',    stylers: [{ color: '#0d1f35' }] },
      { elementType: 'labels.text.fill',      stylers: [{ color: '#8ba4bc' }] },
      { featureType: 'water', elementType: 'geometry',
        stylers: [{ color: '#0d3b6e' }] },
      { featureType: 'water', elementType: 'labels.text.fill',
        stylers: [{ color: '#5b8fa8' }] },
      { featureType: 'road',  elementType: 'geometry',
        stylers: [{ color: '#1a2e45' }] },
      { featureType: 'road',  elementType: 'geometry.stroke',
        stylers: [{ color: '#0d2137' }] },
      { featureType: 'road',  elementType: 'labels.text.fill',
        stylers: [{ color: '#5a7a94' }] },
      { featureType: 'administrative', elementType: 'geometry.stroke',
        stylers: [{ color: '#1a4068' }] },
      { featureType: 'administrative.land_parcel', elementType: 'geometry.stroke',
        stylers: [{ color: '#1a4068' }] },
      { featureType: 'poi', elementType: 'geometry',
        stylers: [{ color: '#1a3a55' }] },
      { featureType: 'transit', elementType: 'geometry',
        stylers: [{ color: '#1a3a55' }] },
    ]
  });

  // Flush pending data
  if (_pendingBoundaries) { _renderBoundaries(_pendingBoundaries); _pendingBoundaries = null; }
  if (_pendingVessels)    { _renderVessels(_pendingVessels);       _pendingVessels    = null; }
};

/* ── load the Maps script dynamically ── */
function initMap () {
  const key = window.GOOGLE_MAPS_API_KEY;

  if (!key) {
    _showFallback();
    return;
  }

  // Build loader URL  (loading=async keeps page responsive)
  const src =
    `https://maps.googleapis.com/maps/api/js` +
    `?key=${encodeURIComponent(key)}` +
    `&callback=onMapReady` +
    `&loading=async` +
    `&v=weekly`;

  const script    = document.createElement('script');
  script.src      = src;
  script.async    = true;
  script.defer    = true;
  script.onerror  = () => {
    console.error('Google Maps failed to load (check API key / billing).');
    _showFallback('Google Maps could not load. Check your API key and billing account.');
  };
  document.head.appendChild(script);
}

/* ── render vessels ── */
function _renderVessels (vessels) {
  vesselMarkers.forEach(m => m.setMap(null));
  infoWindows.forEach(iw => iw.close());
  vesselMarkers = [];
  infoWindows   = [];

  vessels.forEach(v => {
    if (v.last_latitude == null || v.last_longitude == null) return;

    const color  = STATUS_COLORS[v.last_status] || STATUS_COLORS.default;
    const status = v.last_status || 'Unknown';

    const marker = new google.maps.Marker({
      position : { lat: v.last_latitude, lng: v.last_longitude },
      map,
      title    : v.vessel_id,
      icon     : {
        path        : google.maps.SymbolPath.CIRCLE,
        scale       : 11,
        fillColor   : color,
        fillOpacity : 0.92,
        strokeColor : '#ffffff',
        strokeWeight: 2.5,
      },
      zIndex: 10,
    });

    const badge  = `<span style="
        display:inline-block;padding:2px 8px;border-radius:4px;font-size:11px;
        font-weight:700;background:${color}22;color:${color};
        border:1px solid ${color}">${status.toUpperCase()}</span>`;

    const iw = new google.maps.InfoWindow({
      content: `
        <div style="font-family:Segoe UI,sans-serif;min-width:200px;color:#1a2e45">
          <div style="font-size:15px;font-weight:700;margin-bottom:6px">
            🚢 ${v.vessel_id}
          </div>
          <div style="margin-bottom:4px">${badge}</div>
          <table style="font-size:12px;border-collapse:collapse;width:100%">
            <tr><td style="color:#666;padding:2px 6px 2px 0">Source</td>
                <td style="font-weight:600">${v.last_source || '—'}</td></tr>
            <tr><td style="color:#666;padding:2px 6px 2px 0">Speed</td>
                <td style="font-weight:600">${v.last_speed_knots != null ? v.last_speed_knots + ' kn' : '—'}</td></tr>
            <tr><td style="color:#666;padding:2px 6px 2px 0">Lat</td>
                <td style="font-weight:600">${v.last_latitude.toFixed(5)}</td></tr>
            <tr><td style="color:#666;padding:2px 6px 2px 0">Lng</td>
                <td style="font-weight:600">${v.last_longitude.toFixed(5)}</td></tr>
            <tr><td style="color:#666;padding:2px 6px 2px 0">Updated</td>
                <td style="font-weight:600">${v.last_timestamp ? new Date(v.last_timestamp).toLocaleTimeString() : '—'}</td></tr>
          </table>
        </div>`
    });

    marker.addListener('click', () => {
      infoWindows.forEach(w => w.close());
      iw.open(map, marker);
    });

    vesselMarkers.push(marker);
    infoWindows.push(iw);
  });
}

/* ── render boundary polygons ── */
function _renderBoundaries (boundaries) {
  boundaryPolys.forEach(p => p.setMap(null));
  boundaryPolys = [];

  const RULE_COLORS = {
    'No Anchoring'       : { stroke: '#ff5252', fill: '#ff525222' },
    'Restricted Zone'    : { stroke: '#ff1744', fill: '#ff174422' },
    'No Fishing'         : { stroke: '#ff9100', fill: '#ff910022' },
    'Speed Limit'        : { stroke: '#ffab00', fill: '#ffab0022' },
    'Permitted Transit'  : { stroke: '#00c853', fill: '#00c85322' },
    'Port Entry Required': { stroke: '#00bcd4', fill: '#00bcd422' },
  };

  boundaries.forEach(b => {
    try {
      const geom = typeof b.geometry === 'string' ? JSON.parse(b.geometry) : b.geometry;
      if (!geom || !geom.coordinates) return;

      const coords = geom.coordinates[0].map(c => ({ lat: c[1], lng: c[0] }));
      const col    = RULE_COLORS[b.rule_type] || { stroke: '#00bcd4', fill: '#00bcd422' };

      const poly = new google.maps.Polygon({
        paths        : coords,
        strokeColor  : col.stroke,
        strokeOpacity: 0.9,
        strokeWeight : 2,
        fillColor    : col.fill.slice(0, 7),
        fillOpacity  : 0.18,
        map,
      });

      const polyInfo = new google.maps.InfoWindow();
      poly.addListener('click', ev => {
        polyInfo.setContent(`
          <div style="font-family:Segoe UI,sans-serif;min-width:180px;color:#1a2e45">
            <div style="font-size:14px;font-weight:700;margin-bottom:4px">📍 ${b.name}</div>
            <div style="font-size:11px;color:#555;margin-bottom:4px">${b.boundary_id}</div>
            <table style="font-size:12px;border-collapse:collapse">
              <tr><td style="color:#666;padding:2px 8px 2px 0">Rule</td>
                  <td style="font-weight:600">${b.rule_type}</td></tr>
              <tr><td style="color:#666;padding:2px 8px 2px 0">Jurisdiction</td>
                  <td style="font-weight:600">${b.jurisdiction}</td></tr>
              <tr><td style="color:#666;padding:2px 8px 2px 0">Priority</td>
                  <td style="font-weight:600">${b.priority}</td></tr>
              <tr><td style="color:#666;padding:2px 8px 2px 0">Source</td>
                  <td style="font-weight:600">${b.source}</td></tr>
            </table>
            ${b.rule_description ? `<div style="margin-top:6px;font-size:11px;color:#444">${b.rule_description}</div>` : ''}
          </div>`);
        polyInfo.setPosition(ev.latLng);
        polyInfo.open(map);
      });

      boundaryPolys.push(poly);
    } catch (e) {
      console.warn('Could not render boundary', b.boundary_id, e);
    }
  });
}

/* ── fallback (no API key or load error) ── */
function _showFallback (msg) {
  const mapEl      = document.getElementById('map');
  const fallbackEl = document.getElementById('mapFallback');
  if (mapEl)      mapEl.classList.add('d-none');
  if (fallbackEl) {
    fallbackEl.classList.remove('d-none');
    if (msg) {
      const p = fallbackEl.querySelector('p');
      if (p) p.textContent = msg;
    }
  }
}

function updateFallbackList (vessels) {
  const el = document.getElementById('fallbackMapList');
  if (!el) return;
  el.innerHTML = vessels
    .filter(v => v.last_latitude != null)
    .map(v => {
      const col = STATUS_COLORS[v.last_status] || STATUS_COLORS.default;
      return `<div class="small d-flex justify-content-between py-1 border-bottom border-secondary">
        <span><strong>${v.vessel_id}</strong></span>
        <span>${v.last_latitude.toFixed(4)}, ${v.last_longitude.toFixed(4)}</span>
        <span style="color:${col}">${v.last_status || 'Unknown'}</span>
      </div>`;
    }).join('');
}

/* ── kick everything off on DOM ready ── */
document.addEventListener('DOMContentLoaded', initMap);
