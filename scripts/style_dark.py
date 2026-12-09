"""The classic style on a dark page. Loaded by Diagram(..., style="dark"); every call is the same as classic."""
from diagram import Diagram


class Style(Diagram):
    ink, line, accent, bg = "#E6EDF3", "#8B95A7", "#FB7185", "#0D1117"
    group_fill, group_stroke, logo_color = "#10151D", "#2A3140", "#E6EDF3"
    palette = {   # kind -> (fill, stroke, dashed, legend text)
        "service":  ("#1E1B4B", "#818CF8", False, "Service"),
        "screen":   ("#2A1A4A", "#C084FC", False, "Screen / client"),
        "store":    ("#33270B", "#FBBF24", False, "Data store"),
        "external": ("#1C2128", "#94A3B8", True,  "External system"),
        "runtime":  ("#0B2E22", "#34D399", False, "Workload / runtime"),
        "good":     ("#0B2E22", "#34D399", False, "Success / final"),
        "bad":      ("#3A1D0B", "#FB923C", False, "Failure"),
        "held":     ("#33270B", "#FBBF24", False, "Held / waiting"),
        "neutral":  ("#161B22", "#CBD5E1", False, "Other"),
    }
