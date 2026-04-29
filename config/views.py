from django.conf import settings
from django.http import HttpRequest, HttpResponseRedirect
from django.urls import reverse
from django.utils.translation import check_for_language


def set_ui_language(request: HttpRequest) -> HttpResponseRedirect:
    """
    Session `ui_lang` (legacy) + Django language cookie for LocaleMiddleware / {% trans %}.
    """
    lang = (request.GET.get("lang") or "").lower().strip()
    if lang not in ("ru", "en"):
        lang = "en"

    if not check_for_language(lang):
        lang = "en"

    request.session["ui_lang"] = lang
    next_url = request.GET.get("next") or request.META.get("HTTP_REFERER") or reverse("landing")
    response = HttpResponseRedirect(next_url)
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        lang,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=settings.LANGUAGE_COOKIE_SECURE,
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response
