"""
Maintenance Document Intelligence:
Extracts structured maintenance fields from TXT, PDF (PyMuPDF), and Excel files
using deterministic rule-based parsing with extraction confidence & source excerpts.
"""

import re
from typing import Dict, Any
from pathlib import Path
import fitz  # PyMuPDF
import openpyxl


def extract_text_from_file(file_path: Path, file_type: str) -> str:
    ext = file_type.lower().lstrip(".")
    if ext in ("txt", "log", "md"):
        return file_path.read_text(encoding="utf-8", errors="ignore")
    if ext == "pdf":
        doc = fitz.open(str(file_path))
        pages = [page.get_text("text") for page in doc]
        doc.close()
        return "\n".join(pages)
    if ext in ("xlsx", "xls"):
        wb = openpyxl.load_workbook(str(file_path), data_only=True)
        lines = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            for row in ws.iter_rows(values_only=True):
                vals = [str(v) for v in row if v is not None]
                if vals:
                    lines.append(" | ".join(vals))
        return "\n".join(lines)
    return file_path.read_text(encoding="utf-8", errors="ignore")


def parse_maintenance_fields(text: str) -> Dict[str, Any]:
    fields: Dict[str, Any] = {
        "machine_id": None,
        "maintenance_date": None,
        "reported_symptoms": None,
        "component_involved": None,
        "failure_category": None,
        "maintenance_action": None,
        "downtime_duration_hours": None,
        "replacement_cost_inr": None,
        "technician_remarks": None,
    }
    matched = 0

    m_id = re.search(r"\b(M-\d{3,4}|CNC-\d+|PMP-\d+|CMP-\d+|MTR-\d+)\b", text, re.IGNORECASE)
    if m_id:
        fields["machine_id"] = m_id.group(1).upper()
        matched += 1

    m_date = re.search(r"\b(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b", text)
    if m_date:
        fields["maintenance_date"] = m_date.group(1)
        matched += 1

    m_sym = re.search(r"(?:symptom|issue|problem|fault|observed)[:\-]\s*(.+)", text, re.IGNORECASE)
    if m_sym:
        fields["reported_symptoms"] = m_sym.group(1).strip()[:200]
        matched += 1

    m_comp = re.search(r"(?:component|part|assembly|bearing|spindle|motor|seal|tool)[:\-]?\s*([A-Za-z0-9 \-_/]{3,60})", text, re.IGNORECASE)
    if m_comp:
        fields["component_involved"] = m_comp.group(1).strip()
        matched += 1

    for cat in ["Tool Wear", "Heat Dissipation", "Power Failure", "Overstrain", "Bearing", "Vibration", "Lubrication"]:
        if cat.lower() in text.lower():
            fields["failure_category"] = cat
            matched += 1
            break

    m_act = re.search(r"(?:action|repair|replaced|maintenance action|resolution)[:\-]\s*(.+)", text, re.IGNORECASE)
    if m_act:
        fields["maintenance_action"] = m_act.group(1).strip()[:200]
        matched += 1

    m_dt = re.search(r"(\d+(?:\.\d+)?)\s*(?:hours|hrs|hr|h)\b", text, re.IGNORECASE)
    if m_dt:
        fields["downtime_duration_hours"] = float(m_dt.group(1))
        matched += 1

    m_cost = re.search(r"(?:INR|Rs\.?|₹)\s*([0-9,]+(?:\.\d+)?)", text, re.IGNORECASE)
    if m_cost:
        fields["replacement_cost_inr"] = float(m_cost.group(1).replace(",", ""))
        matched += 1

    m_rem = re.search(r"(?:remarks|notes|technician)[:\-]\s*(.+)", text, re.IGNORECASE)
    if m_rem:
        fields["technician_remarks"] = m_rem.group(1).strip()[:250]
        matched += 1

    confidence = round(min(0.98, 0.2 + (matched / len(fields)) * 0.78), 2)
    return {
        "extracted_fields": fields,
        "extraction_confidence": confidence,
        "raw_excerpt": text[:1200],
    }
