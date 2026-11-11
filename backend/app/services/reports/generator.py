"""Professional PDF inspection report (ReportLab)."""
from __future__ import annotations

import logging
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.core.config import get_settings
from backend.app.core.exceptions import ReportError
from backend.app.core.logging import log_event
from backend.app.models.entities import Inspection
from backend.app.services.media import ImageStore

log = logging.getLogger("app.reports")
NAVY, STEEL, LIGHT = colors.HexColor("#14212e"), colors.HexColor("#5b6b7a"), colors.HexColor("#eef2f5")
SEV = {"low": "#2f9e44", "medium": "#d98a00", "high": "#e8590c", "critical": "#c92a2a", "none": "#5b6b7a"}


def _img(store: ImageStore, ins: Inspection, kind: str, width_mm: float):
    for im in ins.images:
        if im.kind == kind:
            p = store.resolve(im.path)
            from PIL import Image
            with Image.open(p) as pi:
                w, h = pi.size
            return RLImage(str(p), width=width_mm * mm, height=width_mm * mm * h / w)
    return None


def build_report(ins: Inspection) -> bytes:
    s, store = get_settings(), ImageStore()
    try:
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm,
                                bottomMargin=16 * mm, title=f"Inspection Report {ins.code}")
        ss = getSampleStyleSheet()
        h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=NAVY, fontSize=12, spaceBefore=10, spaceAfter=4)
        body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12, textColor=colors.HexColor("#222"))
        small = ParagraphStyle("s", parent=body, fontSize=8, textColor=STEEL)
        el = []
        head = Table([[Paragraph("<font color='white' size=15><b>STEEL DEFECT INTELLIGENT INSPECTION</b></font><br/>"
                                 "<font color='#c7d2dc' size=10>Inspection Report</font>", body),
                       Paragraph(f"<para align='right'><font color='white' size=11><b>{ins.code}</b></font><br/>"
                                 f"<font color='#c7d2dc' size=8>{s.mode_label} DATA</font></para>", body)]],
                     colWidths=[120 * mm, 58 * mm])
        head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                  ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10)]))
        el += [head, Spacer(1, 6)]
        if ins.data_source == "demo":
            el.append(Paragraph("<b>DEMO DATA.</b> Detections, severity and explanations in this report are simulated "
                                "and are not validated model results.", small))

        mv = ins.model_version
        info = [["Inspection ID", ins.code, "Operator", ins.operator or "-"],
                ["Date", ins.created_at.strftime("%Y-%m-%d"), "Batch ID", ins.batch.code if ins.batch else "-"],
                ["Time", ins.created_at.strftime("%H:%M:%S"), "Production line", ins.batch.production_line if ins.batch else "-"],
                ["Image", ins.image_name, "Model / version", f"{mv.name} {mv.version}" if mv else "-"],
                ["Detection mode", ins.detection_mode.upper() + f" ({ins.data_source.upper()})", "Threshold", f"{ins.confidence_threshold:.2f}"]]
        t = Table(info, colWidths=[28 * mm, 60 * mm, 32 * mm, 58 * mm])
        t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 8.5), ("TEXTCOLOR", (0, 0), (0, -1), STEEL),
                               ("TEXTCOLOR", (2, 0), (2, -1), STEEL), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d5dde4")),
                               ("BACKGROUND", (0, 0), (0, -1), LIGHT), ("BACKGROUND", (2, 0), (2, -1), LIGHT)]))
        el += [Paragraph("Inspection information", h2), t]

        for title, kind in (("Input image", "original"), ("Enhanced image", "enhanced"), ("Detection result", "annotated")):
            im = _img(store, ins, kind, 85)
            if im:
                el.append(KeepTogether([Paragraph(title, h2), im]))

        el.append(Paragraph("Detected defects", h2))
        rows = [["#", "Defect", "Confidence", "X1", "Y1", "X2", "Y2", "Area (px)", "Severity"]]
        for n, d in enumerate(ins.detections, 1):
            rows.append([n, s.display_name(d.class_name), f"{d.confidence:.2f}", int(d.x1), int(d.y1), int(d.x2),
                         int(d.y2), int(d.area), d.severity.upper()])
        if len(rows) == 1:
            rows.append(["-", "No defects detected", "", "", "", "", "", "", ""])
        dt = Table(rows, repeatRows=1, colWidths=[8 * mm, 34 * mm, 22 * mm, 14 * mm, 14 * mm, 14 * mm, 14 * mm, 23 * mm, 22 * mm])
        st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
              ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d5dde4")),
              ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT])]
        for r, d in enumerate(ins.detections, 1):
            st += [("TEXTCOLOR", (8, r), (8, r), colors.HexColor(SEV.get(d.severity, "#333"))), ("FONTNAME", (8, r), (8, r), "Helvetica-Bold")]
        dt.setStyle(TableStyle(st))
        el.append(dt)

        el.append(Paragraph("Explainability", h2))
        el.append(Paragraph(f"<b>Explanation type:</b> {ins.xai_type}<br/>{ins.xai_explanation or 'Not available.'}", body))
        xi = _img(store, ins, "xai", 85)
        if xi:
            el += [Spacer(1, 4), xi]

        el.append(Paragraph("Summary", h2))
        sm = Table([["Total defects", "Highest severity", "Average confidence", "Quality status", "Verdict"],
                    [ins.total_defects, ins.highest_severity.upper(), f"{ins.avg_confidence:.2f}", ins.quality_status, ins.verdict]],
                   colWidths=[32 * mm] * 5)
        sm.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), LIGHT), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                                ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d5dde4")),
                                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold")]))
        el.append(sm)
        el.append(Paragraph(f"Severity method: {ins.severity_method}. Processing time: {ins.processing_ms:.0f} ms.", small))

        el.append(Paragraph("System information", h2))
        el.append(Paragraph(f"Model: {mv.name if mv else '-'}<br/>Model version: {mv.version if mv else '-'}<br/>"
                            f"Detection mode: {ins.detection_mode.upper()}<br/>Software version: {s.app_version}", body))

        def footer(c, d):
            c.saveState()
            c.setFont("Helvetica", 7.5)
            c.setFillColor(STEEL)
            c.drawString(16 * mm, 9 * mm, f"{ins.code} | {s.mode_label} | Generated by {s.app_name}")
            c.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Page {d.page}")
            c.restoreState()

        doc.build(el, onFirstPage=footer, onLaterPages=footer)
        log_event(log, "report_generated", id=ins.code)
        return buf.getvalue()
    except ReportError:
        raise
    except Exception as exc:  # noqa: BLE001
        log_event(log, "report_failed", id=ins.code, reason=type(exc).__name__)
        raise ReportError("The report could not be generated.")
