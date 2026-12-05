from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1600
MAX_UPLOAD_BYTES = 15 * 1024 * 1024


class InvalidImage(Exception):
    pass


def process_upload(uploaded) -> tuple[bytes, int, int]:
    """Rasmni to'g'ri aylantiradi, kichraytiradi va JPEG'ga o'giradi (bazada kam joy egallashi uchun)."""
    if uploaded.size > MAX_UPLOAD_BYTES:
        raise InvalidImage('Rasm 15 MB dan katta.')
    try:
        image = Image.open(uploaded)
        image = ImageOps.exif_transpose(image)
        image = image.convert('RGB')
    except (UnidentifiedImageError, OSError):
        raise InvalidImage(f'«{uploaded.name}» rasm fayli emas.')
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    buffer = BytesIO()
    image.save(buffer, 'JPEG', quality=82, optimize=True, progressive=True)
    return buffer.getvalue(), image.width, image.height
