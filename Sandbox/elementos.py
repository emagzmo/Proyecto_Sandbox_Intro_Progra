"""elementos.py 
Reglas físicas de arena, agua, semilla y fuego. Cada función recibe el Mundo y la
posición (fila, col) de UNA celda. Fila 0 = arriba; "caer" = aumentar la fila.
Solo se mueve hacia celdas de AIRE (no se exige intercambio arena/agua).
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


def _caer_diagonal(m, f, c):
    """Baja en diagonal sin 'cortar esquinas' de bloques sólidos."""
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


def mover_agua(m, f, c):
    # 1) Humedece la tierra que toca (debajo y a los lados): tierra -> pasto.
    for df, dc in ((1, 0), (0, -1), (0, 1)):
        if m.obtener(f + df, c + dc) == TIERRA and random.random() < PROB_HUMEDAD:
            m.matriz[f + df][c + dc] = PASTO
    # 2) Cae; si no puede, cae en diagonal; si no, fluye lateralmente.
    if m.es_aire(f + 1, c):
        m.mover(f, c, f + 1, c)
        return
    if _caer_diagonal(m, f, c):
        return
    for d in _lados():
        destino = None
        for k in range(1, ALCANCE_AGUA + 1):
            if m.es_aire(f, c + d * k):
                destino = c + d * k
            else:
                break
        if destino is not None:
            m.mover(f, c, f, destino)
            return


def mover_semilla(m, f, c):
    if m.es_aire(f + 1, c):
        m.mover(f, c, f + 1, c)
    elif m.obtener(f + 1, c) == PASTO and random.random() < PROB_GERMINACION:
        m.germinar(f, c)          # solo germina sobre pasto (y si hay espacio)


def actualizar_fuego(m, f, c):
    datos = m.fuego.get((f, c))
    if datos is None:             # fuego sin temporizador
        datos = [random.randint(*FUEGO_VIDA_AIRE), AIRE]
        m.fuego[(f, c)] = datos
    for df, dc in VECINOS_4:      # el agua lo extingue
        if m.obtener(f + df, c + dc) == AGUA:
            m.apagar(f, c)
            return
    datos[0] -= 1                 # duración limitada
    if datos[0] <= 0:
        m.apagar(f, c)            # deja su residuo (tierra si quemó pasto)
        return
    for df, dc in VECINOS_8:      # se propaga gradualmente
        nf, nc = f + df, c + dc
        if m.obtener(nf, nc) in INFLAMABLES and random.random() < PROB_PROPAGACION:
            m.encender(nf, nc)


REGLAS = {ARENA: mover_arena, AGUA: mover_agua, SEMILLA: mover_semilla, FUEGO: actualizar_fuego}