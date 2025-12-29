<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Road Guardian • Smart Infra Vision</title>

  <!-- Tailwind CSS -->
  <script src="https://cdn.tailwindcss.com"></script>

  <!-- Leaflet (Map) -->
  <link
    rel="stylesheet"
    href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
    crossorigin=""
  />
  <script
    src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
    crossorigin=""
  ></script>

  <!-- Lucide Icons -->
  <script src="https://unpkg.com/lucide@latest"></script>

  <meta name="viewport" content="width=device-width, initial-scale=1" />

  <style>
    .blob {
      position: absolute;
      border-radius: 9999px;
      filter: blur(60px);
      opacity: 0.6;
      mix-blend-mode: screen;
      animation: float 18s ease-in-out infinite;
    }
    .blob-1 {
      background: #00f5a0;
      width: 450px;
      height: 450px;
      top: -80px;
      left: -60px;
    }
    .blob-2 {
      background: #00d9f5;
      width: 420px;
      height: 420px;
      bottom: -120px;
      right: -40px;
      animation-delay: -6s;
    }
    .blob-3 {
      background: #ff4ecd;
      width: 360px;
      height: 360px;
      top: 40%;
      left: 55%;
      animation-delay: -10s;
    }
    @keyframes float {
      0%, 100% {
        transform: translate3d(0, 0, 0) scale(1);
      }
      50% {
        transform: translate3d(20px, -40px, 0) scale(1.08);
      }
    }

    .glass {
      background: rgba(10, 12, 28, 0.85);
      border-radius: 1.5rem;
      border: 1px solid rgba(255, 255, 255, 0.08);
      box-shadow:
        0 24px 80px rgba(0, 0, 0, 0.8),
        0 0 0 1px rgba(255, 255, 255, 0.03);
      backdrop-filter: blur(24px);
    }

    .dropzone-hover {
      border-color: #22c55e !important;
      box-shadow: 0 0 0 1px rgba(34, 197, 94, 0.6);
    }

    #hazard-map {
      height: 260px;
    }
    @media (min-width: 1024px) {
      #hazard-map {
        height: 340px;
      }
    }

    html { scroll-behavior: smooth; }
  </style>
</head>

<body class="min-h-screen bg-slate-950 text-slate-50 relative overflow-x-hidden">
  <!-- Background blobs -->
  <div class="blob blob-1"></div>
  <div class="blob blob-2"></div>
  <div class="blob blob-3"></div>
  <div class="absolute inset-0 bg-gradient-to-b from-slate-950/70 via-slate-950 to-slate-950/90 pointer-events-none"></div>

  <div class="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-10">

    <!-- HEADER -->
    <header class="flex items-center justify-between mb-8">
      <div class="flex items-center gap-3">
        <div class="h-10 w-10 rounded-2xl bg-emerald-500/10 border border-emerald-400/40 flex items-center justify-center">
          <svg id="logo-icon" class="w-6 h-6" viewBox="0 0 24 24" fill="none">
            <path d="M4 12L9 5L15 5L20 12L15 19H9L4 12Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />
            <circle cx="12" cy="12" r="2.2" stroke="currentColor" stroke-width="1.4" />
          </svg>
        </div>
        <div>
          <p class="text-xs uppercase tracking-[0.2em] text-emerald-300/80">Hackathon Prototype</p>
          <h1 class="text-xl sm:text-2xl font-semibold tracking-tight">
            Road Guardian <span class="text-emerald-400">AI</span>
          </h1>
        </div>
      </div>

      <div class="hidden sm:flex items-center gap-2 text-xs font-mono text-slate-300/80">
        <span class="inline-flex h-2 w-2 rounded-full bg-emerald-400 animate-pulse mr-1"></span>
        Realtime • Vision · Maps · Insights
      </div>
    </header>

    <!-- ERROR TOAST -->
    <div id="error-banner" class="hidden mb-4 glass border border-rose-500/40 bg-rose-900/40 text-xs text-rose-50 px-4 py-3 rounded-2xl flex items-start gap-3">
      <span class="mt-0.5" data-lucide="alert-circle"></span>
      <div>
        <p class="font-semibold mb-1">Something went wrong</p>
        <p id="error-text"></p>
      </div>
    </div>

    <!-- HERO / UPLOAD + MAP -->
    <section class="mb-8 sm:mb-10">
      <div class="grid lg:grid-cols-3 gap-6 lg:gap-8 items-stretch">
        <!-- UPLOAD PANEL -->
        <div class="glass lg:col-span-2 p-4 sm:p-6 lg:p-7 flex flex-col gap-5">
          <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
            <div>
              <h2 class="text-xl sm:text-2xl font-semibold tracking-tight flex items-center gap-2">
                Detect Road Hazards
                <span class="px-3 py-1 rounded-full text-xs font-mono bg-emerald-500/15 border border-emerald-400/30 text-emerald-200">
                  OpenCV + Custom Logic
                </span>
              </h2>
              <p class="mt-1 text-sm text-slate-300/80 max-w-xl">
                Upload a frame from the road. The backend runs classic CV to detect potholes, waterlogging,
                streetlight issues, and traffic sign problems — then we turn it into insights and a complaint letter.
              </p>
            </div>
            <div class="flex flex-wrap gap-2 text-[10px] uppercase tracking-[0.18em] text-slate-400">
              <span class="px-2.5 py-1 rounded-full bg-slate-900/70 border border-slate-700/60">
                Flask&nbsp;API
              </span>
              <span class="px-2.5 py-1 rounded-full bg-slate-900/70 border border-slate-700/60">
                OpenCV&nbsp;Pipeline
              </span>
            </div>
          </div>

          <!-- Upload + controls -->
          <form id="upload-form" class="mt-2 flex flex-col gap-4">
            <label
              id="dropzone"
              class="relative border border-dashed border-slate-600/80 hover:border-emerald-400/80 transition-all
                     rounded-2xl px-4 sm:px-6 py-6 sm:py-8 cursor-pointer flex flex-col sm:flex-row gap-6 sm:gap-8"
            >
              <!-- Preview / result image -->
              <div class="w-full sm:w-64 aspect-video bg-slate-950/80 rounded-xl overflow-hidden flex items-center justify-center border border-slate-700/70">
                <img
                  id="preview-image"
                  src=""
                  alt="Road frame preview"
                  class="hidden w-full h-full object-cover"
                />
                <div id="preview-placeholder" class="flex flex-col items-center justify-center text-slate-500 text-xs gap-2 px-4 text-center">
                  <svg class="w-10 h-10 mb-1 opacity-80" viewBox="0 0 24 24" fill="none">
                    <path d="M4 17V7.5C4 6.11929 5.11929 5 6.5 5H13.5L18 9.5V17C18 18.3807 16.8807 19.5 15.5 19.5H6.5C5.11929 19.5 4 18.3807 4 17Z"
                          stroke="currentColor" stroke-width="1.3" />
                    <path d="M8.5 11.5L10.2 13.4C10.6 13.85 11.3 13.85 11.7 13.4L13.5 11.25C13.9 10.8 14.6 10.8 15 11.25L17 13.5"
                          stroke="currentColor" stroke-width="1.3" stroke-linecap="round" />
                    <circle cx="9" cy="9" r="1" fill="currentColor" />
                  </svg>
                  <p class="font-medium text-slate-300">
                    Drop a road image here
                  </p>
                  <p class="text-[11px] leading-4 text-slate-400">
                    JPEG / PNG / BMP • Max 100 MB
                  </p>
                  <p id="last-filename" class="hidden mt-1 text-[11px] text-emerald-300/90"></p>
                </div>
              </div>

              <!-- Right side options -->
              <div class="flex-1 flex flex-col justify-between gap-4">
                <div>
                  <p class="text-sm font-medium text-slate-100 mb-1">
                    Upload from device
                  </p>
                  <p class="text-xs text-slate-300/80 mb-3">
                    Drag &amp; drop a file, or click
                    <span class="font-semibold text-emerald-300/90">browse</span> to select.
                    The backend returns a processed image + detection list, which powers the insights below.
                  </p>

                  <input
                    id="file-input"
                    type="file"
                    accept=".png,.jpg,.jpeg,.bmp"
                    class="hidden"
                  />

                  <!-- Detection toggles -->
                  <div class="grid sm:grid-cols-2 gap-2 mb-3 text-xs text-slate-200">
                    <label class="flex items-center gap-2">
                      <input type="checkbox" class="rounded bg-slate-900 border-slate-600 text-emerald-500" name="detections" value="potholes" checked>
                      <span>Potholes &amp; Cracks</span>
                    </label>
                    <label class="flex items-center gap-2">
                      <input type="checkbox" class="rounded bg-slate-900 border-slate-600 text-emerald-500" name="detections" value="waterlogging" checked>
                      <span>Waterlogging</span>
                    </label>
                    <label class="flex items-center gap-2">
                      <input type="checkbox" class="rounded bg-slate-900 border-slate-600 text-emerald-500" name="detections" value="streetlights" checked>
                      <span>Streetlights</span>
                    </label>
                    <label class="flex items-center gap-2">
                      <input type="checkbox" class="rounded bg-slate-900 border-slate-600 text-emerald-500" name="detections" value="traffic_signs" checked>
                      <span>Traffic Signs</span>
                    </label>
                  </div>

                  <div class="flex flex-wrap gap-2">
                    <button
                      type="button"
                      id="browse-btn"
                      class="inline-flex items-center gap-2 text-xs font-medium px-4 py-2 rounded-full
                             bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-lg shadow-emerald-500/30
                             transition-transform hover:-translate-y-0.5 active:translate-y-0"
                    >
                      <span class="icon" data-lucide="upload-cloud"></span>
                      <span>Choose Image</span>
                    </button>

                    <button
                      type="submit"
                      class="inline-flex items-center gap-2 text-xs font-medium px-4 py-2 rounded-full
                             bg-slate-900/80 border border-emerald-400/40 text-emerald-100
                             hover:bg-slate-900 hover:border-emerald-300 transition-all
                             shadow-[0_0_22px_rgba(16,185,129,0.22)]"
                    >
                      <span class="icon" data-lucide="radar"></span>
                      <span>Analyze &amp; Generate Report</span>
                    </button>
                  </div>
                </div>

                <div class="grid sm:grid-cols-3 gap-3 text-[11px] text-slate-300/80">
                  <div class="rounded-xl bg-slate-900/70 border border-slate-700/70 p-3 flex items-start gap-2">
                    <span class="icon mt-0.5" data-lucide="waves"></span>
                    <div>
                      <p class="font-semibold text-slate-100 text-xs">Surface Defects</p>
                      <p class="mt-0.5 leading-snug">
                        Potholes, cracks and broken pavement from contour and edge analysis.
                      </p>
                    </div>
                  </div>
                  <div class="rounded-xl bg-slate-900/70 border border-slate-700/70 p-3 flex items-start gap-2">
                    <span class="icon mt-0.5" data-lucide="traffic-cone"></span>
                    <div>
                      <p class="font-semibold text-slate-100 text-xs">Lighting &amp; Signs</p>
                      <p class="mt-0.5 leading-snug">
                        Dark regions hinting at failed streetlights and obstructed signboards.
                      </p>
                    </div>
                  </div>
                  <div class="rounded-xl bg-slate-900/70 border border-slate-700/70 p-3 flex items-start gap-2">
                    <span class="icon mt-0.5" data-lucide="sparkles"></span>
                    <div>
                      <p class="font-semibold text-slate-100 text-xs">Insights Layer</p>
                      <p class="mt-0.5 leading-snug">
                        Each detection gets a severity band, accident risk label and a formal complaint draft.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </label>

            <!-- Scroll hint -->
            <div class="mt-2 flex justify-center">
              <button
                type="button"
                onclick="document.querySelector('#report-section').scrollIntoView({behavior:'smooth'});"
                class="inline-flex items-center gap-2 text-[11px] text-slate-300 hover:text-emerald-300 transition-colors"
              >
                Scroll to AI Report
                <span class="icon" data-lucide="arrow-down-circle"></span>
              </button>
            </div>
          </form>
        </div>

        <!-- MAP + RISK SUMMARY -->
        <aside class="glass p-4 sm:p-5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <div>
              <p class="text-xs uppercase tracking-[0.2em] text-emerald-300/80">Live Geo View</p>
              <h3 class="text-lg font-semibold tracking-tight">Hazard Heat Map</h3>
            </div>
            <div class="text-right text-xs text-slate-300/80">
              <p>Total Detections</p>
              <p id="total-detections" class="text-emerald-300 font-mono text-sm">0</p>
            </div>
          </div>

          <div id="hazard-map" class="rounded-2xl overflow-hidden border border-slate-700/80 bg-slate-950/80"></div>

          <div class="grid grid-cols-3 gap-3 mt-2 text-[11px]">
            <div class="rounded-xl bg-slate-900/70 border border-rose-400/40 px-3 py-2.5">
              <p class="uppercase tracking-[0.18em] text-[10px] text-rose-200/80">High</p>
              <p id="count-high" class="mt-1 font-semibold text-xs text-slate-50">0</p>
            </div>
            <div class="rounded-xl bg-slate-900/70 border border-amber-400/40 px-3 py-2.5">
              <p class="uppercase tracking-[0.18em] text-[10px] text-amber-200/80">Medium</p>
              <p id="count-med" class="mt-1 font-semibold text-xs text-slate-50">0</p>
            </div>
            <div class="rounded-xl bg-slate-900/70 border border-emerald-400/40 px-3 py-2.5">
              <p class="uppercase tracking-[0.18em] text-[10px] text-emerald-200/80">Low</p>
              <p id="count-low" class="mt-1 font-semibold text-xs text-slate-50">0</p>
            </div>
          </div>

          <!-- Accident risk insight -->
          <div id="risk-card" class="mt-3 rounded-2xl bg-slate-950/70 border border-slate-700/80 p-3 text-[11px] text-slate-300">
            <p class="font-semibold text-xs mb-1">No analysis yet</p>
            <p>Upload an image to compute accident risk and see hotspot warnings here.</p>
          </div>
        </aside>
      </div>
    </section>

    <!-- HAZARD REPORT + LETTER -->
    <section id="report-section" class="mb-6">
      <div class="glass p-4 sm:p-6 lg:p-7">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <h3 class="text-lg sm:text-xl font-semibold tracking-tight flex items-center gap-2">
              Vision Hazard Report
              <span class="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
            </h3>
            <p class="text-xs text-slate-300/80 max-w-2xl">
              Generated from your OpenCV detection engine: each box becomes a structured hazard with severity and risk.
            </p>
          </div>
          <div class="flex flex-wrap gap-2 text-[10px] text-slate-300/80">
            <span class="px-2.5 py-1 rounded-full bg-slate-900/80 border border-slate-700/70 font-mono">
              Backend:&nbsp;Flask
            </span>
            <span class="px-2.5 py-1 rounded-full bg-slate-900/80 border border-slate-700/70 font-mono">
              Engine:&nbsp;OpenCV
            </span>
          </div>
        </div>

        <!-- No report placeholder -->
        <div id="no-report" class="rounded-2xl border border-dashed border-slate-700/80 bg-slate-950/60 p-5 text-sm text-slate-300 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div class="flex items-start gap-3">
            <span class="mt-0.5 text-slate-400" data-lucide="info"></span>
            <div>
              <p class="font-semibold text-slate-100">No analysis yet.</p>
              <p class="text-xs text-slate-300/90 max-w-xl">
                Upload a road image from the panel above. The backend will send a processed frame and detection list,
                which we’ll convert into a hazard breakdown and an actionable letter.
              </p>
            </div>
          </div>
          <button
            type="button"
            onclick="window.scrollTo({ top: 0, behavior: 'smooth' });"
            class="inline-flex items-center gap-2 text-[11px] font-medium px-3 py-1.5 rounded-full
                   bg-slate-900/80 border border-slate-600/80 hover:border-emerald-400/70
                   hover:text-emerald-200 transition-all"
          >
            <span class="icon" data-lucide="arrow-up-circle"></span>
            Go to Upload
          </button>
        </div>

        <!-- Report content -->
        <div id="report-content" class="hidden space-y-5">
          <div id="primary-hazard-card" class="rounded-2xl bg-slate-950/70 border border-emerald-500/40 p-4 sm:p-5">
            <div class="flex items-start justify-between gap-3">
              <div class="flex items-start gap-3">
                <span class="mt-0.5 text-emerald-300" data-lucide="alert-triangle"></span>
                <div>
                  <p class="text-xs uppercase tracking-[0.18em] text-emerald-200/80">
                    Primary Hazard
                  </p>
                  <p id="primary-type" class="text-sm sm:text-base font-semibold text-slate-50"></p>
                  <p id="primary-desc" class="mt-1 text-xs text-slate-200 leading-relaxed"></p>
                </div>
              </div>
              <div class="text-right text-xs">
                <span id="primary-badge" class="inline-flex items-center px-3 py-1 rounded-full border text-[11px]">
                  <!-- severity text filled later -->
                </span>
              </div>
            </div>
          </div>

          <!-- All hazards list -->
          <div class="rounded-2xl bg-slate-950/70 border border-slate-700/80 p-4 sm:p-5">
            <p class="text-xs uppercase tracking-[0.18em] text-slate-400 mb-3">
              All Detected Hazards
            </p>
            <div id="hazard-list" class="space-y-3 max-h-80 overflow-y-auto pr-1 text-xs">
              <!-- filled by JS -->
            </div>
          </div>

          <!-- Complaint letter (only if high risk) -->
          <div id="letter-container" class="hidden rounded-2xl bg-slate-950/80 border border-rose-500/60 p-4 sm:p-5">
            <div class="flex items-center gap-2 mb-3">
              <span class="icon text-rose-300" data-lucide="file-text"></span>
              <p class="text-sm font-semibold text-rose-50">
                Auto-Generated Complaint Letter for Authorities
              </p>
            </div>
            <div class="bg-slate-950/90 border border-slate-700/80 rounded-xl p-4 text-[11px] leading-relaxed text-slate-100 whitespace-pre-line" id="letter-text">
              <!-- filled by JS -->
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- FOOTER -->
    <footer class="mt-4 mb-2 flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-slate-500">
      <p>
        Built for hackathons •
        <span class="text-slate-300">Made by M. Surya Sai &amp; Team</span>
      </p>
      <p class="flex items-center gap-2">
        <span class="inline-flex h-1.5 w-1.5 rounded-full bg-emerald-400"></span>
        Design language: Glass • Neon • Map-first
      </p>
    </footer>
  </div>

  <!-- SCRIPTS -->
  <script>
    // ===== ICONS =====
    document.addEventListener("DOMContentLoaded", () => {
      if (window.lucide) lucide.createIcons();
    });

    // ===== GLOBAL STATE =====
    let lastDetections = [];
    let map, markerLayer;

    // ===== SEVERITY & RISK HELPERS =====
    function classifySeverity(det) {
      // Good things (working lights / clear signs) shouldn't count as danger
      const t = (det.type || "").toLowerCase();
      if (t.includes("working streetlight") || t.includes("clear")) {
        return "Info";
      }
      const c = det.confidence || 0;
      if (c >= 0.75) return "High";
      if (c >= 0.5) return "Medium";
      return "Low";
    }

    function computeRisk(detections) {
      let high = 0, med = 0, low = 0;
      const riskyTypes = ["pothole", "crack", "waterlogging", "water", "dark area", "obstructed"];

      detections.forEach(det => {
        const s = classifySeverity(det);
        const typeLower = (det.type || "").toLowerCase();
        const isRisky = riskyTypes.some(k => typeLower.includes(k));

        if (!isRisky || s === "Info") return;

        if (s === "High") high++;
        else if (s === "Medium") med++;
        else if (s === "Low") low++;
      });

      let level = "Low";
      if (high >= 2 || (high >= 1 && med >= 1)) level = "High";
      else if (med > 0) level = "Medium";

      return { level, high, med, low };
    }

    function buildDescription(det) {
      const [x, y, w, h] = det.bbox || [0, 0, 0, 0];
      const conf = (det.confidence || 0) * 100;
      return `${det.type} detected around pixel region (${x}, ${y}, ${w}, ${h}) with ${(conf).toFixed(1)}% confidence.`;
    }

    function buildLetterText(risk, detections) {
      const highHazards = detections
        .map(d => ({ ...d, severity: classifySeverity(d) }))
        .filter(d => d.severity === "High");

      const bulletLines = highHazards.map(d => `• ${d.type} – ${buildDescription(d)}`);

      return `
To
The Executive Engineer / Municipal Commissioner,
Roads & Buildings / Municipal Corporation,
[City Name]

Subject: Urgent complaint regarding unsafe road conditions and potential accident hotspot.

Respected Sir/Madam,

I am writing to bring to your kind notice the unsafe condition of a road stretch in our locality, as analysed using a computer-vision–based inspection system (Road Guardian – OpenCV powered).

The latest frame captured from this stretch indicates:
• ${risk.high} high–severity, ${risk.med} medium–severity and ${risk.low} low–severity infrastructure issues.
Based on this distribution, the area behaves like a HIGH accident-prone zone and requires immediate attention.

Major high-risk observations include:
${bulletLines.length ? bulletLines.join("\n") : "• Multiple high-confidence defect regions impacting driver safety."}

These issues can lead to vehicle instability, skidding, poor visibility and delayed reaction time, especially in night and rainy conditions. If not rectified, they may result in avoidable accidents and injuries to road users.

I therefore request you to kindly:
• Conduct an urgent on-site inspection of this stretch.
• Initiate immediate remedial works (pothole filling, drainage correction, restoration of streetlights, and clearing/repairing traffic signs).
• Implement necessary traffic calming and warning measures until permanent repair is completed.

I would be grateful if an action-taken report could be shared after rectification.

Thanking you,

Yours faithfully,
[Name]
[Address / Contact]
      `.trim();
    }

    // ===== MAP SETUP =====
    function initMap() {
      const baseLat = 17.385; // dummy center
      const baseLng = 78.486;

      map = L.map("hazard-map", { zoomControl: false }).setView([baseLat, baseLng], 13);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(map);

      markerLayer = L.layerGroup().addTo(map);
    }

    function updateMapMarkers(detections) {
      if (!map || !markerLayer) return;
      markerLayer.clearLayers();

      const baseLat = 17.385;
      const baseLng = 78.486;

      const risky = detections.map(d => ({
        ...d,
        severity: classifySeverity(d)
      }));

      const count = risky.length || 1;
      const radius = 0.01;

      risky.forEach((det, i) => {
        const angle = (2 * Math.PI * i) / count;
        const lat = baseLat + radius * Math.sin(angle);
        const lng = baseLng + radius * Math.cos(angle);

        let color = "#22c55e";
        if (det.severity === "High") color = "#fb7185"; // rose
        else if (det.severity === "Medium") color = "#facc15"; // yellow

        const marker = L.circleMarker([lat, lng], {
          radius: 8,
          color,
          fillColor: color,
          fillOpacity: 0.8
        }).addTo(markerLayer);

        marker.bindPopup(`${det.type} (${det.severity})`);
      });

      map.setView([baseLat, baseLng], count > 1 ? 14 : 13);
    }

    // ===== UI UPDATE =====
    function showError(msg) {
      const banner = document.getElementById("error-banner");
      const text = document.getElementById("error-text");
      text.textContent = msg;
      banner.classList.remove("hidden");
    }

    function clearError() {
      document.getElementById("error-banner").classList.add("hidden");
    }

    function updateUI(data, filename) {
      clearError();

      // show processed image
      const previewImg = document.getElementById("preview-image");
      const placeholder = document.getElementById("preview-placeholder");
      const lastName = document.getElementById("last-filename");

      previewImg.src = "data:image/jpeg;base64," + data.image;
      previewImg.classList.remove("hidden");
      placeholder.classList.add("hidden");

      if (filename) {
        lastName.textContent = "Last analyzed: " + filename;
        lastName.classList.remove("hidden");
      }

      const detections = data.detections || [];
      lastDetections = detections;

      // stats + risk
      document.getElementById("total-detections").textContent = detections.length;

      const risk = computeRisk(detections);
      document.getElementById("count-high").textContent = risk.high;
      document.getElementById("count-med").textContent = risk.med;
      document.getElementById("count-low").textContent = risk.low;

      const riskCard = document.getElementById("risk-card");
      let title = "", body = "", cardClasses = "";

      if (!detections.length) {
        title = "No issues detected with current rules";
        body = "The current frame did not trigger any significant pothole, waterlogging, lighting or signage issues.";
        cardClasses = "mt-3 rounded-2xl bg-slate-950/70 border border-slate-700/80 p-3 text-[11px] text-slate-300";
      } else if (risk.level === "High") {
        title = "High Accident Risk Zone";
        body = "Multiple high–severity defects detected. Treat this stretch as an accident hotspot and prioritize immediate repair.";
        cardClasses = "mt-3 rounded-2xl bg-rose-950/40 border border-rose-500/60 p-3 text-[11px] text-rose-50";
      } else if (risk.level === "Medium") {
        title = "Moderate Risk • Maintenance Needed";
        body = "Medium–severity issues detected. Preventive maintenance now can stop this from becoming a hotspot.";
        cardClasses = "mt-3 rounded-2xl bg-amber-950/40 border border-amber-500/60 p-3 text-[11px] text-amber-50";
      } else {
        title = "Low Risk • Road Condition Acceptable";
        body = "Only low–severity issues found. Continue routine inspection and minor patchwork.";
        cardClasses = "mt-3 rounded-2xl bg-emerald-950/30 border border-emerald-500/60 p-3 text-[11px] text-emerald-50";
      }

      riskCard.className = cardClasses;
      riskCard.innerHTML = `
        <p class="font-semibold text-xs mb-1">${title}</p>
        <p>${body}</p>
      `;

      // show report section
      document.getElementById("no-report").classList.add("hidden");
      document.getElementById("report-content").classList.remove("hidden");

      if (!detections.length) {
        document.getElementById("primary-type").textContent = "No prominent hazard";
        document.getElementById("primary-desc").textContent = "The current frame did not reveal any strong defect based on the rule-based detector.";
        document.getElementById("primary-badge").textContent = "Info";
        document.getElementById("primary-badge").className =
          "inline-flex items-center px-3 py-1 rounded-full border border-sky-400/60 bg-sky-500/10 text-sky-200";
        document.getElementById("hazard-list").innerHTML = "";
        document.getElementById("letter-container").classList.add("hidden");
        return;
      }

      // primary hazard = highest confidence risky detection
      const withSev = detections
        .map(d => ({ ...d, severity: classifySeverity(d) }))
        .sort((a, b) => (b.confidence || 0) - (a.confidence || 0));

      const primary = withSev[0];
      document.getElementById("primary-type").textContent = primary.type;
      document.getElementById("primary-desc").textContent = buildDescription(primary);

      const badge = document.getElementById("primary-badge");
      badge.textContent = primary.severity + " severity";

      if (primary.severity === "High") {
        badge.className = "inline-flex items-center px-3 py-1 rounded-full border border-rose-400/60 bg-rose-500/10 text-rose-100";
      } else if (primary.severity === "Medium") {
        badge.className = "inline-flex items-center px-3 py-1 rounded-full border border-amber-400/60 bg-amber-500/10 text-amber-100";
      } else if (primary.severity === "Low") {
        badge.className = "inline-flex items-center px-3 py-1 rounded-full border border-emerald-400/60 bg-emerald-500/10 text-emerald-100";
      } else {
        badge.className = "inline-flex items-center px-3 py-1 rounded-full border border-sky-400/60 bg-sky-500/10 text-sky-100";
      }

      // list all hazards
      const list = document.getElementById("hazard-list");
      list.innerHTML = "";

      withSev.forEach(det => {
        const [x, y, w, h] = det.bbox || [0, 0, 0, 0];
        const confPct = ((det.confidence || 0) * 100).toFixed(1);

        let dotClass = "bg-emerald-400";
        if (det.severity === "High") dotClass = "bg-rose-400";
        else if (det.severity === "Medium") dotClass = "bg-amber-400";

        let badgeClass =
          "border border-emerald-400/60 text-emerald-200 bg-emerald-500/10";
        if (det.severity === "High")
          badgeClass = "border border-rose-400/60 text-rose-200 bg-rose-500/10";
        else if (det.severity === "Medium")
          badgeClass = "border border-amber-400/60 text-amber-200 bg-amber-500/10";
        else if (det.severity === "Info")
          badgeClass = "border border-sky-400/60 text-sky-200 bg-sky-500/10";

        const card = document.createElement("div");
        card.className = "border border-slate-700/80 rounded-xl px-3.5 py-3 flex gap-3 text-xs bg-slate-900/60";
        card.innerHTML = `
          <div class="mt-0.5">
            <span class="h-2 w-2 rounded-full ${dotClass} inline-block"></span>
          </div>
          <div class="flex-1">
            <div class="flex flex-wrap justify-between gap-2 mb-0.5">
              <p class="font-semibold text-slate-50">${det.type}</p>
              <span class="px-2 py-0.5 rounded-full ${badgeClass}">
                ${det.severity} • ${confPct}%
              </span>
            </div>
            <p class="text-slate-200 leading-relaxed">
              Region (${x}, ${y}, ${w}, ${h}) analysed as ${det.type}.
            </p>
          </div>
        `;
        list.appendChild(card);
      });

      // complaint letter only if high risk
      const letterContainer = document.getElementById("letter-container");
      if (risk.level === "High") {
        const letterText = buildLetterText(risk, withSev);
        document.getElementById("letter-text").textContent = letterText;
        letterContainer.classList.remove("hidden");
      } else {
        letterContainer.classList.add("hidden");
      }

      // update map markers
      updateMapMarkers(detections);
    }

    // ===== UPLOAD & FORM HANDLING =====
    function setupUpload() {
      const dropzone = document.getElementById("dropzone");
      const fileInput = document.getElementById("file-input");
      const browseBtn = document.getElementById("browse-btn");
      const form = document.getElementById("upload-form");

      function handleFiles(files) {
        if (!files || !files.length) return;
        const f = files[0];
        // optional: show raw preview before processing
        const reader = new FileReader();
        reader.onload = e => {
          const img = document.getElementById("preview-image");
          const ph = document.getElementById("preview-placeholder");
          img.src = e.target.result;
          img.classList.remove("hidden");
          ph.classList.add("hidden");
        };
        reader.readAsDataURL(f);
      }

      browseBtn.addEventListener("click", () => fileInput.click());
      fileInput.addEventListener("change", e => handleFiles(e.target.files));

      ["dragenter", "dragover"].forEach(ev => {
        dropzone.addEventListener(ev, e => {
          e.preventDefault();
          e.stopPropagation();
          dropzone.classList.add("dropzone-hover");
        });
      });
      ["dragleave", "drop"].forEach(ev => {
        dropzone.addEventListener(ev, e => {
          e.preventDefault();
          e.stopPropagation();
          dropzone.classList.remove("dropzone-hover");
        });
      });
      dropzone.addEventListener("drop", e => {
        const files = e.dataTransfer.files;
        fileInput.files = files;
        handleFiles(files);
      });

      form.addEventListener("submit", async e => {
        e.preventDefault();
        clearError();

        const file = fileInput.files[0];
        if (!file) {
          showError("Please choose an image before analysing.");
          return;
        }

        const formData = new FormData();
        formData.append("file", file);

        // Add enabled detections
        document.querySelectorAll("input[name='detections']:checked").forEach(cb => {
          formData.append("detections[]", cb.value);
        });

        try {
          const res = await fetch("/process_image", {
            method: "POST",
            body: formData
          });

          const data = await res.json();
          if (!res.ok || !data.success) {
            throw new Error(data.error || "Unknown error from backend");
          }

          updateUI(data, file.name);
        } catch (err) {
          console.error(err);
          showError(err.message || "Error while processing image.");
        }
      });
    }

    // ===== INIT =====
    document.addEventListener("DOMContentLoaded", () => {
      if (window.lucide) lucide.createIcons();
      initMap();
      setupUpload();

      // logo glow
      const logo = document.getElementById("logo-icon");
      let glow = 0;
      setInterval(() => {
        glow = (glow + 1) % 360;
        logo.style.filter = `drop-shadow(0 0 10px hsla(${glow}, 80%, 60%, 0.9))`;
      }, 80);
    });
  </script>
</body>
</html>
