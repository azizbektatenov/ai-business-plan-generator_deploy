import json
import re
from typing import Dict

SECTION_KEYS = {
    "executive_summary": [
        "executive summary", "краткое резюме", "резюме", "обзор проекта",
        "summary", "введение", "краткий обзор"
    ],
    "market_analysis": [
        "market analysis", "анализ рынка", "рыночный анализ", "анализ отрасли"
    ],
    "product_service_description": [
        "product or service description", "product/service description",
        "описание продукта или услуги", "описание продукта/услуги",
        "продукт и услуга", "что мы предлагаем"
    ],
    "marketing_strategy": [
        "marketing strategy", "маркетинговая стратегия", "стратегия маркетинга",
        "план маркетинга"
    ],
    "operations_plan": [
        "operations plan", "операционный план", "план операций",
        "как мы будем работать"
    ],
    "financial_plan": [
        "financial plan", "финансовый план", "финансы", "бюджет",
        "финансовая модель"
    ],
    "risk_analysis": [
        "risk analysis", "анализ рисков", "риски и ограничения"
    ],
    "conclusion": [
        "conclusion", "заключение", "выводы", "итог", "рекомендации"
    ],
}


def parse_business_plan_response(full_text: str) -> Dict[str, str]:
    """
    Гибридный парсер бизнес-плана.
    Сначала пытается извлечь структурированный JSON от ИИ.
    Если не получается — использует улучшенный rule-based парсер.
    """
    if not full_text or not full_text.strip():
        return {}

    text = full_text.strip()

    # === ШАГ 1: Попытка извлечь JSON ===
    parsed = extract_json_from_text(text)
    if parsed and len(parsed) >= 4:  # минимум 4 ключевые секции
        return parsed

    # === ШАГ 2: Fallback — улучшенный парсер ===
    return advanced_split_sections(text)


def extract_json_from_text(text: str) -> Dict[str, str]:
    """Извлекает и парсит JSON из текста ответа ИИ"""
    # Ищем последний большой блок в фигурных скобках
    json_matches = re.findall(r'\{[\s\S]*?\}', text)

    if not json_matches:
        return {}

    # Берём последний матч (обычно в конце ответа)
    json_str = json_matches[-1]

    try:
        data = json.loads(json_str)
        if isinstance(data, dict):
            # Очищаем и нормализуем значения
            return {
                key.strip(): str(value).strip()
                for key, value in data.items()
                if isinstance(value, (str, int, float)) and str(value).strip()
            }
    except (json.JSONDecodeError, TypeError):
        pass

    return {}


def advanced_split_sections(text: str) -> Dict[str, str]:
    """
    Улучшенный парсер секций с поддержкой:
    - Markdown заголовков (#, ##, ###)
    - Нумерованных заголовков (1., 2., 1.1)
    - Разных языков и вариаций
    - Заголовков с двоеточием
    """
    lines = text.splitlines()
    sections: Dict[str, str] = {}
    current_section = None
    current_content = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            if current_content:
                current_content.append("")
            continue

        # Проверяем, является ли строка заголовком секции
        detected_key = detect_section_header(line_stripped)

        if detected_key:
            # Сохраняем предыдущую секцию
            if current_section and current_content:
                sections[current_section] = "\n".join(current_content).strip()

            current_section = detected_key
            current_content = []

            # Добавляем остаток строки после заголовка (если есть текст после :)
            colon_pos = line_stripped.find(':')
            if colon_pos != -1 and colon_pos < len(line_stripped) - 1:
                remaining = line_stripped[colon_pos + 1:].strip()
                if remaining:
                    current_content.append(remaining)
        else:
            if current_section:
                current_content.append(line)

    # Сохраняем последнюю секцию
    if current_section and current_content:
        sections[current_section] = "\n".join(current_content).strip()

    # Если ничего не распарсилось — весь текст в executive_summary
    if not sections:
        sections["executive_summary"] = text.strip()

    return sections


def detect_section_header(line: str) -> str | None:
    """Определяет, к какой секции относится заголовок"""
    line_lower = line.lower().strip()

    # Убираем markdown и номера
    clean_line = re.sub(r'^#+\s*', '', line_lower)  # убираем # ##
    clean_line = re.sub(r'^\d+\.?\s*', '', clean_line)  # убираем 1. 2. 1.1
    clean_line = re.sub(r'^[\-\*]\s*', '', clean_line)  # убираем - *
    clean_line = clean_line.strip('.:-— ')

    for key, headings in SECTION_KEYS.items():
        for heading in headings:
            if heading in clean_line or clean_line.startswith(heading):
                return key

    return None