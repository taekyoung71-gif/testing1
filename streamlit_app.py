import math

import streamlit as st


st.set_page_config(page_title="Cell Design Tools", layout="wide")

NOMINAL_VOLTAGE = 3.7
SPEC_CAPACITY_AH_PER_G = 0.18

DENSITIES = {
    "active": 3.2,
    "binder": 1.2,
    "conductive": 2.0,
    "foil": 2.7,
    "separator": 0.9,
    "electrolyte": 1.2,
    "can": 0.3,
}


def clamp_non_negative(value: float) -> float:
    return max(0.0, value)


def format_number(value: float, decimals: int = 2) -> str:
    if not math.isfinite(value):
        return "0"
    return f"{value:.{decimals}f}"


def number_row(label: str, key: str, value: float, unit: str, step: float) -> float:
    col_label, col_input, col_unit = st.columns([2.4, 1.2, 0.6])
    col_label.markdown(f"**{label}**")
    entry = col_input.number_input(
        label,
        key=key,
        value=value,
        min_value=0.0,
        step=step,
        label_visibility="collapsed",
    )
    col_unit.markdown(unit)
    return clamp_non_negative(float(entry))


st.title("Cell Design Tools")
st.caption(
    "Use early-stage sizing to explore prismatic cell concepts. "
    "Results are estimates and should be validated with detailed models."
)

left_col, right_col = st.columns([1.2, 0.8], gap="large")

with left_col:
    st.subheader("Design Factors")
    st.markdown("**Cell dimensions**")
    cell_width = number_row("Cell width", "cell_width", 70.0, "mm", 0.1)
    cell_height = number_row("Cell height", "cell_height", 100.0, "mm", 0.1)
    cell_thickness = number_row("Cell thickness", "cell_thickness", 10.0, "mm", 0.1)

    st.markdown("**Electrode dimensions**")
    foil_thickness = number_row("Foil thickness", "foil_thickness", 15.0, "um", 0.1)
    coating_thickness = number_row(
        "Coating thickness", "coating_thickness", 85.0, "um", 0.1
    )
    cathode_layers = number_row("Cathode layers", "cathode_layers", 20.0, "count", 1.0)

    st.markdown("**Separator dimensions**")
    separator_thickness = number_row(
        "Separator thickness", "separator_thickness", 16.0, "um", 0.1
    )
    separator_width = number_row("Separator width", "separator_width", 65.0, "mm", 0.1)

    st.markdown("**Electrode composition**")
    active_pct = number_row("Active material", "active_material", 93.0, "%", 0.1)
    binder_pct = number_row("Binder", "binder", 4.0, "%", 0.1)
    conductive_pct = number_row("Conductive agent", "conductive_agent", 3.0, "%", 0.1)

    st.markdown("**Electrolyte**")
    electrolyte_qty = number_row(
        "Filling quantity", "electrolyte_qty", 3.5, "mL", 0.1
    )

    composition_total = active_pct + binder_pct + conductive_pct
    total_text = format_number(composition_total, 1)

    if abs(composition_total - 100) <= 1:
        st.success(f"Composition total: {total_text}% (balanced)")
    else:
        st.warning(f"Composition total: {total_text}% (adjust to 100%)")

    normalized_active = active_pct / composition_total if composition_total > 0 else 0.0
    normalized_binder = binder_pct / composition_total if composition_total > 0 else 0.0
    normalized_conductive = (
        conductive_pct / composition_total if composition_total > 0 else 0.0
    )

    cell_volume_cm3 = (cell_width * cell_height * cell_thickness) / 1000
    area_mm2 = separator_width * cell_height
    coating_thickness_mm = coating_thickness / 1000
    foil_thickness_mm = foil_thickness / 1000
    separator_thickness_mm = separator_thickness / 1000

    coating_volume_mm3 = area_mm2 * coating_thickness_mm
    coating_volume_cm3 = (coating_volume_mm3 * cathode_layers) / 1000
    active_volume_cm3 = coating_volume_cm3 * normalized_active
    active_mass_g = active_volume_cm3 * DENSITIES["active"]
    capacity_ah = active_mass_g * SPEC_CAPACITY_AH_PER_G

    composite_density = (
        normalized_active * DENSITIES["active"]
        + normalized_binder * DENSITIES["binder"]
        + normalized_conductive * DENSITIES["conductive"]
    )
    cathode_coating_mass_g = coating_volume_cm3 * composite_density
    foil_volume_cm3 = (area_mm2 * foil_thickness_mm * cathode_layers) / 1000
    foil_mass_g = foil_volume_cm3 * DENSITIES["foil"]

    separator_layers = max(1, round(cathode_layers + 1))
    separator_volume_cm3 = (
        area_mm2 * separator_thickness_mm * separator_layers
    ) / 1000
    separator_mass_g = separator_volume_cm3 * DENSITIES["separator"]

    electrode_stack_mass_g = (cathode_coating_mass_g + foil_mass_g) * 1.9
    electrolyte_mass_g = electrolyte_qty * DENSITIES["electrolyte"]
    can_mass_g = cell_volume_cm3 * DENSITIES["can"]
    cell_weight_g = (
        electrode_stack_mass_g + separator_mass_g + electrolyte_mass_g + can_mass_g
    )

    energy_wh = capacity_ah * NOMINAL_VOLTAGE
    energy_density_whkg = energy_wh / (cell_weight_g / 1000) if cell_weight_g > 0 else 0.0
    energy_density_whl = energy_wh / (cell_volume_cm3 / 1000) if cell_volume_cm3 > 0 else 0.0

    st.subheader("Results")
    results_table = {
        "Metric": [
            "Cell weight",
            "Cell nominal voltage",
            "Cell capacity",
            "Energy density",
            "Energy density",
        ],
        "Value": [
            format_number(cell_weight_g, 1),
            format_number(NOMINAL_VOLTAGE, 2),
            format_number(capacity_ah, 2),
            format_number(energy_density_whkg, 1),
            format_number(energy_density_whl, 1),
        ],
        "Unit": ["g", "V", "Ah", "Wh/kg", "Wh/L"],
    }
    st.table(results_table)
    st.caption("Estimates assume simplified geometry and mass models.")

with right_col:
    st.subheader("3D Cell Drawing")
    cell_format = st.selectbox("Cell format", ["Prismatic can"], index=0)
    terminal_location = st.selectbox(
        "Terminal location", ["Top of can", "Side of can"], index=0
    )
    is_top_terminal = terminal_location == "Top of can"

    terminal_top_style = "" if is_top_terminal else "display: none;"
    terminal_side_style = "" if not is_top_terminal else "display: none;"
    terminal_label = "top" if is_top_terminal else "side"

    svg = f"""
    <svg viewBox="0 0 320 240" role="img" aria-label="Prismatic can drawing">
      <polygon fill="#e9edf7" stroke="#aeb7c8" stroke-width="1.2"
        points="70,70 100,40 260,40 230,70" />
      <polygon fill="#d1d8e6" stroke="#aeb7c8" stroke-width="1.2"
        points="230,70 260,40 260,150 230,180" />
      <rect fill="#dfe5f2" stroke="#aeb7c8" stroke-width="1.2"
        x="70" y="70" width="160" height="110" />
      <rect fill="#c2cbe0" stroke="#9aa6be" stroke-width="1"
        x="90" y="52" width="120" height="14" rx="4" />
      <circle cx="190" cy="57" r="6"
        fill="#2f6fed" stroke="#1d4ed8" stroke-width="1"
        style="{terminal_top_style}" />
      <circle cx="252" cy="105" r="6"
        fill="#2f6fed" stroke="#1d4ed8" stroke-width="1"
        style="{terminal_side_style}" />
      <line x1="70" y1="70" x2="100" y2="40" stroke="#9aa6be" stroke-width="1" />
      <line x1="230" y1="70" x2="260" y2="40" stroke="#9aa6be" stroke-width="1" />
      <line x1="230" y1="180" x2="260" y2="150" stroke="#9aa6be" stroke-width="1" />
      <line x1="70" y1="180" x2="230" y2="180" stroke="#9aa6be" stroke-width="1" />
    </svg>
    """

    st.markdown(svg, unsafe_allow_html=True)
    st.write(f"{cell_format} with {terminal_label} terminal.")
