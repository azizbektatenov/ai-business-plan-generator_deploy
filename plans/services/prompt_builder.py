from typing import Any


def _fmt_value(value: Any) -> str:
    if value is None:
        return "Not provided"
    text = str(value).strip()
    return text if text else "Not provided"


def build_business_plan_prompt(project_input: dict[str, Any], language: str) -> str:
    """
    Build a single structured prompt from all collected business inputs.
    """
    output_language = "Russian" if language == "ru" else "English"

    lines = [
        "Use the following business input data to produce a complete business plan.",
        "",
        "Business Input Data:",
        f"- Business name: {_fmt_value(project_input.get('business_name'))}",
        f"- Business idea: {_fmt_value(project_input.get('business_idea'))}",
        f"- Industry: {_fmt_value(project_input.get('industry'))}",
        f"- Target audience: {_fmt_value(project_input.get('target_audience'))}",
        f"- Country: {_fmt_value(project_input.get('country'))}",
        f"- City: {_fmt_value(project_input.get('city'))}",
        f"- Currency: {_fmt_value(project_input.get('currency'))}",
        f"- Startup budget: {_fmt_value(project_input.get('startup_budget'))}",
        f"- Business model: {_fmt_value(project_input.get('business_model'))}",
        f"- Product/service description: {_fmt_value(project_input.get('product_service_description'))}",
        f"- Expected monthly expenses: {_fmt_value(project_input.get('expected_monthly_expenses'))}",
        f"- Expected revenue assumptions: {_fmt_value(project_input.get('expected_revenue_assumptions'))}",
        f"- Notes: {_fmt_value(project_input.get('notes'))}",
        f"- Plan type/template: {_fmt_value(project_input.get('plan_type'))}",

        "",
        "Requirements:",
        f"1) Write the output strictly in {output_language}.",
        "2) Keep professional and readable language.",
        "3) Avoid markdown symbols like ### and avoid excessive bullet lists.",
        "4) If exact financial numbers are missing, provide realistic baseline assumptions.",
        "5) Include all sections below in order:",
        "   Executive Summary",
        "   Market Analysis",
        "   Product or Service Description",
        "   Marketing Strategy",
        "   Operations Plan",
        "   Financial Plan",
        "   Risk Analysis",
        "   Conclusion",
        "",
        "ВАЖНО! В самом конце ответа обязательно добавь валидный JSON объект "
        "со всеми секциями бизнес-плана в следующем формате:",
        "",
        "{",
        '  "executive_summary": "полный текст краткого резюме...",',
        '  "market_analysis": "полный текст анализа рынка...",',
        '  "product_service_description": "полный текст описания продукта или услуги...",',
        '  "marketing_strategy": "полный текст маркетинговой стратегии...",',
        '  "operations_plan": "полный текст операционного плана...",',
        '  "financial_plan": "полный текст финансового плана...",',
        '  "risk_analysis": "полный текст анализа рисков...",',
        '  "conclusion": "полный текст заключения..."',
        "}",
        "",
        "Не добавляй ничего после закрывающей фигурной скобки JSON.",
        "JSON должен быть корректным и содержать все 8 секций.",
    ]

    return "\n".join(lines)