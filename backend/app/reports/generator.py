"""
Real PDF (ReportLab) and Excel (OpenPyXL) Report Generator for TITAN AI.
Generates print-friendly reports with TITAN AI branding, timestamps, metrics,
model versions, and explicit limitations.
"""

from datetime import datetime, timezone
from io import BytesIO
from typing import Dict, Any, List
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment


def generate_pdf_report(
    report_type: str,
    title: str,
    summary_lines: List[str],
    table_headers: List[str],
    table_rows: List[List[Any]],
    model_info: str = "TITAN-ML v1.0.0",
    limitations: str = "Predictions are statistical estimates from historical/synthetic training data and require human engineering verification.",
) -> BytesIO:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitanTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#111827"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "TitanSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "TitanH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#991B1B"),
        spaceBefore=10,
        spaceAfter=6,
    )

    elements = [
        Paragraph(f"TITAN AI — {title}", title_style),
        Paragraph(
            f"Report Type: {report_type} | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Model: {model_info}",
            sub_style,
        ),
        Paragraph("Executive Summary", h2_style),
    ]

    for line in summary_lines:
        elements.append(Paragraph(f"• {line}", styles["Normal"]))
        elements.append(Spacer(1, 4))

    if table_headers and table_rows:
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Detailed Data Breakdown", h2_style))
        data = [table_headers] + [[str(cell) for cell in row] for row in table_rows[:60]]
        col_count = len(table_headers)
        col_width = (A4[0] - 72) / max(1, col_count)
        tbl = Table(data, colWidths=[col_width] * col_count, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(tbl)

    elements.append(Spacer(1, 14))
    elements.append(Paragraph("Model Limitations & Governance", h2_style))
    elements.append(Paragraph(limitations, sub_style))

    doc.build(elements)
    buf.seek(0)
    return buf


def generate_excel_report(
    report_type: str,
    title: str,
    summary_lines: List[str],
    table_headers: List[str],
    table_rows: List[List[Any]],
    model_info: str = "TITAN-ML v1.0.0",
) -> BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "TITAN AI Report"

    ws["A1"] = f"TITAN AI — {title}"
    ws["A1"].font = Font(size=14, bold=True, color="111827")
    ws["A2"] = f"Type: {report_type} | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | Model: {model_info}"
    ws["A2"].font = Font(size=10, italic=True, color="4B5563")

    row_idx = 4
    for line in summary_lines:
        ws.cell(row=row_idx, column=1, value=f"• {line}")
        row_idx += 1

    row_idx += 1
    if table_headers:
        header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        for c_idx, h in enumerate(table_headers, start=1):
            cell = ws.cell(row=row_idx, column=c_idx, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
        row_idx += 1

        for row in table_rows:
            for c_idx, val in enumerate(row, start=1):
                ws.cell(row=row_idx, column=c_idx, value=val)
            row_idx += 1

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(42, max(12, max_len + 3))

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
