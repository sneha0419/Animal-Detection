/**
 * WILDLIFE AI DRONE - Camera Video & HUD Simulator Engine
 * Handles live aerial feed animation, AI bounding box reticle, FLIR thermal view toggle,
 * HUD crosshair overlays, zoom levels, recording state, and snapshot image capture.
 */

const DroneSim = (function () {
  let canvas, ctx;
  let isPlaying = true;
  let isThermal = false;
  let zoomLevel = 1.0; // 1.0, 2.0, 4.0
  let isRecording = true;
  let recordSeconds = 148; // 2m 28s
  let bgImage = new Image();
  let bgLoaded = false;
  let animId = null;

  // Reticle Bounding Box Target State
  let targetBox = {
    x: 0.35, // normalized 0..1
    y: 0.40,
    width: 0.22,
    height: 0.28,
    label: 'ELEPHANT',
    confidence: 96,
    dx: 0.0003,
    dy: 0.0002
  };

  // Thermal vision canvas filter generator
  function applyThermalEffect() {
    if (!ctx || !canvas) return;
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const data = imageData.data;
    for (let i = 0; i < data.length; i += 4) {
      const r = data[i];
      const g = data[i + 1];
      const b = data[i + 2];
      const avg = (r + g + b) / 3;
      
      // FLIR Heat Map Formula: High heat = bright yellow/white, Mid heat = red/orange, Low heat = dark blue/purple
      if (avg > 160) {
        data[i] = 255;     // R
        data[i + 1] = 255; // G
        data[i + 2] = 200; // B
      } else if (avg > 100) {
        data[i] = 255;
        data[i + 1] = 100;
        data[i + 2] = 0;
      } else if (avg > 50) {
        data[i] = 180;
        data[i + 1] = 0;
        data[i + 2] = 120;
      } else {
        data[i] = 10;
        data[i + 1] = 20;
        data[i + 2] = 60;
      }
    }
    ctx.putImageData(imageData, 0, 0);
  }

  // Draw HUD Overlays
  function drawHUD(width, height) {
    const cx = width / 2;
    const cy = height / 2;

    // 1. Center Crosshair Reticle
    ctx.strokeStyle = isThermal ? 'rgba(255, 255, 255, 0.7)' : 'rgba(16, 185, 129, 0.8)';
    ctx.lineWidth = 1.5;

    ctx.beginPath();
    // Horizontal crosshair
    ctx.moveTo(cx - 30, cy); ctx.lineTo(cx - 10, cy);
    ctx.moveTo(cx + 10, cy); ctx.lineTo(cx + 30, cy);
    // Vertical crosshair
    ctx.moveTo(cx, cy - 30); ctx.lineTo(cx, cy - 10);
    ctx.moveTo(cx, cy + 10); ctx.lineTo(cx, cy + 30);
    ctx.stroke();

    // Center Circle
    ctx.beginPath();
    ctx.arc(cx, cy, 6, 0, Math.PI * 2);
    ctx.stroke();

    // Artificial Horizon Pitch Ladder Lines
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(cx - 70, cy - 20); ctx.lineTo(cx + 70, cy - 20);
    ctx.moveTo(cx - 70, cy + 20); ctx.lineTo(cx + 70, cy + 20);
    ctx.stroke();
    ctx.setLineDash([]);

    // 2. Corner Bracket Guides
    const bracketSize = 20;
    const margin = 15;
    ctx.lineWidth = 2;

    // Top-Left
    ctx.beginPath();
    ctx.moveTo(margin, margin + bracketSize); ctx.lineTo(margin, margin); ctx.lineTo(margin + bracketSize, margin);
    ctx.stroke();

    // Top-Right
    ctx.beginPath();
    ctx.moveTo(width - margin - bracketSize, margin); ctx.lineTo(width - margin, margin); ctx.lineTo(width - margin, margin + bracketSize);
    ctx.stroke();

    // Bottom-Left
    ctx.beginPath();
    ctx.moveTo(margin, height - margin - bracketSize); ctx.lineTo(margin, height - margin); ctx.lineTo(margin + bracketSize, height - margin);
    ctx.stroke();

    // Bottom-Right
    ctx.beginPath();
    ctx.moveTo(width - margin - bracketSize, height - margin); ctx.lineTo(width - margin, height - margin); ctx.lineTo(width - margin, height - margin - bracketSize);
    ctx.stroke();
  }

  // Draw AI Bounding Box Target
  function drawTargetBox(width, height) {
    // Move box slightly for live tracking effect
    targetBox.x += targetBox.dx;
    targetBox.y += targetBox.dy;

    if (targetBox.x < 0.25 || targetBox.x > 0.45) targetBox.dx *= -1;
    if (targetBox.y < 0.30 || targetBox.y > 0.50) targetBox.dy *= -1;

    const bx = targetBox.x * width;
    const by = targetBox.y * height;
    const bw = targetBox.width * width;
    const bh = targetBox.height * height;

    // AI Bounding Box
    ctx.strokeStyle = '#00E676';
    ctx.lineWidth = 2;
    ctx.strokeRect(bx, by, bw, bh);

    // Corner Accents
    const cLen = 10;
    ctx.lineWidth = 3;
    ctx.beginPath();
    // TL
    ctx.moveTo(bx, by + cLen); ctx.lineTo(bx, by); ctx.lineTo(bx + cLen, by);
    // TR
    ctx.moveTo(bx + bw - cLen, by); ctx.lineTo(bx + bw, by); ctx.lineTo(bx + bw, by + cLen);
    // BL
    ctx.moveTo(bx, by + bh - cLen); ctx.lineTo(bx, by + bh); ctx.lineTo(bx + cLen, by + bh);
    // BR
    ctx.moveTo(bx + bw - cLen, by + bh); ctx.lineTo(bx + bw, by + bh); ctx.lineTo(bx + bw, by + bh - cLen);
    ctx.stroke();

    // Target Label Card
    ctx.fillStyle = 'rgba(0, 230, 118, 0.9)';
    ctx.fillRect(bx, by - 24, 150, 24);

    ctx.fillStyle = '#000';
    ctx.font = 'bold 12px Inter, sans-serif';
    ctx.fillText(`${targetBox.label} | ${targetBox.confidence}%`, bx + 6, by - 8);
  }

  // Main Render Loop
  function render() {
    if (!canvas || !ctx) return;

    // Auto-detect image load completion (handles cached images & async load)
    if (!bgLoaded && bgImage && bgImage.complete && bgImage.naturalWidth !== 0) {
      bgLoaded = true;
    }

    // Auto-sync internal canvas pixels with CSS container bounds
    if (canvas.clientWidth > 0 && canvas.clientHeight > 0) {
      if (canvas.width !== canvas.clientWidth || canvas.height !== canvas.clientHeight) {
        canvas.width = canvas.clientWidth;
        canvas.height = canvas.clientHeight;
      }
    }

    const w = canvas.width || 640;
    const h = canvas.height || 360;

    // Clear
    ctx.clearRect(0, 0, w, h);

    if (bgLoaded && bgImage && bgImage.naturalWidth > 0) {
      // Apply Zoom crop offset
      const sw = bgImage.width / zoomLevel;
      const sh = bgImage.height / zoomLevel;
      const sx = (bgImage.width - sw) / 2;
      const sy = (bgImage.height - sh) / 2;

      ctx.drawImage(bgImage, sx, sy, sw, sh, 0, 0, w, h);
    } else {
      // Fallback dark gradient
      const grad = ctx.createLinearGradient(0, 0, w, h);
      grad.addColorStop(0, '#0F172A');
      grad.addColorStop(1, '#020617');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);
    }

    // Apply FLIR Thermal mode filter if toggled
    if (isThermal) {
      applyThermalEffect();
    }

    // Draw overlays
    drawHUD(w, h);
    drawTargetBox(w, h);

    if (isPlaying) {
      animId = requestAnimationFrame(render);
    }
  }

  return {
    init: function (canvasId, imagePath) {
      canvas = document.getElementById(canvasId);
      if (!canvas) return;
      ctx = canvas.getContext('2d', { willReadFrequently: true });

      if (animId) {
        cancelAnimationFrame(animId);
        animId = null;
      }

      // Handle high resolution canvas sizing
      const rect = canvas.getBoundingClientRect();
      canvas.width = rect.width || canvas.clientWidth || 640;
      canvas.height = rect.height || canvas.clientHeight || 360;

      bgImage = new Image();
      bgLoaded = false;
      const targetSrc = imagePath || 'assets/drone_surveillance.png';

      bgImage.onload = function () {
        bgLoaded = true;
        render();
      };
      bgImage.onerror = function () {
        console.warn('Drone sim background image failed to load:', targetSrc);
        bgLoaded = false;
        render();
      };

      bgImage.src = targetSrc;

      if (bgImage.complete && bgImage.naturalWidth !== 0) {
        bgLoaded = true;
      }

      isPlaying = true;
      render();

      window.addEventListener('resize', () => {
        if (!canvas) return;
        const r = canvas.getBoundingClientRect();
        if (r.width && r.height) {
          canvas.width = r.width;
          canvas.height = r.height;
          render();
        }
      });
    },

    play: function () {
      if (!isPlaying) {
        isPlaying = true;
        render();
      }
    },

    pause: function () {
      isPlaying = false;
      if (animId) cancelAnimationFrame(animId);
    },

    toggleThermal: function () {
      isThermal = !isThermal;
      render();
      return isThermal;
    },

    cycleZoom: function () {
      if (zoomLevel === 1.0) zoomLevel = 2.0;
      else if (zoomLevel === 2.0) zoomLevel = 4.0;
      else zoomLevel = 1.0;
      render();
      return zoomLevel;
    },

    toggleRecording: function() {
      isRecording = !isRecording;
      return isRecording;
    },

    captureSnapshot: function () {
      if (!canvas) return null;
      // Returns high-quality PNG data URI snapshot
      return canvas.toDataURL('image/png');
    }
  };
})();
