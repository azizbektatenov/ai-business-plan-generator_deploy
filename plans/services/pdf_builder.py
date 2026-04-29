from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _draw_wrapped_text(c: canvas.Canvas, text: str, x: int, y: int, max_width: int, line_height: int = 14) -> int:
    words = (text or "").split()
    line = ""
    for word in words:
        test = f"{line} {word}".strip()
        if c.stringWidth(test, "Helvetica", 10) <= max_width:
            line = test
        else:
            c.drawString(x, y, line)
            y -= line_height
            line = word
    if line:
        c.drawString(x, y, line)
        y -= line_height
    return y


def build_basic_business_plan_pdf(project, version, business_plan, financial_model) -> bytes:
    """
    Pure-Python PDF fallback (no native GTK dependencies).
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 40
    y = height - margin

    c.setFont("Helvetica-Bold", 14)
    c.drawString(margin, y, f"Business Plan: {project.title}")
    y -= 24
    c.setFont("Helvetica", 10)
    c.drawString(margin, y, f"Version: {version.version_number}   Language: {version.language.upper()}")
    y -= 20

    sections = [
        ("Executive Summary", business_plan.executive_summary),
        ("Market Analysis", business_plan.market_analysis),
        ("Product/Service Description", business_plan.product_service_description),
        ("Marketing Strategy", business_plan.marketing_strategy),
        ("Operations Plan", business_plan.operations_plan),
        ("Financial Plan", business_plan.financial_plan),
        ("Risk Analysis", business_plan.risk_analysis),
        ("Conclusion", business_plan.conclusion),
    ]

    for title, content in sections:
        if y < 100:
            c.showPage()
            y = height - margin
        c.setFont("Helvetica-Bold", 12)
        c.drawString(margin, y, title)
        y -= 16
        c.setFont("Helvetica", 10)
        y = _draw_wrapped_text(c, content or "", margin, y, int(width - (margin * 2)))
        y -= 8

    if financial_model:
        if y < 140:
            c.showPage()
            y = height - margin
        c.setFont("Helvetica-Bold", 12)
        c.drawString(margin, y, "Financial Summary")
        y -= 16
        c.setFont("Helvetica", 10)
        lines = [
            f"Startup Budget: {financial_model.startup_budget}",
            f"Monthly Expenses: {financial_model.expected_monthly_expenses}",
            f"Expected Monthly Revenue: {financial_model.estimated_monthly_revenue}",
            f"Gross Margin: {financial_model.gross_margin_percent}%",
            f"Runway (months): {financial_model.runway_months}",
        ]
        for line in lines:
            c.drawString(margin, y, line)
            y -= 14

    c.save()
    return buffer.getvalue()
