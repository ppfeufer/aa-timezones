"""
Template tags and filters for Alliance Auth Timezones
"""

# Third Party
from sri.templatetags import sri

# Django
from django.conf import settings
from django.forms.utils import flatatt
from django.template.defaulttags import register


@register.simple_tag
def timezones_sri(path: str) -> str:
    """
    Template tag :: get SRI attributes for a static file
    example: <script src="{% static 'js/app.js' %}" {% timezones_sri 'js/app.js' %}></script>

    :param path:
    :return:
    """

    if hasattr(sri, "sri_attrs"):
        return sri.sri_attrs(path)

    # AA 5 uses django-sri < 1, which provides the hash separately.
    if not getattr(settings, "USE_SRI", not settings.DEBUG):
        return ""

    return flatatt(
        {"integrity": sri.sri_integrity_static(path), "crossorigin": "anonymous"}
    )
