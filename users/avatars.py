from io import BytesIO
from random import choice
from uuid import uuid4

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from constants import (
    AVATAR_FONT_PATH,
    AVATAR_FONT_RATIO,
    AVATAR_SIZE,
    AVATAR_TEXT_COLOR,
    AvatarBackgroundColor,
)


def generate_avatar(name):
    background = choice(tuple(AvatarBackgroundColor))
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), background.value)
    draw = ImageDraw.Draw(image)
    letter = name.strip().upper()[:1]
    font_size = max(1, round(AVATAR_SIZE * AVATAR_FONT_RATIO))
    font = ImageFont.truetype(str(AVATAR_FONT_PATH), size=font_size)
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    position = (
        (image.width - left - right) / 2,
        (image.height - top - bottom) / 2,
    )
    draw.text(position, letter, font=font, fill=AVATAR_TEXT_COLOR)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.png")
