import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Line2 } from "three/addons/lines/Line2.js";
import { LineGeometry } from "three/addons/lines/LineGeometry.js";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";
import "./style.css";

const manifestUrl = new URL("data/manifest.json", document.baseURI);
const elements = {
  viewer: document.querySelector("#viewer"),
  phantom: document.querySelector("#phantom-select"),
  system: document.querySelector("#system-select"),
  acquisition: document.querySelector("#acquisition-select"),
  completeGt: document.querySelector("#toggle-complete-gt"),
  matchedGt: document.querySelector("#toggle-matched-gt"),
  sensors: document.querySelector("#toggle-sensors"),
  colorCap: document.querySelector("#color-cap"),
  colorCapOutput: document.querySelector("#color-cap-output"),
  colorbarMax: document.querySelector("#colorbar-max"),
  metrics: document.querySelector("#metrics-list"),
  title: document.querySelector("#case-title"),
  note: document.querySelector("#case-note"),
  version: document.querySelector("#dataset-version"),
  download: document.querySelector("#download-case"),
  reset: document.querySelector("#reset-camera"),
  tooltip: document.querySelector("#tooltip"),
  loading: document.querySelector("#loading"),
};

const state = {
  manifest: null,
  caseData: null,
  caseEntry: null,
  view: "3d",
  colorCap: 1,
};

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf5f6f7);

const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 100000);
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
elements.viewer.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.zoomToCursor = true;

const content = new THREE.Group();
scene.add(content);

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let hitPoints = null;
let displayBounds = new THREE.Box3();
let sensorMarkers = [];

const viridisStops = [
  [0.0, "#440154"],
  [0.13, "#482878"],
  [0.25, "#3e4989"],
  [0.38, "#31688e"],
  [0.5, "#26828e"],
  [0.63, "#1f9e89"],
  [0.75, "#35b779"],
  [0.88, "#6ece58"],
  [1.0, "#fde725"],
];

function toggleIsOn(element) {
  return element.getAttribute("aria-pressed") === "true";
}

function colorAt(value) {
  const t = THREE.MathUtils.clamp(value, 0, 1);
  for (let index = 1; index < viridisStops.length; index += 1) {
    if (t <= viridisStops[index][0]) {
      const [leftT, leftHex] = viridisStops[index - 1];
      const [rightT, rightHex] = viridisStops[index];
      const local = (t - leftT) / Math.max(rightT - leftT, 1e-9);
      return new THREE.Color(leftHex).lerp(new THREE.Color(rightHex), local);
    }
  }
  return new THREE.Color(viridisStops.at(-1)[1]);
}

function errorColors(values) {
  return values.flatMap((value) => colorAt(value / state.colorCap).toArray());
}

function makeLine(points, options = {}) {
  const geometry = new LineGeometry();
  geometry.setPositions(points.flat());
  if (options.values) geometry.setColors(errorColors(options.values));
  const material = new LineMaterial({
    // vertex colours are multiplied by this, so it must be white when they are used
    color: options.color ?? (options.values ? 0xffffff : 0x30363b),
    linewidth: options.width ?? 2,
    vertexColors: Boolean(options.values),
    transparent: options.opacity !== undefined,
    opacity: options.opacity ?? 1,
    worldUnits: false,
  });
  const line = new Line2(geometry, material);
  line.computeLineDistances();
  return line;
}

function clearContent() {
  hitPoints?.geometry.dispose();
  sensorMarkers.forEach(({ element }) => element.remove());
  sensorMarkers = [];
  for (const line of content.children) {
    line.geometry.dispose();
    line.material.dispose();
  }
  content.clear();
  hitPoints = null;
}

function addSensors(points) {
  for (const point of points) {
    const element = document.createElement("span");
    element.className = "sensor-marker";
    element.setAttribute("aria-hidden", "true");
    elements.viewer.appendChild(element);
    sensorMarkers.push({ element, point: new THREE.Vector3(...point) });
  }
}

function updateSensorOverlays() {
  const visible = toggleIsOn(elements.sensors);
  const width = elements.viewer.clientWidth;
  const height = elements.viewer.clientHeight;
  // controls.update() moved the camera; refresh its matrices now, not in the next render
  camera.updateMatrixWorld();
  for (const marker of sensorMarkers) {
    const projected = marker.point.clone().project(camera);
    const onScreen = projected.z >= -1 && projected.z <= 1;
    marker.element.hidden = !visible || !onScreen;
    marker.element.style.left = `${(projected.x * 0.5 + 0.5) * width}px`;
    marker.element.style.top = `${(-projected.y * 0.5 + 0.5) * height}px`;
  }
}

function updatePredictionColors() {
  const prediction = content.getObjectByName("prediction");
  if (!prediction || !state.caseData) return;
  prediction.geometry.setColors(errorColors(state.caseData.geometry.prediction_error_mm));
  prediction.geometry.attributes.instanceColorStart.needsUpdate = true;
  prediction.geometry.attributes.instanceColorEnd.needsUpdate = true;
}

function renderCase() {
  clearContent();
  const geometry = state.caseData.geometry;
  const allPoints = [
    ...geometry.complete_gt_mm,
    ...geometry.matched_gt_mm,
    ...geometry.prediction_mm,
  ].map((point) => new THREE.Vector3(...point));
  displayBounds = new THREE.Box3().setFromPoints(allPoints);

  const completeGt = makeLine(geometry.complete_gt_mm, {
    color: 0xbfc4c8,
    width: 1.4,
    opacity: 0.72,
  });
  completeGt.name = "complete-gt";
  completeGt.visible = toggleIsOn(elements.completeGt);
  content.add(completeGt);

  const matchedGt = makeLine(geometry.matched_gt_mm, {
    color: 0x30363b,
    width: 2.2,
  });
  matchedGt.name = "matched-gt";
  matchedGt.visible = toggleIsOn(elements.matchedGt);
  content.add(matchedGt);

  const prediction = makeLine(geometry.prediction_mm, {
    values: geometry.prediction_error_mm,
    width: 5.2,
  });
  prediction.name = "prediction";
  prediction.renderOrder = 2;
  content.add(prediction);

  addSensors(geometry.sensors_mm);

  // never rendered; only raycast against for the hover tooltip
  hitPoints = new THREE.Points(
    new THREE.BufferGeometry().setFromPoints(geometry.prediction_mm.map((point) => new THREE.Vector3(...point))),
  );

  fitCamera(state.view);
  updateVisibility();
}

function fitCamera(view) {
  state.view = view;
  const center = displayBounds.getCenter(new THREE.Vector3());
  const size = displayBounds.getSize(new THREE.Vector3());
  const radius = Math.max(size.length() * 0.56, 10);
  const directions = {
    "3d": new THREE.Vector3(1.35, -1.35, 1.05),
    xy: new THREE.Vector3(0, 0, 1),
    xz: new THREE.Vector3(0, -1, 0),
    yz: new THREE.Vector3(1, 0, 0),
  };
  const up = view === "xy" ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(0, 0, 1);
  camera.up.copy(up);
  camera.position.copy(center).add(directions[view].normalize().multiplyScalar(radius * 3));
  controls.target.copy(center);
  controls.enableRotate = view === "3d";
  controls.update();

  const aspect = Math.max(elements.viewer.clientWidth / elements.viewer.clientHeight, 0.2);
  const halfHeight = radius * 0.92;
  camera.left = -halfHeight * aspect;
  camera.right = halfHeight * aspect;
  camera.top = halfHeight;
  camera.bottom = -halfHeight;
  camera.zoom = 1;
  camera.near = 0.01;
  camera.far = radius * 12;
  camera.updateProjectionMatrix();
  controls.saveState();

  document.querySelectorAll("[data-view]").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view);
  });
}

function updateVisibility() {
  const complete = content.getObjectByName("complete-gt");
  const matched = content.getObjectByName("matched-gt");
  if (complete) complete.visible = toggleIsOn(elements.completeGt);
  if (matched) matched.visible = toggleIsOn(elements.matchedGt);
  updateSensorOverlays();
}

function populateSelect(select, values, selected, labeler = (value) => value) {
  select.replaceChildren();
  for (const value of values) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = labeler(value);
    option.selected = String(value) === String(selected);
    select.appendChild(option);
  }
}

function refreshSystems(preferred) {
  const phantom = state.manifest.phantoms.find((item) => item.id === elements.phantom.value);
  const selected = phantom.systems.includes(preferred) ? preferred : phantom.systems[0];
  populateSelect(elements.system, phantom.systems, selected);
  refreshAcquisitions();
}

function refreshAcquisitions(preferred) {
  const cases = state.manifest.cases.filter(
    (entry) => entry.phantom === elements.phantom.value && entry.system === elements.system.value,
  );
  const representative = cases.find((entry) => entry.representative);
  const selected = cases.some((entry) => entry.acquisition === Number(preferred))
    ? Number(preferred)
    : representative?.acquisition ?? cases[0].acquisition;
  populateSelect(
    elements.acquisition,
    cases.map((entry) => entry.acquisition),
    selected,
    (value) => {
      const entry = cases.find((candidate) => candidate.acquisition === value);
      return `${value}${entry.representative ? " (paper)" : ""}${entry.best ? " (best)" : ""}`;
    },
  );
}

function updateMetadata() {
  const data = state.caseData;
  const labels = [
    ["Median", data.metrics.median_mm],
    ["RMSE", data.metrics.rmse_mm],
    ["P95", data.metrics.p95_mm],
    ["Chamfer", data.metrics.chamfer_mm],
    ["Hausdorff", data.metrics.hausdorff_mm],
  ];
  elements.metrics.replaceChildren();
  for (const [label, value] of labels) {
    const term = document.createElement("dt");
    term.textContent = label;
    const definition = document.createElement("dd");
    definition.textContent = `${Number(value).toFixed(3)} mm`;
    elements.metrics.append(term, definition);
  }
  elements.title.textContent = `${data.phantom} · ${data.system} · acquisition ${data.acquisition}`;
  const tags = [];
  if (data.selection.representative_by_rmse) tags.push("article representative");
  if (data.selection.best_by_rmse) tags.push("lowest RMSE");
  elements.note.textContent = tags.join(" · ");
  elements.download.href = new URL(`data/${state.caseEntry.path}`, document.baseURI).href;
}

async function loadSelectedCase() {
  elements.loading.hidden = false;
  elements.tooltip.hidden = true;
  tooltipPinned = false;
  const acquisition = Number(elements.acquisition.value);
  state.caseEntry = state.manifest.cases.find(
    (entry) =>
      entry.phantom === elements.phantom.value &&
      entry.system === elements.system.value &&
      entry.acquisition === acquisition,
  );
  const response = await fetch(new URL(`data/${state.caseEntry.path}`, document.baseURI));
  if (!response.ok) throw new Error(`Could not load ${state.caseEntry.path}`);
  state.caseData = await response.json();
  state.colorCap = state.caseData.display.shared_phantom_color_cap_mm;
  const rawMax = Math.max(state.caseData.display.shared_phantom_raw_max_mm, state.colorCap);
  elements.colorCap.min = Math.max(0.1, Math.floor(state.colorCap * 0.25 * 10) / 10);
  elements.colorCap.max = Math.ceil(rawMax * 10) / 10;
  elements.colorCap.value = state.colorCap;
  updateColorLabels();
  updateMetadata();
  renderCase();
  elements.loading.hidden = true;
}

function updateColorLabels() {
  elements.colorCapOutput.textContent = `${state.colorCap.toFixed(1)} mm`;
  elements.colorbarMax.textContent = `${state.colorCap.toFixed(1)} mm`;
}

function resize() {
  const width = Math.max(elements.viewer.clientWidth, 1);
  const height = Math.max(elements.viewer.clientHeight, 1);
  renderer.setSize(width, height, false);
  if (!displayBounds.isEmpty()) fitCamera(state.view);
}

// Returns whether the pointer is over the curve; shows or hides the tooltip accordingly.
function showTooltipAt(event) {
  if (!hitPoints || !state.caseData) return false;
  const bounds = renderer.domElement.getBoundingClientRect();
  pointer.x = ((event.clientX - bounds.left) / bounds.width) * 2 - 1;
  pointer.y = -((event.clientY - bounds.top) / bounds.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  // 8 px pick radius in screen space, so it doesn't grow with zoom
  raycaster.params.Points.threshold = (8 * (camera.top - camera.bottom)) / camera.zoom / bounds.height;
  const intersection = raycaster.intersectObject(hitPoints)[0];
  elements.tooltip.hidden = !intersection;
  if (!intersection) return false;
  const index = intersection.index;
  const point = state.caseData.geometry.prediction_mm[index];
  const error = state.caseData.geometry.prediction_error_mm[index];
  elements.tooltip.innerHTML = `<strong>${error.toFixed(3)} mm</strong><span>Point ${index}</span><span>X ${point[0].toFixed(2)} · Y ${point[1].toFixed(2)} · Z ${point[2].toFixed(2)}</span>`;
  elements.tooltip.style.left = `${event.clientX - bounds.left + 14}px`;
  elements.tooltip.style.top = `${event.clientY - bounds.top + 14}px`;
  return true;
}

async function initialise() {
  const response = await fetch(manifestUrl);
  if (!response.ok) throw new Error("Dataset manifest is missing. Run npm run export:data.");
  state.manifest = await response.json();
  elements.version.textContent = `Dataset ${state.manifest.dataset_version}`;
  populateSelect(
    elements.phantom,
    state.manifest.phantoms.map((item) => item.id),
    state.manifest.default_case.phantom,
    (value) => {
      const item = state.manifest.phantoms.find((phantom) => phantom.id === value);
      return `${value} · ${item.format}`;
    },
  );
  refreshSystems(state.manifest.default_case.system);
  await loadSelectedCase();
}

elements.phantom.addEventListener("change", async () => {
  refreshSystems(elements.system.value);
  await loadSelectedCase();
});
elements.system.addEventListener("change", async () => {
  refreshAcquisitions();
  await loadSelectedCase();
});
elements.acquisition.addEventListener("change", loadSelectedCase);
[elements.completeGt, elements.matchedGt, elements.sensors].forEach((toggle) => {
  toggle.addEventListener("click", () => {
    toggle.setAttribute("aria-pressed", String(!toggleIsOn(toggle)));
    updateVisibility();
  });
});
elements.colorCap.addEventListener("input", () => {
  state.colorCap = Number(elements.colorCap.value);
  updateColorLabels();
  updatePredictionColors();
});
elements.reset.addEventListener("click", () => fitCamera(state.view));
document.querySelector("#view-controls").addEventListener("click", (event) => {
  const button = event.target.closest("[data-view]");
  if (button) fitCamera(button.dataset.view);
});
// Hover shows the tooltip; a click on the curve pins it, a click elsewhere unpins it.
let tooltipPinned = false;
let pointerDownAt = null;
renderer.domElement.addEventListener("pointermove", (event) => {
  if (!tooltipPinned) showTooltipAt(event);
});
renderer.domElement.addEventListener("pointerleave", () => {
  if (!tooltipPinned) elements.tooltip.hidden = true;
});
renderer.domElement.addEventListener("pointerdown", (event) => {
  pointerDownAt = [event.clientX, event.clientY];
});
renderer.domElement.addEventListener("click", (event) => {
  // a rotate/pan drag also ends in a click; ignore those
  if (pointerDownAt && Math.hypot(event.clientX - pointerDownAt[0], event.clientY - pointerDownAt[1]) > 4) return;
  tooltipPinned = showTooltipAt(event);
});

new ResizeObserver(resize).observe(elements.viewer);

function animate() {
  controls.update();
  updateSensorOverlays();
  renderer.render(scene, camera);
  requestAnimationFrame(animate);
}

initialise().catch((error) => {
  elements.loading.textContent = error.message;
  elements.loading.classList.add("error");
  console.error(error);
});
animate();
