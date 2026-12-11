"""Crea icono.ico (varios tamaños) a partir de logo.png. Lo usa crear_exe.bat."""
from pathlib import Path
from PIL import Image

carpeta = Path(__file__).resolve().parent
logo = Image.open(carpeta / "logo.png").convert("RGBA")
lado = max(logo.size)
lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
lienzo.paste(logo, ((lado - logo.width) // 2, (lado - logo.height) // 2), logo)
lienzo.save(
    carpeta / "icono.ico",
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
print("icono.ico creado")
