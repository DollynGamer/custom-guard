from PIL import Image

image = Image.open("UCG_icon.png").convert("RGBA")

sizes = [
    16, 24, 32, 48, 64, 128, 256
]

image.save(
    "ucg_icon.ico",
    format="ICO",
    sizes=[(size, size) for size in sizes]
)