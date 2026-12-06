import io
from PIL import Image


def make_image(fmt="PNG", size=(64, 48), color=(200, 30, 90)) -> bytes:
    img = Image.effect_noise(size, 80).convert("RGB") if fmt == "JPEG" else Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()
