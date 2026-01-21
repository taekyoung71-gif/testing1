const NOMINAL_VOLTAGE = 3.7;
const SPEC_CAPACITY_AH_PER_G = 0.18;

const DENSITIES = {
  active: 3.2,
  binder: 1.2,
  conductive: 2.0,
  foil: 2.7,
  separator: 0.9,
  electrolyte: 1.2,
  can: 0.3,
};

const inputIds = [
  "cell-width",
  "cell-height",
  "cell-thickness",
  "foil-thickness",
  "coating-thickness",
  "cathode-layers",
  "separator-thickness",
  "separator-width",
  "active-material",
  "binder",
  "conductive-agent",
  "electrolyte-qty",
  "cell-format",
  "terminal-location",
];

const outputs = {
  weight: document.getElementById("result-weight"),
  voltage: document.getElementById("result-voltage"),
  capacity: document.getElementById("result-capacity"),
  engr: document.getElementById("result-engr"),
  env: document.getElementById("result-env"),
};

const compositionTotalEl = document.getElementById("composition-total");
const compositionNoteEl = document.getElementById("composition-note");
const terminalTop = document.getElementById("terminal-top");
const terminalSide = document.getElementById("terminal-side");
const drawingLabel = document.getElementById("drawing-label");
const terminalSelect = document.getElementById("terminal-location");

function toNumber(value) {
  const parsed = Number.parseFloat(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function clampNonNegative(value) {
  return value < 0 ? 0 : value;
}

function formatNumber(value, decimals = 2) {
  if (!Number.isFinite(value)) {
    return "0";
  }
  return value.toFixed(decimals);
}

function updateCompositionStatus(activePct, binderPct, conductivePct) {
  const total = activePct + binderPct + conductivePct;
  compositionTotalEl.textContent = `${formatNumber(total, 1)}%`;

  if (Math.abs(total - 100) <= 1) {
    compositionTotalEl.classList.remove("warn");
    compositionNoteEl.textContent = "Balanced composition.";
  } else {
    compositionTotalEl.classList.add("warn");
    compositionNoteEl.textContent = "Adjust to total 100%.";
  }

  return total;
}

function updateDrawing() {
  const terminalLocation = terminalSelect.value;
  const isTop = terminalLocation === "top";

  terminalTop.classList.toggle("hidden", !isTop);
  terminalSide.classList.toggle("hidden", isTop);
  drawingLabel.textContent = `Prismatic can with ${isTop ? "top" : "side"} terminal`;
}

function updateResults() {
  const width = clampNonNegative(toNumber(document.getElementById("cell-width").value));
  const height = clampNonNegative(toNumber(document.getElementById("cell-height").value));
  const thickness = clampNonNegative(toNumber(document.getElementById("cell-thickness").value));
  const foilThickness = clampNonNegative(toNumber(document.getElementById("foil-thickness").value));
  const coatingThickness = clampNonNegative(
    toNumber(document.getElementById("coating-thickness").value)
  );
  const cathodeLayers = clampNonNegative(
    toNumber(document.getElementById("cathode-layers").value)
  );
  const separatorThickness = clampNonNegative(
    toNumber(document.getElementById("separator-thickness").value)
  );
  const separatorWidth = clampNonNegative(
    toNumber(document.getElementById("separator-width").value)
  );
  const activePct = clampNonNegative(toNumber(document.getElementById("active-material").value));
  const binderPct = clampNonNegative(toNumber(document.getElementById("binder").value));
  const conductivePct = clampNonNegative(
    toNumber(document.getElementById("conductive-agent").value)
  );
  const electrolyteQty = clampNonNegative(
    toNumber(document.getElementById("electrolyte-qty").value)
  );

  const compositionTotal = updateCompositionStatus(activePct, binderPct, conductivePct);
  const normalizedActive = compositionTotal > 0 ? activePct / compositionTotal : 0;
  const normalizedBinder = compositionTotal > 0 ? binderPct / compositionTotal : 0;
  const normalizedConductive = compositionTotal > 0 ? conductivePct / compositionTotal : 0;

  const cellVolumeCm3 = (width * height * thickness) / 1000;
  const areaMm2 = separatorWidth * height;
  const coatingThicknessMm = coatingThickness / 1000;
  const foilThicknessMm = foilThickness / 1000;
  const separatorThicknessMm = separatorThickness / 1000;

  const coatingVolumeMm3 = areaMm2 * coatingThicknessMm;
  const coatingVolumeCm3 = (coatingVolumeMm3 * cathodeLayers) / 1000;
  const activeVolumeCm3 = coatingVolumeCm3 * normalizedActive;

  const activeMassG = activeVolumeCm3 * DENSITIES.active;
  const capacityAh = activeMassG * SPEC_CAPACITY_AH_PER_G;

  const compositeDensity =
    normalizedActive * DENSITIES.active +
    normalizedBinder * DENSITIES.binder +
    normalizedConductive * DENSITIES.conductive;

  const cathodeCoatingMassG = coatingVolumeCm3 * compositeDensity;
  const foilVolumeCm3 = (areaMm2 * foilThicknessMm * cathodeLayers) / 1000;
  const foilMassG = foilVolumeCm3 * DENSITIES.foil;

  const separatorLayers = Math.max(1, Math.round(cathodeLayers + 1));
  const separatorVolumeCm3 =
    (areaMm2 * separatorThicknessMm * separatorLayers) / 1000;
  const separatorMassG = separatorVolumeCm3 * DENSITIES.separator;

  const electrodeStackMassG = (cathodeCoatingMassG + foilMassG) * 1.9;
  const electrolyteMassG = electrolyteQty * DENSITIES.electrolyte;
  const canMassG = cellVolumeCm3 * DENSITIES.can;

  const cellWeightG =
    electrodeStackMassG + separatorMassG + electrolyteMassG + canMassG;

  const energyWh = capacityAh * NOMINAL_VOLTAGE;
  const energyDensityWhKg = cellWeightG > 0 ? energyWh / (cellWeightG / 1000) : 0;
  const energyDensityWhL = cellVolumeCm3 > 0 ? energyWh / (cellVolumeCm3 / 1000) : 0;

  outputs.weight.textContent = formatNumber(cellWeightG, 1);
  outputs.voltage.textContent = formatNumber(NOMINAL_VOLTAGE, 2);
  outputs.capacity.textContent = formatNumber(capacityAh, 2);
  outputs.engr.textContent = formatNumber(energyDensityWhKg, 1);
  outputs.env.textContent = formatNumber(energyDensityWhL, 1);
}

function init() {
  inputIds.forEach((id) => {
    const element = document.getElementById(id);
    if (!element) {
      return;
    }
    element.addEventListener("input", () => {
      updateResults();
      updateDrawing();
    });
  });

  updateResults();
  updateDrawing();
}

init();
