from django.utils import translation


def ui_language(request):
    """
    Exposes `ui_lang` as ``en`` or ``ru`` for templates that still branch on it.
    Aligns with the active Django translation language (LocaleMiddleware).
    """
    code = translation.get_language() or "en"
    lang = "ru" if code.startswith("ru") else "en"
    return {"ui_lang": lang}
