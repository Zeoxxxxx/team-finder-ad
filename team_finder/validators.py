from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


def validate_github_url(value):
    try:
        parts = urlsplit(value)
        valid = (
            parts.scheme in {"http", "https"}
            and parts.hostname in {"github.com", "www.github.com"}
            and parts.username is None
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValidationError("Укажите ссылку на github.com.")
