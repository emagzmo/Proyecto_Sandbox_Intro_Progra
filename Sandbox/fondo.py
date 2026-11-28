"""fondo.py 
Fondo de cielo para el mapa usando Pillow (PIL).
 - carga la imagen una sola vez,
 - la recorta (sin deformarla) y la escala al tamaño del lienzo,
 - compone cada cuadro: fondo + celdas del mundo (el aire es transparente).
Si Pillow o la imagen no están disponibles, la interfaz usa su dibujo de siempre.
"""
import os
from constantes import AIRE, FUEGO

try:
    from PIL import Image
    HAY_PIL = True
except ImportError:
    HAY_PIL = False

CARPETA = os.path.dirname(os.path.abspath(__file__))
NOMBRES_FONDO = (os.path.join("assets", "fondo_cielo.png"), "fondo_cielo.png",
                 os.path.join("assets", "Cielo_pixelado_con_nubes_flotantes.png"),
                 "Cielo_pixelado_con_nubes_flotantes.png")
TRANSPARENTE = (0, 0, 0, 0)


def _remuestreo(nombre):
    return getattr(getattr(Image, "Resampling", Image), nombre)


def cargar_fondo():
    """Imagen de fondo (RGBA) o None si no hay Pillow o no se encuentra el archivo."""
    if not HAY_PIL:
        return None
    for nombre in NOMBRES_FONDO:
        ruta = os.path.join(CARPETA, nombre)
        if os.path.exists(ruta):
            try:
                return Image.open(ruta).convert("RGBA")
            except Exception:
                return None
    return None


def ajustar_fondo(imagen, lado):
    """Recorta un cuadrado centrado (el mundo es cuadrado) y lo escala a lado x lado."""
    w, h = imagen.size
    s = min(w, h)
    izq, arr = (w - s) // 2, (h - s) // 2
    cuadrado = imagen.crop((izq, arr, izq + s, arr + s))
    metodo = _remuestreo("LANCZOS" if lado < s else "NEAREST")
    return cuadrado.resize((lado, lado), metodo)


def tabla_rgba(paleta):
    """{código: [rgba, rgba, rgba]} a partir de la PALETA de colores.py (hex)."""
    def rgba(h):
        return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)
    return {cod: [rgba(h) for h in tonos] for cod, tonos in paleta.items()}


def componer(matriz, n, tick, tabla, fondo):
    """Cuadro final: el fondo ya ajustado con las celdas del mundo encima."""
    puntos = []
    for f in range(n):
        fila = matriz[f]
        for c in range(n):
            cod = fila[c]
            if cod == AIRE:
                puntos.append(TRANSPARENTE)
            else:
                puntos.append(tabla[cod][(f * 31 + c * 17 + (tick if cod == FUEGO else 0)) % 3])
    capa = Image.new("RGBA", (n, n))
    capa.putdata(puntos)
    capa = capa.resize(fondo.size, _remuestreo("NEAREST"))
    return Image.alpha_composite(fondo, capa)


def a_tk(imagen, previa=None):
    """PIL -> PhotoImage de Tk. Reutiliza la anterior si el tamaño coincide."""
    from PIL import ImageTk
    if previa is not None and previa.width() == imagen.width and previa.height() == imagen.height:
        previa.paste(imagen)
        return previa
    return ImageTk.PhotoImage(imagen)