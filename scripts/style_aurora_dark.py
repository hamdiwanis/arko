"""Aurora on a dark page. Loaded by Diagram(..., style="aurora-dark"); sizes and calls are those of aurora."""
from style_aurora import Style as Aurora, KINDS

TINTS = {"service": "#1E1B4B", "screen": "#2A1A4A", "store": "#33270B", "external": "#1C2128", "runtime": "#0B2E22",
         "good": "#0B2E22", "bad": "#3A1D0B", "held": "#33270B", "neutral": "#161B22"}


class Style(Aurora):
    ink, line, accent, bg = "#E6EDF3", "#8B95A7", "#FB7185", "#0D1117"
    pal = {k: (a, b, TINTS[k]) for k, (a, b, _) in KINDS.items()}
    card, edge_c, ext_c, panel, panel_c, sub, pill_ink, title_c, chip, chip_ink, shadow = (
        "#161B22", "#2A3140", "#4B5563", "#10151D", "#222A36", "#9AA4B5", "#C9D1D9", "#9AA4B5", "#1E1B4B", "#C7D2FE", ("#000000", 0.45))
    thick_c = "#34D399"
