"""mundo.py  
El mundo: matriz N x N (fuente de verdad), edición y paso de simulación.
Coordina elementos (elementos.py), plantas (plantas.py) y animales (animales.py).
"""
import random
from constantes import *
from elementos import REGLAS
from plantas import Planta
from animales import Animal

# Lo que el usuario puede colocar. El pasto y los códigos extra (12-16) NO.
COLOCABLES = frozenset({AIRE, ARENA, AGUA, PIEDRA, TIERRA, FUEGO, SEMILLA, PLANTA_1, ANIMAL})


def altura_suelo(n):
    """Filas de tierra del nivel inicial."""
    return max(2, n // 10)


class Mundo:
    def __init__(self, n=N_INICIAL, con_suelo=True):
        if isinstance(n, bool) or not isinstance(n, int) or not (N_MIN <= n <= N_MAX):
            raise ValueError(f"N debe ser un entero entre {N_MIN} y {N_MAX}")
        self.n = n
        self.matriz = [[AIRE] * n for _ in range(n)]
        if con_suelo:
            for f in range(n - altura_suelo(n), n):
                self.matriz[f] = [TIERRA] * n
        self._reiniciar()

    def _reiniciar(self):
        self.fuego = {}        # (fila, col) -> [pasos_restantes, residuo]
        self.plantas = []      # objetos Planta
        self.animales = []     # objetos Animal
        self._procesado = set()

    def limpiar(self):
        """Todas las casillas a aire y estados internos reiniciados."""
        self.matriz = [[AIRE] * self.n for _ in range(self.n)]
        self._reiniciar()

    # ------------------------------------------------------------- lectura
    def dentro(self, f, c):
        return 0 <= f < self.n and 0 <= c < self.n

    def obtener(self, f, c):
        return self.matriz[f][c] if self.dentro(f, c) else -1

    def es_aire(self, f, c):
        return self.dentro(f, c) and self.matriz[f][c] == AIRE

    # ------------------------------------------------------------- edición
    def colocar(self, f, c, codigo):
        """Coloca UN elemento en (f, c). Nunca sale de la matriz. True si hizo algo.
        - Animal: aparece en una caja 3x5 con (f, c) como esquina inferior izquierda.
        - Planta: brota sobre la primera superficie sólida debajo del clic.
        - Fuego: solo prende en aire o en material inflamable.
        - Cualquier otro (o el borrador) sobre una planta o animal lo elimina entero."""
        if not self.dentro(f, c) or codigo not in COLOCABLES:
            return False
        if codigo == ANIMAL:
            return self._colocar_animal(f, c)
        if codigo == PLANTA_1:
            return self._colocar_planta(f, c)
        if codigo == FUEGO:
            return self.encender(f, c)
        actual = self.matriz[f][c]
        if actual in CODIGOS_PLANTA:
            self.eliminar_planta(f, c)
        elif actual in CODIGOS_ANIMAL:
            self.eliminar_animal(f, c)
        elif actual == FUEGO:
            self.fuego.pop((f, c), None)
        self.matriz[f][c] = codigo
        return True

    def _base_planta(self, f, c):
        m, n = self.matriz, self.n
        if m[f][c] in SOLIDOS_SOPORTE:
            f -= 1
        if f < 0 or m[f][c] != AIRE:
            return None
        while f + 1 < n and m[f + 1][c] == AIRE:
            f += 1
        if f + 1 < n and m[f + 1][c] not in SOLIDOS_SOPORTE:
            return None
        return f

    def _colocar_planta(self, f, c):
        base = self._base_planta(f, c)
        return base is not None and self._crear_planta(base, c)

    def _crear_planta(self, f, c):
        """Planta etapa 1 con base en (f, c); exige que toda su forma quepa."""
        p = Planta(f, c)
        for pf, pc, _ in p.celdas:
            if not self.dentro(pf, pc):
                return False
            if self.matriz[pf][pc] != AIRE and not (
                    (pf, pc) == (f, c) and self.matriz[pf][pc] == SEMILLA):
                return False
        for pf, pc, cod in p.celdas:
            self.matriz[pf][pc] = cod
        self.plantas.append(p)
        return True

    def _colocar_animal(self, f, c):
        c = max(0, min(c, self.n - Animal.ANCHO))
        for fila in range(f - Animal.ALTO + 1, -1, -1):     # si no cabe, busca hueco más arriba
            a = Animal(fila, c)
            if fila >= 0 and all(self.es_aire(af, ac) for af, ac, _ in a.celdas()):
                for af, ac, cod in a.celdas():
                    self.matriz[af][ac] = cod
                self.animales.append(a)
                return True
        return False

    def eliminar_planta(self, f, c):
        """Elimina la planta que ocupa (f, c) (todas sus casillas)."""
        for p in self.plantas:
            if any((pf, pc) == (f, c) for pf, pc, _ in p.celdas):
                for pf, pc, cod in p.celdas:
                    if self.matriz[pf][pc] == cod:
                        self.matriz[pf][pc] = AIRE
                self.plantas.remove(p)
                return
        if self.dentro(f, c) and self.matriz[f][c] in CODIGOS_PLANTA:   # casilla suelta
            self.matriz[f][c] = AIRE

    def eliminar_animal(self, f, c):
        for a in self.animales:
            if any((af, ac) == (f, c) for af, ac, _ in a.celdas()):
                a.borrar(self)
                self.animales.remove(a)
                return
        if self.dentro(f, c) and self.matriz[f][c] in CODIGOS_ANIMAL:
            self.matriz[f][c] = AIRE

    # ------------------------------------------------- utilidades de física
    def mover(self, f, c, f2, c2):
        self.matriz[f2][c2] = self.matriz[f][c]
        self.matriz[f][c] = AIRE
        self._procesado.add((f2, c2))

    def encender(self, f, c):
        """Prende fuego en (f, c) si es aire o material inflamable."""
        cod = self.matriz[f][c]
        if cod == AIRE:
            vida, residuo = random.randint(*FUEGO_VIDA_AIRE), AIRE
        elif cod in INFLAMABLES:
            vida = random.randint(*FUEGO_VIDA_MATERIAL)
            residuo = TIERRA if cod == PASTO else AIRE      # el pasto quemado queda en tierra
        else:
            return False
        self.matriz[f][c] = FUEGO
        self.fuego[(f, c)] = [vida, residuo]
        self._procesado.add((f, c))
        return True

    def apagar(self, f, c):
        datos = self.fuego.pop((f, c), None)
        self.matriz[f][c] = datos[1] if datos else AIRE

    def germinar(self, f, c):
        """La semilla en (f, c) (sobre pasto) se convierte en planta etapa 1."""
        return self._crear_planta(f, c)

    # --------------------------------------------------------- simulación
    def simular_paso(self):
        self._procesado = set()
        self._paso_cuenta = getattr(self, "_paso_cuenta", 0) + 1
        for pos in [p for p in self.fuego if self.matriz[p[0]][p[1]] != FUEGO]:
            del self.fuego[pos]                              # temporizadores huérfanos

        columnas = range(self.n) if self._paso_cuenta % 2 == 0 else range(self.n - 1, -1, -1)
        for f in range(self.n - 1, -1, -1):                  # de abajo hacia arriba
            fila = self.matriz[f]
            for c in columnas:
                regla = REGLAS.get(fila[c])
                if regla and (f, c) not in self._procesado:
                    regla(self, f, c)

        self._paso_plantas()
        self._paso_animales()

    def _apoyada(self, p):
        f = p.fila + 1
        if f >= self.n:
            return True
        cod = self.matriz[f][p.col]
        return cod in SOLIDOS_SOPORTE or cod == FUEGO

    def _paso_plantas(self):
        vivas = []
        for p in self.plantas:
            if not all(self.matriz[f][c] == cod for f, c, cod in p.celdas):
                continue                                     # dañada (quemada): se descarta
            if not self._apoyada(p):                         # se quedó sin suelo
                for f, c, cod in p.celdas:
                    self.matriz[f][c] = AIRE
                continue
            p.paso(self)
            vivas.append(p)
        self.plantas = vivas

    def _sacudir(self, a):
        """Material que CAE en este paso dentro de los huecos de la silueta del animal
        (la muesca de la espalda, entre las patas) pasa encima de él, para que no lo
        atasque. El material que ya estaba quieto (arena en el suelo por la que el
        animal camina) NO se toca."""
        propias = {(f, c) for f, c, _ in a.celdas()}
        for f in range(a.fila, a.fila + a.ALTO):
            for c in range(a.col, a.col + a.ANCHO):
                if (f, c) in propias or self.matriz[f][c] not in (ARENA, SEMILLA, AGUA):
                    continue
                if (f, c) not in self._procesado:      # no cayó/fluyó en este paso: es terreno
                    continue
                cod, self.matriz[f][c] = self.matriz[f][c], AIRE
                g = a.fila - 1
                while g >= 0 and self.matriz[g][c] != AIRE:
                    g -= 1
                if g >= 0:
                    self.matriz[g][c] = cod

    def _paso_animales(self):
        vivos = []
        for a in self.animales:
            if not a.intacto(self):
                a.borrar(self)
                continue
            self._sacudir(a)
            if a.paso(self):
                vivos.append(a)
        self.animales = vivos