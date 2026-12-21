from io import BytesIO
from random import choice
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont


def generate_avatar(name):
    colors = ("#CCDDF0", "#D1E6DA", "#E6DDF4", "#F5DCCD")
    image = Image.new("RGB", (256, 256), choice(colors))
    font_path = (
        settings.BASE_DIR
        / "static"
        / "fonts"
        / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
    )
    font = ImageFont.truetype(str(font_path), size=144)
    draw = ImageDraw.Draw(image)
    letter = name.strip()[:1].upper()
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    position = ((256 - left - right) / 2, (256 - top - bottom) / 2)
    draw.text(position, letter, font=font, fill="#263951")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.png")
