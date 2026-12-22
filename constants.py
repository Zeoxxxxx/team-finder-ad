from enum import StrEnum

from django.conf import settings

EMAIL_MAX_LENGTH = 254
USER_NAME_MAX_LENGTH = 124
PHONE_MAX_LENGTH = 12
ABOUT_MAX_LENGTH = 256

PROJECT_NAME_MAX_LENGTH = 200
PROJECT_STATUS_MAX_LENGTH = 6
SKILL_NAME_MIN_LENGTH = 1
SKILL_NAME_MAX_LENGTH = 124

ITEMS_PER_PAGE = 12
SKILL_SUGGESTIONS_LIMIT = 10

# PostgreSQL хранит BigAutoField в знаковом 64-битном поле
BIGINT_MAX_VALUE = 2**63 - 1
BIGINT_MAX_DIGITS = len(str(BIGINT_MAX_VALUE))

AVATAR_SIZE = 256
AVATAR_FONT_RATIO = 9 / 16
AVATAR_FONT_PATH = (
    settings.BASE_DIR
    / "static"
    / "fonts"
    / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
)
AVATAR_TEXT_COLOR = "#263951"


class AvatarBackgroundColor(StrEnum):
    LIGHT_BLUE = "#CCDDF0"
    MINT = "#D1E6DA"
    LAVENDER = "#E6DDF4"
    PEACH = "#F5DCCD"
