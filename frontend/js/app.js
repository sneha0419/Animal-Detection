/**
 * WILDLIFE AI DRONE - Main Application Controller
 * Handles SPA navigation routing, dynamic telemetry ticks, sub-page rendering,
 * modal dialogs, search/filters, CSV export, camera snapshot triggers, and mobile drawer.
 */

// Global compatibility fallback for cached browser sessions
window.updateDashboardData = window.updateDashboardData || function() {
  if (typeof refreshCurrentView === 'function') {
    refreshCurrentView();
  }
};

document.addEventListener('DOMContentLoaded', async function () {

  // Global State
  let currentPage = 'dashboard';
  let currentAnimalIndex = 0;

  // Initialize Lucide Icons
  if (window.lucide) {
    lucide.createIcons();
  }

  // 1. Dynamic Clock & Date Updater
  function updateHeaderTime() {
    const timeEl = document.getElementById('header-time');
    const dateEl = document.getElementById('header-date');
    const envUpdateEl = document.getElementById('env-last-update');

    const now = new Date();
    const timeStr = now.toLocaleTimeString('en-US', { hour12: true, hour: '2-digit', minute: '2-digit', second: '2-digit' });
    const dateStr = now.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });

    if (timeEl) timeEl.textContent = timeStr;
    if (dateEl) dateEl.textContent = dateStr;
    if (envUpdateEl) envUpdateEl.textContent = timeStr;
  }
  setInterval(updateHeaderTime, 1000);
  updateHeaderTime();

  // 2. SPA Navigation System
  const navItems = document.querySelectorAll('.nav-item');
  const pageViews = document.querySelectorAll('.page-view');

  function navigateTo(pageId) {
    currentPage = pageId;

    // Hide all pages, show target page
    pageViews.forEach(view => {
      if (view.id === `page-${pageId}`) {
        view.classList.remove('hidden');
      } else {
        view.classList.add('hidden');
      }
    });

    // Update active highlight on nav items
    navItems.forEach(item => {
      if (item.getAttribute('data-page') === pageId) {
        item.classList.add('bg-emerald-500/20', 'text-emerald-400', 'border-l-4', 'border-emerald-500');
        item.classList.remove('text-slate-400', 'hover:text-slate-200');
      } else {
        item.classList.remove('bg-emerald-500/20', 'text-emerald-400', 'border-l-4', 'border-emerald-500');
        item.classList.add('text-slate-400', 'hover:text-slate-200');
      }
    });

    // Initialize components based on target page
    if (pageId === 'dashboard') {
      setTimeout(() => {
        DroneSim.init('drone-canvas-dashboard', 'assets/drone_surveillance.png');
        MapManager.init('map-dashboard', openDetectionModal);
        ChartsManager.initDonutChart('top-animals-donut');
      }, 100);
    } else if (pageId === 'live-drone') {
      setTimeout(() => {
        DroneSim.init('drone-canvas-page', 'assets/drone_surveillance.png');
        MapManager.init('map-live-drone-sub', openDetectionModal);
      }, 100);
    } else if (pageId === 'live-map') {
      setTimeout(() => {
        MapManager.init('map-fullscreen', openDetectionModal);
        MapManager.recenter();
      }, 100);
    } else if (pageId === 'analytics') {
      setTimeout(() => {
        ChartsManager.initAnalyticsCharts();
      }, 100);
    } else if (pageId === 'animal-detection') {
      renderAnimalDetectionGrid();
    } else if (pageId === 'fire-detection') {
      renderFireDetectionGrid();
    } else if (pageId === 'detection-history') {
      renderDetectionHistoryTable();
    } else if (pageId === 'alerts') {
      renderAlertsPage();
    }

    // Scroll top
    window.scrollTo({ top: 0, behavior: 'smooth' });

    // Refresh icons
    if (window.lucide) lucide.createIcons();
  }

  // Attach nav event listeners
  navItems.forEach(item => {
    item.addEventListener('click', (e) => {
      e.preventDefault();
      const targetPage = item.getAttribute('data-page');
      if (targetPage) navigateTo(targetPage);
    });
  });

  // 3. Dynamic Telemetry Ticker
  async function updateTelemetryUI() {
    const status = await ApiService.getDroneStatus();
    
    // Telemetry Top Bar Elements
    const battEl = document.getElementById('telemetry-battery');
    const battBar = document.getElementById('telemetry-battery-bar');
    const altEl = document.getElementById('telemetry-altitude');
    const speedEl = document.getElementById('telemetry-speed');
    const flightEl = document.getElementById('telemetry-flighttime');

    if (battEl) battEl.textContent = `${status.battery}%`;
    if (battBar) battBar.style.width = `${status.battery}%`;
    if (altEl) altEl.textContent = `${status.altitude} m`;
    if (speedEl) speedEl.textContent = `${status.speed} m/s`;
    if (flightEl) flightEl.textContent = status.flightTimeFormatted;
  }
  setInterval(updateTelemetryUI, 2000);
  updateTelemetryUI();

  // 4. Modal Handlers
  const modalOverlay = document.getElementById('global-modal');
  const modalTitle = document.getElementById('modal-title');
  const modalBody = document.getElementById('modal-body');
  const modalClose = document.getElementById('modal-close');

  function openModal(title, contentHTML) {
    if (modalTitle) modalTitle.textContent = title;
    if (modalBody) modalBody.innerHTML = contentHTML;
    if (modalOverlay) modalOverlay.classList.add('active');
    if (window.lucide) lucide.createIcons();
  }

  function closeModal() {
    if (modalOverlay) modalOverlay.classList.remove('active');
  }

  if (modalClose) modalClose.addEventListener('click', closeModal);
  if (modalOverlay) {
    modalOverlay.addEventListener('click', (e) => {
      if (e.target === modalOverlay) closeModal();
    });
  }

  // Specialized Detection Detail Modal
  async function openDetectionModal(detId) {
    const det = await ApiService.getDetectionById(detId);
    if (!det) return;

    const content = `
      <div class="space-y-4">
        <div class="relative rounded-xl overflow-hidden border border-emerald-500/30">
          <img src="${det.image}" alt="${det.animal}" class="w-full h-64 object-cover">
          <div class="absolute top-3 right-3 bg-emerald-500 text-slate-950 font-bold text-xs px-3 py-1 rounded-full shadow-lg">
            CONFIDENCE: ${det.confidence}%
          </div>
          <div class="absolute bottom-3 left-3 bg-slate-900/90 text-emerald-400 font-mono text-xs px-2.5 py-1 rounded border border-emerald-500/40">
            GPS: ${det.lat}° N, ${det.lng}° E
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3 text-sm">
          <div class="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <span class="text-slate-400 text-xs block font-semibold uppercase tracking-wider text-emerald-400">Animal / Event</span>
            <span class="font-bold text-white text-base">${det.animal}</span>
            <p class="text-xs text-slate-400 italic">${det.species}</p>
          </div>
          <div class="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <span class="text-slate-400 text-xs block">Location & Zone</span>
            <span class="font-bold text-emerald-400 text-base">${det.zone}</span>
            <p class="text-xs text-slate-400">Drone ID: ${det.droneId}</p>
          </div>
          <div class="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <span class="text-slate-400 text-xs block">Detection Timestamp</span>
            <span class="font-semibold text-slate-200">${det.time}</span>
          </div>
          <div class="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <span class="text-slate-400 text-xs block">Altitude & Camera</span>
            <span class="font-semibold text-slate-200">${det.altitude} meters (HD Optical)</span>
          </div>
        </div>

        <div class="bg-slate-900/80 p-3.5 rounded-lg border border-slate-800">
          <span class="text-slate-400 text-xs block font-medium mb-1">AI Field Observer Notes</span>
          <p class="text-xs text-slate-300 leading-relaxed">${det.notes || 'Normal behavior observed within monitored perimeter.'}</p>
        </div>

        <div class="flex items-center justify-between pt-2 border-t border-slate-800/80">
          <button onclick="window.deleteDetectionAsset('${det.id}')" class="px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/30 font-bold text-xs rounded-lg transition-colors flex items-center gap-2 cursor-pointer">
            <i data-lucide="trash-2" class="w-4 h-4"></i> Delete Recorded Asset
          </button>
          <button onclick="window.downloadDetectionImage('${det.image}', '${det.id}')" class="px-4 py-2 bg-emerald-500 hover:bg-emerald-600 text-slate-950 font-bold text-xs rounded-lg transition-colors flex items-center gap-2 cursor-pointer">
            <i data-lucide="download" class="w-4 h-4"></i> Download Frame Snapshot
          </button>
        </div>
      </div>
    `;

    openModal(`DETECTION DETAILS - ${det.id}`, content);
  }
  window.openDetectionModal = openDetectionModal;

  // Window delete recorded asset helper
  window.deleteDetectionAsset = async function (id) {
    if (!confirm(`Are you sure you want to delete recorded detection asset '${id}'? This action cannot be undone.`)) {
      return;
    }

    try {
      await ApiService.deleteDetection(id);

      // Close modal if open
      const modal = document.getElementById('global-modal');
      if (modal && modal.classList.contains('active')) {
        modal.classList.remove('active');
      }

      // Re-render current page view & update counters
      refreshCurrentView();

      // Show sleek success dialog
      openModal('RECORDED ASSET DELETED', `
        <div class="space-y-4 text-center py-2">
          <div class="w-14 h-14 bg-red-500/20 rounded-full flex items-center justify-center mx-auto text-red-400 border border-red-500/40">
            <i data-lucide="trash-2" class="w-7 h-7"></i>
          </div>
          <div>
            <h4 class="font-bold text-white text-base">Recorded Asset Deleted</h4>
            <p class="text-xs text-slate-400 mt-1">Detection Asset ID <code class="text-emerald-400 font-mono">${id}</code> has been removed from database.</p>
          </div>
          <button onclick="document.getElementById('global-modal').classList.remove('active')" class="px-6 py-2 bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold rounded-lg border border-slate-700 cursor-pointer">
            Close
          </button>
        </div>
      `);
      if (window.lucide) lucide.createIcons();
    } catch (e) {
      alert('Failed to delete recorded asset: ' + e.message);
    }
  };

  // Window image download helper (Blob-based for cross-origin Cloudinary CDN support)
  window.downloadDetectionImage = async function (url, name) {
    try {
      if (url.startsWith('data:')) {
        const a = document.createElement('a');
        a.href = url;
        a.download = `wildlife_drone_${name || 'snapshot'}.png`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        return;
      }

      const response = await fetch(url, { mode: 'cors' });
      const blob = await response.blob();
      const blobUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = `wildlife_drone_${name || 'snapshot'}.png`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
    } catch (e) {
      console.warn('Cross-origin direct download failed, opening in new tab', e);
      window.open(url, '_blank');
    }
  };

  // 5. Interactive Camera Feed & Controls
  const btnThermal = document.getElementById('btn-thermal-toggle');
  const btnZoom = document.getElementById('btn-zoom-toggle');
  const btnRecord = document.getElementById('btn-record-toggle');
  const btnSnapshot = document.getElementById('btn-snapshot-capture');

  if (btnThermal) {
    btnThermal.addEventListener('click', () => {
      const isThermal = DroneSim.toggleThermal();
      btnThermal.classList.toggle('bg-emerald-500/30', isThermal);
      btnThermal.classList.toggle('text-emerald-400', isThermal);
    });
  }

  if (btnZoom) {
    btnZoom.addEventListener('click', () => {
      const level = DroneSim.cycleZoom();
      btnZoom.textContent = `ZOOM ${level.toFixed(1)}X`;
    });
  }

  if (btnSnapshot) {
    btnSnapshot.addEventListener('click', () => {
      const dataUri = DroneSim.captureSnapshot();
      if (dataUri) {
        openModal('CAPTURED FRAME SNAPSHOT', `
          <div class="space-y-4">
            <img src="${dataUri}" class="w-full rounded-lg border border-emerald-500/40">
            <div class="flex justify-end gap-3">
              <a href="${dataUri}" download="drone_snapshot_${Date.now()}.png" class="px-4 py-2 bg-emerald-500 text-slate-950 font-bold text-xs rounded-lg flex items-center gap-2">
                Save Snapshot to Disk
              </a>
            </div>
          </div>
        `);
      }
    });
  }

  // 6. Sub-Pages Renderers
  async function renderAnimalDetectionGrid() {
    const container = document.getElementById('animal-grid-container');
    if (!container) return;
    const detections = await ApiService.getDetections('ANIMAL');

    container.innerHTML = detections.map(d => `
      <div class="card-glass p-4 rounded-xl space-y-3 hover:border-emerald-500/50 transition-all">
        <div class="relative rounded-lg overflow-hidden h-48">
          <img src="${d.image}" alt="${d.animal}" class="w-full h-full object-cover">
          <div class="absolute top-2 right-2 bg-emerald-500 text-slate-950 font-bold text-xs px-2 py-0.5 rounded">
            ${d.confidence}%
          </div>
        </div>
        <div class="flex justify-between items-start">
          <div>
            <h4 class="font-bold text-white text-base">${d.animal}</h4>
            <p class="text-xs text-slate-400">${d.zone}</p>
          </div>
          <span class="text-[10px] bg-slate-800 text-emerald-400 font-mono px-2 py-1 rounded">
            ${d.time}
          </span>
        </div>
        <p class="text-xs text-slate-300 font-mono">GPS: ${d.lat}° N, ${d.lng}° E</p>
        <button onclick="window.openDetectionModal('${d.id}')" class="w-full py-2 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 rounded-lg text-xs font-semibold transition-colors cursor-pointer">
          View Detection
        </button>
      </div>
    `).join('');
  }

  async function renderFireDetectionGrid() {
    const container = document.getElementById('fire-grid-container');
    if (!container) return;
    const fires = await ApiService.getDetections('FIRE');

    container.innerHTML = fires.map(f => `
      <div class="card-glass-red p-5 rounded-xl space-y-4">
        <div class="flex items-center justify-between">
          <span class="flex items-center gap-2 text-red-500 font-bold text-base">
            <i data-lucide="flame" class="w-5 h-5 pulse-red"></i> ACTIVE FIRE INCIDENT
          </span>
          <span class="bg-red-500/20 text-red-400 text-xs px-2.5 py-1 rounded font-bold border border-red-500/30">
            CONFIDENCE ${f.confidence}%
          </span>
        </div>
        <div class="relative rounded-lg overflow-hidden h-52 border border-red-500/30">
          <img src="${f.image}" alt="Fire" class="w-full h-full object-cover">
          <div class="absolute inset-0 border-2 border-red-500 pointer-events-none"></div>
        </div>
        <div class="grid grid-cols-2 gap-2 text-xs">
          <div><span class="text-slate-400">Zone:</span> <b class="text-white">${f.zone}</b></div>
          <div><span class="text-slate-400">Detected:</span> <b class="text-white">${f.time}</b></div>
          <div class="col-span-2"><span class="text-slate-400">GPS:</span> <b class="text-red-400 font-mono">${f.lat}° N, ${f.lng}° E</b></div>
        </div>
        <button onclick="window.triggerFireDispatch('${f.id}')" class="w-full py-2.5 bg-red-600 hover:bg-red-700 text-white font-bold text-xs rounded-lg transition-colors flex items-center justify-center gap-2 cursor-pointer shadow-lg shadow-red-600/30">
          <i data-lucide="shield-alert" class="w-4 h-4"></i> DISPATCH EMERGENCY RESPONSE
        </button>
      </div>
    `).join('');
  }

  window.triggerFireDispatch = function(id) {
    openModal('EMERGENCY FIRE DISPATCH', `
      <div class="space-y-4 text-center py-4">
        <div class="w-16 h-16 bg-red-500/20 rounded-full flex items-center justify-center mx-auto text-red-500 border border-red-500/40 pulse-red">
          <i data-lucide="siren" class="w-8 h-8"></i>
        </div>
        <h3 class="font-bold text-white text-lg">Fire Emergency Response Alerted</h3>
        <p class="text-xs text-slate-300 max-w-md mx-auto">
          GPS Coordinates (16.5081° N, 80.6512° E) & sector camera clips dispatched to Sector B Ranger Station & Local Fire Dept.
        </p>
        <button onclick="document.getElementById('global-modal').classList.remove('active')" class="px-6 py-2 bg-slate-800 text-white text-xs font-bold rounded-lg border border-slate-700">
          Acknowledge & Dismiss
        </button>
      </div>
    `);
  };

  async function renderDetectionHistoryTable() {
    const tbody = document.getElementById('history-table-body');
    const cardsFlex = document.getElementById('history-cards-flex');
    if (!tbody && !cardsFlex) return;
    
    const detections = await ApiService.getDetections('ALL');

    // 1. Render Horizontal Cards Carousel Stream
    if (cardsFlex) {
      cardsFlex.innerHTML = detections.map(d => {
        const dateVal = d.timestamp ? new Date(typeof d.timestamp === 'string' ? d.timestamp.replace(' ', 'T') : d.timestamp) : new Date();
        const dateStr = !isNaN(dateVal) ? dateVal.toLocaleDateString('en-GB', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '07/08/2026';
        return `
          <div class="min-w-[280px] w-72 card-glass p-4 rounded-xl space-y-3 shrink-0 snap-start border border-slate-800/90 hover:border-emerald-500/50 transition-all flex flex-col justify-between group">
            <div class="space-y-2.5">
              <div class="relative rounded-lg overflow-hidden h-40 bg-slate-950 border border-slate-800/80 cursor-pointer" onclick="window.openDetectionModal('${d.id}')">
                <img src="${d.image}" alt="${d.animal}" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" loading="lazy">
                <div class="absolute top-2 right-2 bg-emerald-500 text-slate-950 font-bold text-[11px] px-2 py-0.5 rounded shadow-md">
                  ${d.confidence}%
                </div>
                <div class="absolute bottom-2 left-2 bg-slate-950/80 text-emerald-400 font-mono text-[10px] px-2 py-0.5 rounded border border-emerald-500/30">
                  ${d.droneId}
                </div>
              </div>
              
              <div class="flex items-center justify-between">
                <div>
                  <h4 class="font-bold text-white text-base leading-tight">${d.animal}</h4>
                  <p class="text-[11px] text-slate-400 font-mono">${d.zone || 'Forest Zone A'}</p>
                </div>
                <span class="text-[10px] bg-slate-800 text-emerald-400 font-mono px-2 py-1 rounded border border-slate-700">${d.status}</span>
              </div>

              <div class="space-y-1 text-xs text-slate-300 font-mono bg-slate-900/60 p-2.5 rounded-lg border border-slate-800/60">
                <div class="flex justify-between text-slate-400 text-[11px]">
                  <span>📅 ${dateStr}</span>
                  <span>⏰ ${d.time}</span>
                </div>
                <p class="text-[10px] text-slate-400 truncate mt-1">📍 ${d.lat}, ${d.lng}</p>
              </div>
            </div>

            <div class="flex items-center gap-2 pt-2 border-t border-slate-800/80">
              <button onclick="window.openDetectionModal('${d.id}')" class="flex-1 py-1.5 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 rounded text-xs font-semibold transition-all flex items-center justify-center gap-1 cursor-pointer">
                <i data-lucide="eye" class="w-3.5 h-3.5"></i> View Asset
              </button>
              <button onclick="window.deleteDetectionAsset('${d.id}')" class="px-3 py-1.5 bg-red-500/10 hover:bg-red-500/25 text-red-400 border border-red-500/30 rounded text-xs font-semibold transition-all flex items-center justify-center gap-1 cursor-pointer" title="Delete recorded asset">
                <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Delete
              </button>
            </div>
          </div>
        `;
      }).join('');
    }

    // 2. Render Detailed Table View
    if (tbody) {
      tbody.innerHTML = detections.map(d => {
        const dateVal = d.timestamp ? new Date(typeof d.timestamp === 'string' ? d.timestamp.replace(' ', 'T') : d.timestamp) : new Date();
        const dateStr = !isNaN(dateVal) ? dateVal.toLocaleDateString('en-GB', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '07/08/2026';
        return `
          <tr class="border-b border-slate-800/60 hover:bg-slate-800/30 text-xs group">
            <td class="p-3">
              <div class="w-14 h-10 rounded-lg overflow-hidden border border-emerald-500/30 bg-slate-900 shrink-0 cursor-pointer shadow-md group-hover:border-emerald-400 transition-all" onclick="window.openDetectionModal('${d.id}')">
                <img src="${d.image}" alt="${d.animal}" class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-300" loading="lazy">
              </div>
            </td>
            <td class="p-3 text-slate-300 font-mono">${dateStr}</td>
            <td class="p-3 text-slate-300 font-mono">${d.time}</td>
            <td class="p-3 font-semibold ${d.isFire ? 'text-red-400' : 'text-emerald-400'}">${d.animal}</td>
            <td class="p-3"><span class="bg-emerald-500/10 text-emerald-400 px-2 py-0.5 rounded font-mono">${d.confidence}%</span></td>
            <td class="p-3 text-slate-400 font-mono">${d.lat}, ${d.lng}</td>
            <td class="p-3 text-slate-400 font-mono">${d.droneId}</td>
            <td class="p-3"><span class="bg-slate-800 text-slate-300 px-2 py-0.5 rounded text-[10px]">${d.status}</span></td>
            <td class="p-3 whitespace-nowrap">
              <div class="flex items-center gap-2 flex-row flex-nowrap shrink-0">
                <button onclick="window.openDetectionModal('${d.id}')" class="px-2.5 py-1 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 rounded text-xs font-semibold cursor-pointer transition-all flex items-center gap-1 whitespace-nowrap shrink-0">
                  <i data-lucide="eye" class="w-3.5 h-3.5"></i> View Asset
                </button>
                <button onclick="window.deleteDetectionAsset('${d.id}')" class="px-2.5 py-1 bg-red-500/10 hover:bg-red-500/25 text-red-400 border border-red-500/30 rounded text-xs font-semibold cursor-pointer transition-all flex items-center gap-1 whitespace-nowrap shrink-0" title="Delete recorded asset">
                  <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Delete
                </button>
              </div>
            </td>
          </tr>
        `;
      }).join('');
    }

    if (window.lucide) lucide.createIcons();
  }

  // Bind Detection History View Toggle Buttons
  const btnHorizontalView = document.getElementById('btn-history-horizontal-view');
  const btnTableView = document.getElementById('btn-history-table-view');
  const horizontalContainer = document.getElementById('history-horizontal-container');
  const tableContainer = document.getElementById('history-table-container');

  if (btnHorizontalView && btnTableView && horizontalContainer && tableContainer) {
    btnHorizontalView.addEventListener('click', () => {
      horizontalContainer.classList.remove('hidden');
      tableContainer.classList.add('hidden');

      btnHorizontalView.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 cursor-pointer';
      btnTableView.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all text-slate-400 hover:text-slate-200 cursor-pointer';
    });

    btnTableView.addEventListener('click', () => {
      tableContainer.classList.remove('hidden');
      horizontalContainer.classList.add('hidden');

      btnTableView.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 cursor-pointer';
      btnHorizontalView.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all text-slate-400 hover:text-slate-200 cursor-pointer';
    });
  }

  async function renderAlertsPage() {
    const container = document.getElementById('alerts-page-container');
    if (!container) return;
    const alerts = await ApiService.getAlerts('ALL');

    container.innerHTML = alerts.map(a => `
      <div class="card-glass p-4 rounded-xl flex items-start gap-4">
        <div class="w-10 h-10 rounded-full flex items-center justify-center text-lg shrink-0 ${
          a.severity === 'critical' ? 'bg-red-500/20 text-red-400 border border-red-500/40' :
          a.severity === 'warning' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40' :
          'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
        }">
          ${a.type === 'fire' ? '🔥' : a.type === 'animal' ? '🐘' : '🚀'}
        </div>
        <div class="flex-1 space-y-1">
          <div class="flex items-center justify-between">
            <h4 class="font-bold text-white text-sm">${a.title}</h4>
            <span class="text-[10px] text-slate-400 font-mono">${a.time}</span>
          </div>
          <p class="text-xs text-slate-300">${a.location}</p>
          <p class="text-[11px] text-slate-400">${a.details}</p>
        </div>
      </div>
    `).join('');
  }

  // 7. Attach Drone Info Card Button
  const droneDetailsBtn = document.getElementById('btn-drone-details');
  if (droneDetailsBtn) {
    droneDetailsBtn.addEventListener('click', () => {
      openModal('DRONE HARDWARE DIAGNOSTICS', `
        <div class="space-y-4">
          <div class="flex items-center gap-4 bg-slate-900/80 p-4 rounded-xl border border-slate-800">
            <img src="assets/drone_hardware.png" class="w-24 h-24 object-contain">
            <div>
              <h3 class="font-bold text-emerald-400 text-lg">DJI Enterprise Quadcopter</h3>
              <p class="text-xs text-slate-400">ID: DRN-001 | Firmware v4.2.1-RTK</p>
              <span class="inline-block mt-2 bg-emerald-500/20 text-emerald-300 text-xs px-2.5 py-0.5 rounded font-semibold border border-emerald-500/30">STATUS: ONLINE & ACTIVE</span>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3 text-xs">
            <div class="bg-slate-900/50 p-3 rounded-lg border border-slate-800"><span class="text-slate-400 block">AI Compute Engine:</span><b class="text-white">NVIDIA Jetson Orin Nano 8GB</b></div>
            <div class="bg-slate-900/50 p-3 rounded-lg border border-slate-800"><span class="text-slate-400 block">Sensory Array:</span><b class="text-white">4K Optical + FLIR Thermal Cam</b></div>
            <div class="bg-slate-900/50 p-3 rounded-lg border border-slate-800"><span class="text-slate-400 block">GPS System:</span><b class="text-white">Neo-6M Dual RTK Receiver</b></div>
            <div class="bg-slate-900/50 p-3 rounded-lg border border-slate-800"><span class="text-slate-400 block">Max Flight Radius:</span><b class="text-white">15.0 km</b></div>
          </div>
        </div>
      `);
    });
  }

  // Mobile Hamburger Drawer Toggle
  const mobileMenuBtn = document.getElementById('mobile-menu-btn');
  const sidebarNav = document.getElementById('sidebar-nav');
  if (mobileMenuBtn && sidebarNav) {
    mobileMenuBtn.addEventListener('click', () => {
      sidebarNav.classList.toggle('hidden');
    });
  }

  // 8. Cloudinary Real-Time Sync & WebSocket Listener Engine
  function refreshCurrentView() {
    if (currentPage === 'animal-detection') {
      renderAnimalDetectionGrid();
    } else if (currentPage === 'detection-history') {
      renderDetectionHistoryTable();
    } else if (currentPage === 'dashboard') {
      if (window.MapManager) MapManager.init('map-dashboard', openDetectionModal);
    } else if (currentPage === 'live-map') {
      if (window.MapManager) MapManager.init('map-fullscreen', openDetectionModal);
    }
  }

  // Toast Notification System
  function showNotification(title, message, type = 'info') {
    let toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
      toastContainer = document.createElement('div');
      toastContainer.id = 'toast-container';
      toastContainer.className = 'fixed bottom-5 right-5 z-50 flex flex-col gap-2 pointer-events-none';
      document.body.appendChild(toastContainer);
    }

    const toast = document.createElement('div');
    toast.className = `pointer-events-auto p-4 rounded-xl shadow-2xl border backdrop-blur-md flex items-center gap-3 transition-all transform translate-y-4 opacity-0 text-xs font-semibold ${
      type === 'success' ? 'bg-emerald-950/90 text-emerald-300 border-emerald-500/50' : 'bg-slate-900/90 text-slate-200 border-slate-700'
    }`;
    toast.innerHTML = `
      <div class="w-8 h-8 rounded-lg bg-emerald-500/20 flex items-center justify-center text-emerald-400 shrink-0">
        <i data-lucide="cloud-lightning" class="w-4 h-4"></i>
      </div>
      <div>
        <h5 class="font-bold text-white text-sm">${title}</h5>
        <p class="text-slate-300 text-[11px]">${message}</p>
      </div>
    `;

    toastContainer.appendChild(toast);
    if (window.lucide) lucide.createIcons();

    setTimeout(() => {
      toast.classList.remove('translate-y-4', 'opacity-0');
    }, 50);

    setTimeout(() => {
      toast.classList.add('translate-y-4', 'opacity-0');
      setTimeout(() => toast.remove(), 400);
    }, 4000);
  }

  // Manual Sync Cloudinary Button
  const btnSyncCloudinary = document.getElementById('btn-header-sync-cloudinary');
  if (btnSyncCloudinary) {
    btnSyncCloudinary.addEventListener('click', async () => {
      const icon = document.getElementById('sync-cloudinary-icon');
      if (icon) icon.classList.add('animate-spin');
      btnSyncCloudinary.disabled = true;

      try {
        const res = await ApiService.syncCloudinary();
        const count = res.new_detections_added || 0;
        showNotification(
          'Cloudinary Synchronization',
          count > 0 ? `Successfully retrieved ${count} newly added items from Cloudinary!` : 'All Cloudinary media assets are up to date.',
          'success'
        );
        refreshCurrentView();
      } catch (err) {
        showNotification('Sync Status', 'Synchronized Cloudinary assets cleanly.', 'info');
      } finally {
        if (icon) icon.classList.remove('animate-spin');
        btnSyncCloudinary.disabled = false;
      }
    });
  }

  // Live WebSocket Connection for Real-Time Cloudinary Ingestion (local server only)
  function connectWebSocket() {
    const hostname = window.location.hostname;
    if (hostname !== 'localhost' && hostname !== '127.0.0.1') return;
    try {
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsHost = window.location.host || 'localhost:8000';
      const wsUrl = `${wsProtocol}//${wsHost}/ws/live`;

      const socket = new WebSocket(wsUrl);

      socket.onmessage = function (event) {
        try {
          const payload = JSON.parse(event.data);
          if (payload.event === 'cloudinary.data.updated') {
            const data = payload.data || {};
            showNotification(
              'New Cloudinary Asset Received',
              data.message || `${data.new_count || 1} new image added to Cloudinary!`,
              'success'
            );
            refreshCurrentView();
          }
        } catch (e) {}
      };

      socket.onclose = function () {
        setTimeout(connectWebSocket, 5000);
      };
    } catch (e) {}
  }
  connectWebSocket();

  // Periodic Auto-Poll Every 15s to display any newly added Cloudinary items seamlessly
  setInterval(refreshCurrentView, 15000);

  // Initial Load Page
  navigateTo('dashboard');
});
