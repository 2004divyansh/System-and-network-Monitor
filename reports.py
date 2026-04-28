"""
reports.py – CSV and PDF report generation
"""

import io
import pandas as pd
from datetime import datetime


class ReportGenerator:
    # ─────────────────────────────────────────
    # CSV
    # ─────────────────────────────────────────
    def to_csv(self, df: pd.DataFrame) -> bytes:
        return df.to_csv(index=False).encode("utf-8")

    # ─────────────────────────────────────────
    # PDF  (using reportlab)
    # ─────────────────────────────────────────
    def to_pdf(self, df: pd.DataFrame, hours: int) -> bytes:
        try:
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle, Paragraph,
                Spacer, HRFlowable,
            )
        except ImportError:
            # Fallback: return a plain-text "PDF" with instructions
            txt = f"PDF generation requires reportlab.\nInstall with: pip install reportlab\n\nCSV data:\n{df.to_csv(index=False)}"
            return txt.encode()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4),
                                topMargin=1.5*cm, bottomMargin=1.5*cm,
                                leftMargin=1.5*cm, rightMargin=1.5*cm)
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            "Title2",
            parent=styles["Title"],
            fontSize=18, textColor=colors.HexColor("#1e40af"),
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "Sub",
            parent=styles["Normal"],
            fontSize=9, textColor=colors.grey,
        )
        section_style = ParagraphStyle(
            "Section",
            parent=styles["Heading2"],
            fontSize=12, textColor=colors.HexColor("#1e293b"),
            spaceBefore=14, spaceAfter=4,
        )

        elements = []

        # Title
        elements.append(Paragraph(
            "Windows System &amp; Network Activity Monitoring MIS", title_style))
        elements.append(Paragraph(
            f"Performance Report — Last {hours} hour(s) | "
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", sub_style))
        elements.append(HRFlowable(width="100%", thickness=1,
                                   color=colors.HexColor("#3b82f6"), spaceAfter=10))

        # Summary stats
        num_cols = ["cpu_pct", "ram_pct", "disk_pct", "net_upload_mb", "net_download_mb"]
        existing = [c for c in num_cols if c in df.columns]

        if existing:
            elements.append(Paragraph("Summary Statistics", section_style))
            stats = df[existing].agg(["mean", "max", "min", "std"]).round(2).T.reset_index()
            stats.columns = ["Metric", "Mean", "Max", "Min", "Std Dev"]

            label_map = {
                "cpu_pct": "CPU (%)",
                "ram_pct": "RAM (%)",
                "disk_pct": "Disk (%)",
                "net_upload_mb": "Net Upload (MB/s)",
                "net_download_mb": "Net Download (MB/s)",
            }
            stats["Metric"] = stats["Metric"].map(label_map).fillna(stats["Metric"])

            tbl_data = [list(stats.columns)] + stats.values.tolist()
            tbl = Table(tbl_data, hAlign="LEFT",
                        colWidths=[5*cm, 3*cm, 3*cm, 3*cm, 3*cm])
            tbl.setStyle(TableStyle([
                ("BACKGROUND",   (0, 0), (-1, 0),  colors.HexColor("#1e40af")),
                ("TEXTCOLOR",    (0, 0), (-1, 0),  colors.white),
                ("FONTNAME",     (0, 0), (-1, 0),  "Helvetica-Bold"),
                ("FONTSIZE",     (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.HexColor("#f8fafc"), colors.white]),
                ("GRID",         (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ALIGN",        (1, 0), (-1, -1), "CENTER"),
                ("TOPPADDING",   (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
            ]))
            elements.append(tbl)
            elements.append(Spacer(1, 0.4*cm))

        # Data table (max 200 rows to keep PDF manageable)
        elements.append(Paragraph("Detailed Log (up to 200 rows)", section_style))
        display_cols = ["timestamp"] + existing
        subset = df[display_cols].tail(200).reset_index(drop=True)

        # Rename headers
        col_labels = {
            "timestamp": "Timestamp",
            "cpu_pct": "CPU %", "ram_pct": "RAM %",
            "disk_pct": "Disk %",
            "net_upload_mb": "Net↑ MB/s",
            "net_download_mb": "Net↓ MB/s",
        }
        subset = subset.rename(columns=col_labels)

        rows  = [list(subset.columns)] + subset.values.tolist()
        widths = [4.5*cm] + [2.8*cm] * (len(subset.columns) - 1)
        data_tbl = Table(rows, hAlign="LEFT", colWidths=widths)
        data_tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, 0),  colors.HexColor("#334155")),
            ("TEXTCOLOR",    (0, 0), (-1, 0),  colors.white),
            ("FONTNAME",     (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",     (0, 0), (-1, -1), 7.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.HexColor("#f8fafc"), colors.white]),
            ("GRID",         (0, 0), (-1, -1), 0.3, colors.HexColor("#e2e8f0")),
            ("ALIGN",        (1, 0), (-1, -1), "CENTER"),
            ("TOPPADDING",   (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 3),
        ]))
        elements.append(data_tbl)

        # Footer note
        elements.append(Spacer(1, 0.5*cm))
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
        elements.append(Paragraph(
            "Divyansh Dubey | Reg: 231070001 | B.Tech T.Y. Computer Engineering | MIS Lab",
            ParagraphStyle("footer", parent=styles["Normal"],
                           fontSize=8, textColor=colors.grey, spaceBefore=4)
        ))

        doc.build(elements)
        return buffer.getvalue()
