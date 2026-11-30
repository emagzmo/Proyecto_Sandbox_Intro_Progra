"""Animal terrestre con forma de cuadrúpedo (cuerpo, cabeza con ojo y patas).

La forma ocupa una caja de 3 filas x 5 columnas y se voltea según hacia
dónde camina. Cada parte tiene su código en la matriz (11 cuerpo, 13 cabeza,
14 ojo, 15 patas).

Comportamiento:
- Se mueve solo (inicia hacia la derecha y rebota en bordes y obstáculos) y cae por gravedad.
- No entra al agua ni atraviesa sólidos; nunca sale de la matriz.
- Atraviesa las plantas en su tamaño máximo sin comerlas.
- Se come las plantas de etapa 1 o 2 que encuentra de frente.
- Cada SEGUNDOS_COMER le da hambre: si pisa pasto se queda QUIETO encima del bloque
  (el de su pata delantera si puede), lo mastica SEGUNDOS_MASTICAR y queda tierra.
- No camina hacia el vacío: si delante hay más de MAX_CAIDA_ANIMAL bloques sin suelo, da la
  vuelta. Si se queda sin suelo en el borde inferior del mundo, cae fuera y desaparece.
- Muere con fuego a su lado.
- Se ahoga si el agua quieta le llega al cuerpo o si cae sobre ella.
- Si está atrapado (no puede ir a ningún lado) y tiene encima una columna de más de
  ALTURA_APLASTA bloques de arena, muere aplastado.
"""
import random
from constantes import *

# (fila, columna, código) mirando a la derecha dentro de la caja 3 x 5
FORMA = [
    (0, 1, ANIMAL), (0, 2, ANIMAL), (0, 3, ANIMAL_CABEZA), (0, 4, ANIMAL_OJO),
    (1, 0, ANIMAL), (1, 1, ANIMAL), (1, 2, ANIMAL), (1, 3, ANIMAL_CABEZA), (1, 4, ANIMAL_CABEZA),
    (2, 1, ANIMAL_PATA), (2, 3, ANIMAL_PATA),
]


class Animal:
    ALTO = 3
    ANCHO = 5

    def __init__(self, fila, col, direccion=1, contador=0):
        self.fila = fila        # fila de la esquina superior izquierda de la caja
        self.col = col
        self.direccion = direccion  # 1 = derecha, -1 = izquierda
        self.contador = contador
        self.hambre = 0         # pasos desde la última comida de pasto
        self.ahogo = 0          # pasos seguidos en contacto con agua quieta
        self.comiendo = 0       # pasos que le faltan para terminar de comer (0 = no come)
        self.objetivo = None    # columna del bloque de pasto que se está comiendo

    # ---- utilidades ----
    def celdas(self, fila=None, col=None, direccion=None):
        """Lista de (fila, col, código) de las casillas que ocupa."""
        fila = self.fila if fila is None else fila
        col = self.col if col is None else col
        direccion = self.direccion if direccion is None else direccion
        return [(fila + i, col + (j if direccion == 1 else self.ANCHO - 1 - j), cod)
                for i, j, cod in FORMA]

    def intacto(self, mundo):
        return all(mundo.matriz[f][c] == cod for f, c, cod in self.celdas())

    def borrar(self, mundo):
        """Quita al animal de la matriz y restaura la planta madura que hubiera debajo."""
        for f, c, _ in self.celdas():
            if mundo.dentro(f, c) and mundo.matriz[f][c] in CODIGOS_ANIMAL:
                mundo.matriz[f][c] = mundo.superpuesto.pop((f, c), AIRE)

    def _poner(self, mundo, fila, col, direccion):
        self.borrar(mundo)
        self.fila, self.col, self.direccion = fila, col, direccion
        for f, c, cod in self.celdas():
            if mundo.matriz[f][c] in CODIGOS_PLANTA_MADURA:
                mundo.superpuesto[(f, c)] = mundo.matriz[f][c]
            mundo.matriz[f][c] = cod

    def _en_peligro(self, mundo):
        propias = {(f, c) for f, c, _ in self.celdas()}
        for f, c in propias:
            for nf, nc in ((f - 1, c), (f + 1, c), (f, c - 1), (f, c + 1)):
                if (nf, nc) not in propias and mundo.dentro(nf, nc) \
                        and mundo.matriz[nf][nc] == FUEGO:
                    return True
        return False

    def _contacto_agua(self, mundo):
        """True si hay agua quieta tocando el cuerpo (arriba o a los lados de cuerpo y
        cabeza) o bajo las patas. El agua que cae o fluye en este paso no cuenta."""
        propias = {(f, c) for f, c, _ in self.celdas()}
        sondas = set()
        for f, c, _ in self.celdas():
            if f - self.fila < self.ALTO - 1:
                sondas.update(((f - 1, c), (f, c - 1), (f, c + 1)))
            else:
                sondas.add((f + 1, c))                  # bajo la pata
        sondas -= propias
        return any(mundo.obtener(f, c) == AGUA and (f, c) not in mundo._procesado
                   for f, c in sondas)

    def _altura_arena(self, mundo):
        """Mayor cantidad de bloques de arena apilados justo encima del animal."""
        celdas = self.celdas()
        mejor = 0
        for c in {c for _, c, _ in celdas}:
            g = min(f for f, cc, _ in celdas if cc == c) - 1
            altura = 0
            while mundo.obtener(g, c) == ARENA:
                altura += 1
                g -= 1
            mejor = max(mejor, altura)
        return mejor

    def _libre(self, mundo, f, c, comida=False):
        """Casilla por la que el animal puede pasar: aire, planta madura y,
        si `comida`, plantas que se comería."""
        if mundo.es_libre(f, c):
            return True
        return comida and mundo.obtener(f, c) in CODIGOS_PLANTA_COMESTIBLE

    def _destino_valido(self, mundo, fila, col, direccion, comida=False):
        """Destino dentro de la matriz, libre y con suelo seguro (no agua ni fuego)."""
        n, cols = mundo.filas, mundo.cols
        destino = self.celdas(fila, col, direccion)
        propias = {(f, c) for f, c, _ in self.celdas()}
        pos = {(f, c) for f, c, _ in destino}
        for f, c in pos:
            if not (0 <= f < n and 0 <= c < cols):
                return False
            if (f, c) not in propias and not self._libre(mundo, f, c, comida):
                return False
        # Cada pata necesita suelo firme a lo sumo MAX_CAIDA_ANIMAL bloques más abajo:
        # así no se queda con medio cuerpo flotando sobre el vacío ni baja de un golpe.
        for f, c, cod in destino:
            if cod != ANIMAL_PATA:
                continue
            for k in range(1, MAX_CAIDA_ANIMAL + 2):
                if f + k >= n:
                    return False                 # vacío bajo el mundo
                if not self._libre(mundo, f + k, c, comida):
                    if mundo.matriz[f + k][c] in (AGUA, FUEGO):
                        return False
                    break
            else:
                return False
        # Casillas que quedan justo debajo del cuerpo (los apoyos)
        apoyos = [(f + 1, c) for f, c in pos if (f + 1, c) not in pos]
        for caida in range(MAX_CAIDA_ANIMAL + 1):
            if any(f >= n for f, c in apoyos):
                return False                     # más abajo solo hay vacío: no hay suelo
            ocupados = [mundo.matriz[f][c] for f, c in apoyos
                        if (f, c) not in propias and not self._libre(mundo, f, c, comida)]
            if ocupados:
                return not all(v in (AGUA, FUEGO) for v in ocupados)
            apoyos = [(f + 1, c) for f, c in apoyos]   # caería una casilla más
        return False                             # caída demasiado grande: no avanza

    def _puede_ir(self, mundo, d):
        """True si puede avanzar una casilla hacia d (en el suelo o trepando una)."""
        nc = self.col + d
        if nc < 0 or nc + self.ANCHO > mundo.cols:
            return False
        return (self._destino_valido(mundo, self.fila, nc, d, True)
                or self._destino_valido(mundo, self.fila - 1, nc, d, True))

    def _atrapado(self, mundo):
        return not (self._puede_ir(mundo, 1) or self._puede_ir(mundo, -1))

    def _elegir_pasto(self, mundo):
        """Columna del bloque de pasto que hay justo bajo una pata (primero la delantera),
        o None si no pisa pasto."""
        f = self.fila + self.ALTO
        patas = sorted(c for _, c, cod in self.celdas() if cod == ANIMAL_PATA)
        if self.direccion == 1:
            patas.reverse()                   # mirando a la derecha, la delantera es la de más a la derecha
        for c in patas:
            if mundo.obtener(f, c) == PASTO:
                return c
        return None

    # ---- comportamiento ----
    def paso(self, mundo):
        """Devuelve False si el animal murió."""
        n, m = mundo.filas, mundo.matriz
        if ANIMAL_MUERE_FUEGO and self._en_peligro(mundo):
            self.borrar(mundo)
            return False

        self.ahogo = self.ahogo + 1 if self._contacto_agua(mundo) else 0
        if self.ahogo >= mundo.segundos_a_pasos(SEGUNDOS_AHOGO):
            self.borrar(mundo)
            return False

        if self.fila + self.ALTO >= n:        # pisa el borde inferior: ahí no hay suelo
            if ANIMAL_CAE_AL_VACIO:
                self.borrar(mundo)            # cae fuera del mundo
                return False
            return True                       # (opción) se queda quieto, no camina

        propias = {(f, c) for f, c, _ in self.celdas()}
        # Gravedad: cae si ninguna casilla de apoyo tiene algo debajo
        apoyos = [(f + 1, c) for f, c in propias if (f + 1, c) not in propias]
        if all(f < n and mundo.es_libre(f, c) for f, c in apoyos):
            self.comiendo = 0                 # si cae, deja de comer
            self._poner(mundo, self.fila + 1, self.col, self.direccion)
            return True

        if self._altura_arena(mundo) > ALTURA_APLASTA and self._atrapado(mundo):
            self.borrar(mundo)
            return False

        self.hambre += 1
        if self.comiendo > 0:                 # comiendo: quieto sobre el bloque de pasto
            if mundo.obtener(self.fila + self.ALTO, self.objetivo) != PASTO:
                self.comiendo = 0             # el pasto desapareció (fuego, borrado...)
            else:
                self.comiendo -= 1
                if self.comiendo == 0:
                    mundo.matriz[self.fila + self.ALTO][self.objetivo] = TIERRA
                    self.hambre = 0
                return True
        elif self.hambre >= mundo.segundos_a_pasos(SEGUNDOS_COMER):
            self.objetivo = self._elegir_pasto(mundo)
            if self.objetivo is not None:
                self.comiendo = mundo.segundos_a_pasos(SEGUNDOS_MASTICAR)
                return True

        self.contador += 1
        if self.contador % VELOCIDAD_ANIMAL != 0:
            return True

        d = self.direccion
        nc = self.col + d
        if nc < 0 or nc + self.ANCHO > mundo.cols:
            self._girar(mundo)
            return True

        if ANIMAL_COME_PLANTAS:
            for f, c in propias:
                if (f, c + d) not in propias and mundo.dentro(f, c + d) \
                        and m[f][c + d] in CODIGOS_PLANTA_COMESTIBLE:
                    mundo.eliminar_planta(f, c + d)

        if self._destino_valido(mundo, self.fila, nc, d):
            self._poner(mundo, self.fila, nc, d)
        elif self._destino_valido(mundo, self.fila - 1, nc, d):    # trepa 1 casilla
            self._poner(mundo, self.fila - 1, nc, d)
        else:
            self._girar(mundo)                                     # obstáculo: da la vuelta
        return True

    def _girar(self, mundo):
        nueva = -self.direccion
        if self._destino_valido(mundo, self.fila, self.col, nueva):
            self._poner(mundo, self.fila, self.col, nueva)

    def a_dict(self):
        return {"fila": self.fila, "col": self.col,
                "direccion": self.direccion, "contador": self.contador}
