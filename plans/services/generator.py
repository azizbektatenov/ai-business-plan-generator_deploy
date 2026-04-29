import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Tuple


CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")


def detect_language(text: str) -> str:
    """
    Very lightweight language detection:
    - if Cyrillic characters dominate -> 'ru'
    - otherwise -> 'en'
    """
    if not text:
        return "en"
    cyr = len(CYRILLIC_RE.findall(text))
    latin_or_other = max(1, len(re.findall(r"[A-Za-z]", text)))
    return "ru" if cyr >= max(3, int(latin_or_other * 0.2)) else "en"


def _titlecase_ru(s: str) -> str:
    s = s.strip()
    if not s:
        return s
    return s[0].upper() + s[1:]


def generate_business_name(idea: str, industry: str = "", language: str = "en") -> str:
    if language == "ru":
        words = [w for w in re.split(r"\s+", idea.strip()) if w]
        words = [re.sub(r"[^А-Яа-яЁёA-Za-z0-9_-]", "", w) for w in words if w]
        base = " ".join(words[:3]).strip()
        if not base:
            base = "Бизнес-проект"
        return _titlecase_ru(base)

    normalized = re.sub(r"[\n\r]+", " ", idea).strip()
    tokens = [t for t in re.split(r"\s+", normalized) if t]
    cleaned = [re.sub(r"[^A-Za-z0-9_-]", "", t) for t in tokens if t]
    base = " ".join(cleaned[:3]).strip()
    if not base:
        base = "Business Project"
    return base[:1].upper() + base[1:]


def _round_money(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    d = Decimal(str(value))
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _as_decimal(value: Any, default: Decimal) -> Decimal:
    d = _round_money(value)
    return d if d is not None else default


def generate_financials(
    language: str,
    startup_budget: Any,
    expected_monthly_expenses: Any,
    plan_type: str,
    expected_revenue_assumptions: str,
    currency: str = "USD",
) -> Tuple[Dict[str, Any], Decimal]:
    currency = (currency or "USD").upper()

    monthly_expenses = _as_decimal(expected_monthly_expenses, Decimal("5000"))
    startup_budget_d = _as_decimal(startup_budget, monthly_expenses * Decimal("6"))

    plan_multipliers = {
        "universal": Decimal("1.8"),
        "startup": Decimal("2.0"),
        "coffee_shop": Decimal("1.6"),
        "ecommerce": Decimal("1.9"),
        "saas": Decimal("2.5"),
        "service_business": Decimal("1.7"),
    }
    multiplier = plan_multipliers.get(plan_type, Decimal("1.8"))

    extracted = None
    m = re.search(r"(\d[\d\s.,]{1,12})", expected_revenue_assumptions or "")
    if m:
        raw = m.group(1).replace(" ", "").replace(",", ".")
        try:
            extracted = Decimal(raw)
        except Exception:
            extracted = None

    if extracted and extracted > 0:
        estimated_monthly_revenue = (extracted * Decimal("1.05")).quantize(Decimal("0.01"))
    else:
        estimated_monthly_revenue = (monthly_expenses * multiplier).quantize(Decimal("0.01"))

    estimated_annual_revenue = (estimated_monthly_revenue * Decimal("12")).quantize(Decimal("0.01"))

    gross_margin_by_type = {
        "universal": Decimal("55"),
        "startup": Decimal("52"),
        "coffee_shop": Decimal("45"),
        "ecommerce": Decimal("40"),
        "saas": Decimal("75"),
        "service_business": Decimal("60"),
    }
    gross_margin_percent = gross_margin_by_type.get(plan_type, Decimal("55"))
    gross_margin_fraction = (gross_margin_percent / Decimal("100")).quantize(Decimal("0.0001"))

    if monthly_expenses > 0:
        runway_months = (startup_budget_d / monthly_expenses).quantize(Decimal("0.01"))
    else:
        runway_months = Decimal("0.00")

    if gross_margin_fraction > 0:
        break_even_monthly_revenue = (monthly_expenses / gross_margin_fraction).quantize(Decimal("0.01"))
    else:
        break_even_monthly_revenue = Decimal("0.00")

    assumptions = {
        "monthly_expenses_used": str(monthly_expenses),
        "startup_budget_used": str(startup_budget_d),
        "revenue_multiplier_used": str(multiplier),
        "revenue_assumptions_text": (expected_revenue_assumptions or "").strip()[:300],
        "gross_margin_percent": str(gross_margin_percent),
        "break_even_monthly_revenue": str(break_even_monthly_revenue),
        "currency_used": currency,
    }

    financials = {
        "currency": currency,
        "startup_budget": startup_budget_d,
        "expected_monthly_expenses": monthly_expenses,
        "estimated_monthly_revenue": estimated_monthly_revenue,
        "estimated_annual_revenue": estimated_annual_revenue,
        "gross_margin_percent": gross_margin_percent,
        "runway_months": runway_months,
        "break_even_monthly_revenue": break_even_monthly_revenue,
        "assumptions": assumptions,
    }

    return financials, break_even_monthly_revenue


def generate_business_plan_sections(
    language: str,
    input_data: Dict[str, Any],
    business_name: str,
    financials: Dict[str, Any],
) -> Dict[str, str]:
    industry = (input_data.get("industry") or "").strip()
    target_audience = (input_data.get("target_audience") or "").strip()
    idea = (input_data.get("business_idea") or "").strip()
    country = (input_data.get("country") or "").strip()
    city = (input_data.get("city") or "").strip()
    plan_type = input_data.get("plan_type") or "universal"
    currency = financials.get("currency", "USD")

    monthly_expenses = financials.get("expected_monthly_expenses")
    monthly_revenue = financials.get("estimated_monthly_revenue")
    gross_margin_percent = financials.get("gross_margin_percent")
    runway_months = financials.get("runway_months")
    startup_budget = financials.get("startup_budget")

    if language == "ru":
        exec_summary = (
            f"{business_name} — проект, направленный на решение проблемы: {idea[:180]}...\n\n"
            "Цель плана — обозначить рынок, продукт, стратегию привлечения клиентов, операционный подход и "
            "финансовые ориентиры.\n\n"
            f"Ключевые метрики: выручка ~{monthly_revenue} {currency} в месяц, "
            f"расходы ~{monthly_expenses} {currency} в месяц, "
            f"валовая маржа ~{gross_margin_percent}%, ориентировочная «зона выживания» ~{runway_months} месяцев."
        )
        market_analysis = (
            f"Рынок: {industry or 'выбранная отрасль'}.\n"
            f"Целевой сегмент: {target_audience or 'ранняя аудитория и первые клиенты'}.\n"
            f"География: {country or 'выбранная страна'}, {city or 'город'}.\n\n"
            "Спрос будет оцениваться через анализ конкурентов, изучение отзывов и быстрые тесты "
            "(лендинг, предварительные заявки, опросы)."
        )
        product_desc = (
            "Описание продукта/услуги:\n"
            f"- Концепция: {input_data.get('product_service_description') or idea[:220]}...\n"
            "- Отличие: фокус на конкретной боли клиента и понятной ценности.\n"
            "- Каналы доставки: онлайн-обслуживание и/или локальная выдача в зависимости от модели.\n\n"
            f"Модель: {input_data.get('business_model') or 'подписка/разовые продажи/пакеты услуг (в MVP уточняется)'}."
        )
        marketing_strategy = (
            "Маркетинг:\n"
            "- Позиционирование и месседж для выбранного сегмента.\n"
            "- Каналы: контент, партнёрства, платные кампании на минимальном бюджете, реферальная программа.\n"
            "- Воронка: лид → пробный шаг/демо → конверсия в платящего клиента.\n\n"
            f"Для типа плана «{plan_type.replace('_', ' ')}» приоритет — быстрые первые продажи и подтверждение unit economics."
        )
        operations_plan = (
            "Операции:\n"
            "- Этап 1 (2–4 недели): валидация гипотез, упаковка оффера, настройка процессов.\n"
            "- Этап 2 (1–2 месяца): производство/доставка, измерение качества и повторных продаж.\n"
            "- Команда: минимальная структура (основатель + 1–2 ключевых роли по необходимости).\n\n"
            "Метрики: время цикла выполнения, удовлетворённость клиентов, стоимость привлечения (CAC) и удержание."
        )
        financial_plan = (
            "Финансовый план:\n"
            f"- Стартовый бюджет: {startup_budget} {currency}.\n"
            f"- Расходы в месяц: {monthly_expenses} {currency}.\n"
            f"- Ожидаемая выручка в месяц: {monthly_revenue} {currency}.\n"
            f"- Валовая маржа: ~{gross_margin_percent}%.\n"
            f"- Выживаемость при текущем burn rate: ~{runway_months} месяцев.\n\n"
            "Дальнейшие шаги: уточнить средний чек, частоту покупок/конверсии и фактическую себестоимость."
        )
        risk_analysis = (
            "Риски и меры:\n"
            "- Риск: медленная валидация спроса. Мера: A/B тесты офферов и короткие эксперименты.\n"
            "- Риск: несоответствие юнит-экономики. Мера: контроль CAC, LTV и маржинальности.\n"
            "- Риск: операционные сбои. Мера: стандартизация процессов и SLA для подрядчиков.\n\n"
            "План реагирования включает еженедельный обзор метрик и корректировку гипотез."
        )
        conclusion = (
            "Заключение:\n"
            "Если подтверждение спроса проходит успешно, следующий шаг — масштабирование по каналам с лучшим ROI и "
            "переход к устойчивой модели выручки. Системное измерение метрик позволит удерживать финансовый риск под контролем."
        )
    else:
        exec_summary = (
            f"{business_name} is a project designed to solve: {idea[:180]}...\n\n"
            "This plan outlines the market, product/service, go-to-market strategy, operations, and baseline financial model.\n\n"
            f"Key metrics: revenue ~{monthly_revenue} {currency} per month, "
            f"expenses ~{monthly_expenses} {currency} per month, "
            f"gross margin ~{gross_margin_percent}%, runway ~{runway_months} months."
        )
        market_analysis = (
            f"Market: {industry or 'the selected industry'}.\n"
            f"Target audience: {target_audience or 'early adopters and first customers'}.\n"
            f"Location: {country or 'country'}, {city or 'city'}.\n\n"
            "Demand will be validated through competitor research, customer discovery, "
            "and quick tests such as landing pages and pre-orders."
        )
        product_desc = (
            "Product/Service Description:\n"
            f"- Concept: {input_data.get('product_service_description') or idea[:220]}...\n"
            "- Differentiation: focus on a specific pain point and clear customer value.\n"
            "- Delivery: online service and/or local fulfillment depending on the model.\n\n"
            f"Business model: {input_data.get('business_model') or 'subscription/one-time sales/service packages (to refine in MVP)'}."
        )
        marketing_strategy = (
            "Marketing Strategy:\n"
            "- Messaging tailored to the chosen segment.\n"
            "- Channels: content, partnerships, small-budget paid campaigns, and referrals.\n"
            "- Funnel: lead → trial/demo → conversion.\n\n"
            f"For the '{plan_type.replace('_', ' ')}' template, the priority is fast first sales and validating unit economics."
        )
        operations_plan = (
            "Operations Plan:\n"
            "- Phase 1 (2–4 weeks): validate assumptions, package the offer, set up processes.\n"
            "- Phase 2 (1–2 months): delivery/production, measure quality, improve retention.\n"
            "- Team: lean setup (founder + 1–2 key roles as needed).\n\n"
            "Core metrics: cycle time, customer satisfaction, CAC, and retention."
        )
        financial_plan = (
            "Financial Plan:\n"
            f"- Starting budget: {startup_budget} {currency}.\n"
            f"- Monthly expenses: {monthly_expenses} {currency}.\n"
            f"- Expected monthly revenue: {monthly_revenue} {currency}.\n"
            f"- Gross margin: ~{gross_margin_percent}%.\n"
            f"- Runway based on current burn: ~{runway_months} months.\n\n"
            "Next steps: refine average deal size, conversion rates, and actual cost structure."
        )
        risk_analysis = (
            "Risk Analysis:\n"
            "- Demand validation risk. Mitigation: rapid experiments, A/B tests, shorter feedback loops.\n"
            "- Unit economics mismatch. Mitigation: monitor CAC, LTV, and margins.\n"
            "- Operational risk. Mitigation: standardize processes and define clear responsibilities.\n\n"
            "The response plan includes weekly metric reviews and hypothesis adjustments."
        )
        conclusion = (
            "Conclusion:\n"
            "If demand signals are strong, the next step is scaling the channels with the best ROI and "
            "moving toward a repeatable revenue engine. Measurement discipline reduces financial risk over time."
        )

    return {
        "executive_summary": exec_summary,
        "market_analysis": market_analysis,
        "product_service_description": product_desc,
        "marketing_strategy": marketing_strategy,
        "operations_plan": operations_plan,
        "financial_plan": financial_plan,
        "risk_analysis": risk_analysis,
        "conclusion": conclusion,
    }