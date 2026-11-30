"""elementos.py 
Reglas físicas de arena, agua, semilla y fuego. Cada función recibe el Mundo y la
posición (fila, col) de UNA celda. Fila 0 = arriba; "caer" = aumentar la fila.

- Arena y semilla solo se mueven hacia celdas de AIRE.
- Semilla: sobre pasto se convierte en planta; en otro lugar desaparece a los 3 s.
- Agua: cae, resbala en diagonal y fluye hacia los lados por celdas de aire o por
  plantas en su tamaño máximo. Cae a través del cuerpo de un animal. Al tocar tierra
  la convierte en pasto y se evapora.
- Agua y fuego se anulan al tocarse: desaparecen los dos.
- Fuego: una chispa de una celda que cae como el agua. Una vez en el suelo espera
  SEGUNDOS_CHISPA; si tiene material inflamable al lado lo enciende, si no se apaga.
  Cada bloque inflamable arde SEGUNDOS_QUEMAR (3 s) y al terminar enciende a sus vecinos:
  el fuego avanza un bloque cada 3 segundos, no todo de golpe.
Piedra, tierra y pasto son fijos: no tienen regla.
"""
import random
from constantes import *

ALCANCE_AGUA = 2     # celdas laterales que recorre el agua por paso

VECINOS_4 = ((-1, 0), (1, 0), (0, -1), (0, 1))
VECINOS_8 = VECINOS_4 + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _lados():
    d = [-1, 1]
    random.shuffle(d)
    return d


def _caer_diagonal(m, f, c, libre=None):
    """Baja en diagonal sin 'cortar esquinas' de bloques sólidos.
    `libre` decide qué celdas se pueden ocupar (por defecto, solo aire)."""
    libre = libre or m.es_aire
    for d in _lados():
        if m.es_aire(f + 1, c + d) and m.es_aire(f, c + d):
            m.mover(f, c, f + 1, c + d)
            return True
    return False


def _sobre_animal(m, f, c):
    """True si este grano (o la columna de arena que lo sostiene) descansa sobre un animal."""
    g = f + 1
    while m.obtener(g, c) == ARENA:
        g += 1
    return m.obtener(g, c) in CODIGOS_ANIMAL


def mover_arena(m, f, c):
    if m.es_aire(f + 1, c):
        m.mover(f, c, f + 1, c)
    elif not _sobre_animal(m, f, c):     # sobre un animal se acumula en columna, no resbala
        _caer_diagonal(m, f, c)


def _fila_de_caida(m, f, c):
    """Fila a la que cae el agua de (f, c) dentro de su columna, o None si no puede caer.
    Si debajo hay un animal lo atraviesa y sale por su parte de abajo."""
    g = f + 1
    if m.es_libre(g, c):
        return g
    if m.obtener(g, c) in CODIGOS_ANIMAL:
        while m.obtener(g, c) in CODIGOS_ANIMAL:
            g += 1
        if m.es_libre(g, c):
            return g
    return None


def mover_agua(m, f, c):
    # 0) Si toca fuego, ambos se anulan (el fuego también se apaga con el agua).
    for df, dc in VECINOS_4:
        if m.obtener(f + df, c + dc) == FUEGO:
            m.apagar(f + df, c + dc)
            m.evaporar(f, c)
            return
    # 1) Si toca tierra (arriba, abajo o a los lados) la convierte en pasto y se evapora.
    for df, dc in VECINOS_4:
        if m.obtener(f + df, c + dc) == TIERRA:
            m.matriz[f + df][c + dc] = PASTO
            m.evaporar(f, c)
            return
    # 2) Cae; si no puede, cae en diagonal; si no, fluye lateralmente.
    destino = _fila_de_caida(m, f, c)
    if destino is not None:
        m.mover(f, c, destino, c)
        return
    if _caer_diagonal(m, f, c, m.es_libre):
        return
    for d in _lados():
        destino = _destino_lateral(m, f, c, d)
        if destino is not None:
            m.mover(f, c, f, destino)
            return


def _destino_lateral(m, f, c, d):
    """Columna a la que fluye el agua hacia el lado d (o None). Atraviesa el cuerpo de un
    animal (como al caer), así nunca queda atrapada entre sus patas."""
    destino, k, alcance = None, 1, ALCANCE_AGUA
    while k <= alcance:
        nc = c + d * k
        if m.es_libre(f, nc):
            destino = nc
        elif m.obtener(f, nc) in CODIGOS_ANIMAL:
            alcance += 1                      # cruzar una casilla del animal no cuesta alcance
        else:
            break
        k += 1
    return destino


def mover_semilla(m, f, c):
    """La semilla es un punto que cae. Si aterriza sobre pasto desaparece y en su lugar
    empieza a crecer la planta. Si aterriza en cualquier otra cosa (o la planta no tiene
    espacio) se desvanece a los SEGUNDOS_SEMILLA segundos."""
    if m.es_aire(f + 1, c):
        m.mover(f, c, f + 1, c)
        return
    if m.obtener(f + 1, c) == PASTO and m.germinar(f, c):
        m.semillas.pop((f, c), None)
        return
    resto = m.semillas.get((f, c))
    if resto is None:             # acaba de aterrizar: empieza la cuenta regresiva
        resto = m.segundos_a_pasos(SEGUNDOS_SEMILLA)
    resto -= 1
    if resto <= 0:
        m.semillas.pop((f, c), None)
        m.matriz[f][c] = AIRE
    else:
        m.semillas[(f, c)] = resto


def _propagar_chispa(m, f, c):
    """Enciende todo el material inflamable que rodea a (f, c). True si había alguno."""
    hubo = False
    for df, dc in VECINOS_8:
        if m.obtener(f + df, c + dc) in INFLAMABLES:
            m.encender(f + df, c + dc)
            hubo = True
    return hubo


def actualizar_fuego(m, f, c):
    datos = m.fuego.get((f, c))
    if datos is None:             # fuego sin temporizador: se trata como una chispa nueva
        datos = m.datos_chispa()
        m.fuego[(f, c)] = datos
    for df, dc in VECINOS_4:      # el agua lo extingue y el fuego también la consume
        if m.obtener(f + df, c + dc) == AGUA:
            m.evaporar(f + df, c + dc)
            m.apagar(f, c)
            return

    if datos[2]:                  # chispa
        if m.es_aire(f + 1, c):
            m.mover(f, c, f + 1, c)
            return
        if _caer_diagonal(m, f, c):
            return
        datos[0] -= 1             # ya está en el suelo: cuenta su espera
        if datos[0] <= 0:
            m.apagar(f, c)
            _propagar_chispa(m, f, c)
        return

    # Material inflamable en llamas: arde SEGUNDOS_QUEMAR él solo; al terminar deja su
    # residuo (tierra si quemó pasto) y recién entonces prende a sus vecinos, que arden
    # cada uno sus propios 3 s. El fuego avanza así un bloque cada 3 segundos.
    datos[0] -= 1
    if datos[0] <= 0:
        m.apagar(f, c)
        _propagar_chispa(m, f, c)


REGLAS = {ARENA: mover_arena, AGUA: mover_agua, SEMILLA: mover_semilla, FUEGO: actualizar_fuego}
