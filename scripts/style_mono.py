"""Classic in greys only, for print and for pages that keep colour for something else. Loaded by Diagram(..., style="mono")."""
from diagram import Diagram


class Style(Diagram):
    ink, line, accent = "#111827", "#4B5563", "#111827"
    group_fill, group_stroke, logo_color = "#F9FAFB", "#D1D5DB", "#374151"      # logos in grey too
    palette = {   # kind -> (fill, stroke, dashed, legend text): told apart by depth of grey and by dashes
        "service":  ("#FFFFFF", "#111827", False, "Service"),
        "screen":   ("#F3F4F6", "#374151", False, "Screen / client"),
        "store":    ("#E5E7EB", "#374151", False, "Data store"),
        "external": ("#FFFFFF", "#6B7280", True,  "External system"),
        "runtime":  ("#D1D5DB", "#374151", False, "Workload / runtime"),
        "good":     ("#FFFFFF", "#111827", False, "Success / final"),
        "bad":      ("#D1D5DB", "#111827", False, "Failure"),
        "held":     ("#F3F4F6", "#6B7280", True,  "Held / waiting"),
        "neutral":  ("#FFFFFF", "#9CA3AF", False, "Other"),
    }
