/**
 * WILDLIFE AI DRONE - Interactive Map Manager
 * Configures Leaflet.js with dark surveillance cartography, animated drone marker,
 * flight path polylines, forest zone polygons, village/farm zones, animal/fire markers, and interactive popups.
 */

const MapManager = (function () {
  let map = null;
  let droneMarker = null;
  let flightPathPolyline = null;
  let markersGroup = null;

  // Key Coordinates (Centered near 16.5062° N, 80.6480° E)
  const centerLat = 16.5062;
  const centerLng = 80.6480;

  // Polygon Coordinates
  const zoneAPolygon = [
    [16.5120, 80.6420],
    [16.5140, 80.6490],
    [16.5080, 80.6520],
    [16.5020, 80.6480],
    [16.5050, 80.6410]
  ];

  const zoneBPolygon = [
    [16.5130, 80.6500],
    [16.5150, 80.6570],
    [16.5070, 80.6580],
    [16.5050, 80.6520]
  ];

  const farmAreaPolygon = [
    [16.5000, 80.6440],
    [16.5020, 80.6530],
    [16.4960, 80.6540],
    [16.4950, 80.6450]
  ];

  // Flight Path Waypoints
  const flightWaypoints = [
    [16.5020, 80.6430],
    [16.5060, 80.6450],
    [16.5062, 80.6480],
    [16.5081, 80.6512],
    [16.5110, 80.6490]
  ];

  // Custom Icon Generators
  function createIconHTML(emoji, color = '#10B981', pulseClass = '') {
    return L.divIcon({
      className: 'custom-map-icon',
      html: `
        <div class="relative flex items-center justify-center w-8 h-8 rounded-full border-2 border-white shadow-lg ${pulseClass}" style="background-color: ${color};">
          <span class="text-sm">${emoji}</span>
        </div>
      `,
      iconSize: [32, 32],
      iconAnchor: [16, 16],
      popupAnchor: [0, -16]
    });
  }

  return {
    init: function (containerId, onMarkerClickCallback) {
      const mapContainer = document.getElementById(containerId);
      if (!mapContainer || map) return;

      // Initialize Leaflet Map
      map = L.map(containerId, {
        center: [centerLat, centerLng],
        zoom: 14,
        zoomControl: false,
        attributionControl: false
      });

      // CartoDB Dark Matter / Satellite Tile Layer
      L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        maxZoom: 19,
        subdomains: 'abcd'
      }).addTo(map);

      markersGroup = L.layerGroup().addTo(map);

      // 1. Draw Forest Zone Polygons
      L.polygon(zoneAPolygon, {
        color: '#10B981',
        weight: 2,
        fillColor: '#10B981',
        fillOpacity: 0.15,
        dashArray: '5, 5'
      }).addTo(map).bindTooltip('<b class="text-emerald-400">Forest Zone A</b>', { permanent: true, direction: 'center', className: 'bg-slate-900/90 text-emerald-400 text-xs px-2 py-1 rounded border border-emerald-500/30' });

      L.polygon(zoneBPolygon, {
        color: '#EF4444',
        weight: 2,
        fillColor: '#EF4444',
        fillOpacity: 0.2,
        dashArray: '5, 5'
      }).addTo(map).bindTooltip('<b class="text-red-400">Forest Zone B (Fire Threat)</b>', { permanent: true, direction: 'center', className: 'bg-slate-900/90 text-red-400 text-xs px-2 py-1 rounded border border-red-500/30' });

      L.polygon(farmAreaPolygon, {
        color: '#F59E0B',
        weight: 1.5,
        fillColor: '#F59E0B',
        fillOpacity: 0.1,
        dashArray: '4, 4'
      }).addTo(map).bindTooltip('<span class="text-amber-300 text-xs">Farm Area</span>', { permanent: false });

      // 2. Draw Flight Path Polyline
      flightPathPolyline = L.polyline(flightWaypoints, {
        color: '#00E676',
        weight: 3,
        opacity: 0.8,
        dashArray: '8, 8'
      }).addTo(map);

      // 3. Drone Marker
      const droneIcon = L.divIcon({
        className: 'drone-map-marker',
        html: `
          <div class="relative flex items-center justify-center w-10 h-10 rounded-full bg-emerald-500/30 border-2 border-emerald-400 shadow-[0_0_15px_#10B981] pulse-green">
            <span class="text-lg">🛩️</span>
          </div>
        `,
        iconSize: [40, 40],
        iconAnchor: [20, 20]
      });

      droneMarker = L.marker([centerLat, centerLng], { icon: droneIcon }).addTo(map);
      droneMarker.bindPopup(`
        <div class="p-2 space-y-1">
          <div class="font-bold text-emerald-400 flex items-center gap-2">
            <span>DRONE DRN-001</span>
            <span class="bg-emerald-500/20 text-emerald-300 text-[10px] px-1.5 py-0.5 rounded">ACTIVE</span>
          </div>
          <p class="text-xs text-slate-300">Altitude: 45m | Speed: 8.2m/s</p>
          <p class="text-[11px] text-slate-400 font-mono">16.5062° N, 80.6480° E</p>
        </div>
      `);

      // 4. Animal & Fire Markers
      const DetectionsOnMap = [
        {
          id: 'DET-1092',
          type: 'animal',
          emoji: '🐘',
          title: 'Elephant Detected',
          confidence: '96%',
          lat: 16.5062,
          lng: 80.6480,
          time: '10:42 AM',
          color: '#10B981'
        },
        {
          id: 'DET-1091',
          type: 'fire',
          emoji: '🔥',
          title: 'Fire Incident',
          confidence: '91%',
          lat: 16.5081,
          lng: 80.6512,
          time: '10:41 AM',
          color: '#EF4444',
          pulse: 'pulse-red'
        },
        {
          id: 'DET-1090',
          type: 'animal',
          emoji: '🐅',
          title: 'Tiger Sighted',
          confidence: '95%',
          lat: 16.5045,
          lng: 80.6450,
          time: '10:30 AM',
          color: '#F59E0B'
        },
        {
          id: 'DET-1089',
          type: 'animal',
          emoji: '🦌',
          title: 'Spotted Deer Herd',
          confidence: '98%',
          lat: 16.5030,
          lng: 80.6530,
          time: '10:15 AM',
          color: '#3B82F6'
        },
        {
          id: 'VILLAGE-1',
          type: 'village',
          emoji: '🏠',
          title: 'Greenwood Village',
          confidence: 'SAFE',
          lat: 16.4980,
          lng: 80.6510,
          time: 'Zone Base',
          color: '#64748B'
        }
      ];

      DetectionsOnMap.forEach(d => {
        const marker = L.marker([d.lat, d.lng], {
          icon: createIconHTML(d.emoji, d.color, d.pulse || '')
        }).addTo(markersGroup);

        const popupContent = document.createElement('div');
        popupContent.className = 'p-2 space-y-1.5 text-slate-100';
        popupContent.innerHTML = `
          <div class="flex items-center justify-between border-b border-slate-700 pb-1">
            <span class="font-bold text-sm" style="color: ${d.color};">${d.emoji} ${d.title}</span>
            <span class="text-[10px] bg-slate-800 text-slate-300 px-1.5 py-0.5 rounded font-mono">${d.confidence}</span>
          </div>
          <p class="text-xs text-slate-300">Time: <b>${d.time}</b></p>
          <p class="text-[11px] text-slate-400 font-mono">${d.lat}° N, ${d.lng}° E</p>
          <button class="w-full mt-2 bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 text-xs font-semibold py-1 rounded border border-emerald-500/40 transition-colors cursor-pointer view-det-btn" data-id="${d.id}">
            View Details
          </button>
        `;

        marker.bindPopup(popupContent);

        // Handle inner button click inside Leaflet popup
        marker.on('popupopen', () => {
          const btn = popupContent.querySelector('.view-det-btn');
          if (btn && onMarkerClickCallback) {
            btn.onclick = () => onMarkerClickCallback(d.id);
          }
        });
      });

      // Recenter map on window resize
      setTimeout(() => map.invalidateSize(), 300);
    },

    recenter: function () {
      if (map) {
        map.setView([centerLat, centerLng], 14);
      }
    },

    updateDroneLocation: function (lat, lng) {
      if (droneMarker) {
        droneMarker.setLatLng([lat, lng]);
      }
    }
  };
})();
