"""mundo.py  
El mundo: matriz N x N (fuente de verdad), edición y paso de simulación.
Coordina elementos (elementos.py), plantas (plantas.py) y animales (animales.py).

Las plantas en su tamaño máximo se pueden atravesar: cuando el agua o un animal
ocupa una de sus casillas, la matriz muestra al visitante y el diccionario
`superpuesto` recuerda qué parte de la planta hay debajo para restaurarla cuando
el visitante se va.
"""
import random
from constantes import *
from elementos import REGLAS
from plantas import Planta
from animales import Animal

# Lo que el usuario puede colocar. El pasto, la planta y los códigos extra (12-18) NO:
# las plantas solo nacen cuando una semilla cae sobre pasto.
COLOCABLES = frozenset({AIRE, ARENA, AGUA, PIEDRA, TIERRA, FUEGO, SEMILLA, ANIMAL})


def altura_suelo(n):
    """Filas de tierra del nivel inicial."""
    return max(2, n // 10)


def _entero(x):
    return isinstance(x, int) and not isinstance(x, bool)


class Mundo:
    def __init__(self, filas=N_INICIAL, cols=None, con_suelo=True):
        cols = filas if cols is None else cols
        if not _entero(filas) or not (N_MIN <= filas <= N_MAX):
            raise ValueError(f"Las filas deben ser un entero entre {N_MIN} y {N_MAX}")
        if not _entero(cols) or not (N_MIN <= cols <= COLS_MAX):
            raise ValueError(f"Las columnas deben ser un entero entre {N_MIN} y {COLS_MAX}")
        self.filas = filas
        self.cols = cols
        self.ticks_por_segundo = TICKS_POR_SEGUNDO
        self.matriz = [[AIRE] * cols for _ in range(filas)]
        if con_suelo:
            for f in range(filas - altura_suelo(filas), filas):
                self.matriz[f] = [TIERRA] * cols
        self._reiniciar()

    def _reiniciar(self):
        self.fuego = {}        # (fila, col) -> [pasos_restantes, residuo]
        self.plantas = []      # objetos Planta
        self.animales = []     # objetos Animal
        self.superpuesto = {}  # (fila, col) -> código de planta madura bajo un visitante
        self.semillas = {}     # (fila, col) -> pasos que le quedan a una semilla en reposo
        self._procesado = set()

    def limpiar(self):
        """Todas las casillas a aire y estados internos reiniciados."""
        self.matriz = [[AIRE] * self.cols for _ in range(self.filas)]
        self._reiniciar()

    def segundos_a_pasos(self, segundos):
        """Pasos de simulación que equivalen a `segundos` con el retardo actual."""
        return max(1, round(segundos * self.ticks_por_segundo))

    # ------------------------------------------------------------- lectura
    def dentro(self, f, c):
        return 0 <= f < self.filas and 0 <= c < self.cols

    def obtener(self, f, c):
        return self.matriz[f][c] if self.dentro(f, c) else -1

    def es_aire(self, f, c):
        return self.dentro(f, c) and self.matriz[f][c] == AIRE

    def es_libre(self, f, c):
        """True si el agua o un animal pueden ocupar la casilla: aire o planta madura."""
        return self.dentro(f, c) and (self.matriz[f][c] == AIRE
                                      or self.matriz[f][c] in CODIGOS_PLANTA_MADURA)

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
        if codigo == FUEGO:
            return self.encender(f, c)
        if codigo == AGUA and self.matriz[f][c] == AGUA:
            return True
        if codigo == AGUA and self.matriz[f][c] in CODIGOS_PLANTA_MADURA:
            self.superpuesto[(f, c)] = self.matriz[f][c]
            self.matriz[f][c] = AGUA
            return True
        if (f, c) in self.superpuesto:
            self.eliminar_planta(f, c)
        actual = self.matriz[f][c]
        if actual in CODIGOS_PLANTA:
            self.eliminar_planta(f, c)
        elif actual in CODIGOS_ANIMAL:
            self.eliminar_animal(f, c)
        elif actual == FUEGO:
            self.fuego.pop((f, c), None)
        self.matriz[f][c] = codigo
        return True

    def _crear_planta(self, f, c):
        """Planta etapa 1 con base en (f, c); exige que toda su forma quepa y que no
        comparta espacio con el tamaño adulto de otra planta (se estorbarían para siempre)."""
        p = Planta(f, c)
        adulta = {(pf, pc) for pf, pc, _ in p.celdas_de_etapa(ETAPA_MAXIMA)}
        for otra in self.plantas:
            if adulta & {(pf, pc) for pf, pc, _ in otra.celdas_de_etapa(ETAPA_MAXIMA)}:
                return False
        for pf, pc, _ in p.celdas:
            if not self.dentro(pf, pc):
                return False
            if self.matriz[pf][pc] not in (AIRE, SEMILLA):   # una semilla vecina se consume
                return False
        for pf, pc, cod in p.celdas:
            self.matriz[pf][pc] = cod
        self.plantas.append(p)
        return True

    def _colocar_animal(self, f, c):
        c = max(0, min(c, self.cols - Animal.ANCHO))
        for fila in range(f - Animal.ALTO + 1, -1, -1):     # si no cabe, busca hueco más arriba
            a = Animal(fila, c)
            if fila >= 0 and all(self.es_aire(af, ac) for af, ac, _ in a.celdas()):
                for af, ac, cod in a.celdas():
                    self.matriz[af][ac] = cod
                self.animales.append(a)
                return True
        return False

    def _borrar_celdas_planta(self, p):
        """Quita las casillas de una planta; si un visitante ocupa una, la deja."""
        for pf, pc, cod in p.celdas:
            if self.superpuesto.get((pf, pc)) == cod:
                del self.superpuesto[(pf, pc)]
            elif self.matriz[pf][pc] == cod:
                self.matriz[pf][pc] = AIRE

    def eliminar_planta(self, f, c):
        """Elimina la planta que ocupa (f, c) (todas sus casillas)."""
        for p in self.plantas:
            if any((pf, pc) == (f, c) for pf, pc, _ in p.celdas):
                self._borrar_celdas_planta(p)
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
        """Mueve el contenido de (f, c) a (f2, c2). Si el destino es una planta madura,
        la recuerda en `superpuesto`; si el origen estaba sobre una, la restaura."""
        codigo = self.matriz[f][c]
        bajo_origen = self.superpuesto.pop((f, c), AIRE)
        if codigo == SEMILLA:
            self.semillas.pop((f, c), None)           # al caer reinicia su cuenta
        destino = self.matriz[f2][c2]
        if destino in CODIGOS_PLANTA_MADURA:
            self.superpuesto[(f2, c2)] = destino
        if codigo == FUEGO and (f, c) in self.fuego:
            self.fuego[(f2, c2)] = self.fuego.pop((f, c))
        self.matriz[f2][c2] = codigo
        self.matriz[f][c] = bajo_origen
        self._procesado.add((f2, c2))

    def evaporar(self, f, c):
        """Elimina la casilla de agua (f, c), dejando lo que hubiera debajo."""
        self.matriz[f][c] = self.superpuesto.pop((f, c), AIRE)

    def datos_chispa(self):
        """Estado de una chispa nueva: [pasos de espera en el suelo, residuo, es_chispa]."""
        return [self.segundos_a_pasos(SEGUNDOS_CHISPA), AIRE, True]
    
    def encender(self, f, c):
        """Aire -> chispa que cae. Material inflamable -> llamas que lo consumen."""
        cod = self.matriz[f][c]
        if cod == AIRE:
            datos = self.datos_chispa()
        elif cod in INFLAMABLES:
            residuo = TIERRA if cod == PASTO else AIRE      # el pasto quemado queda en tierra
            datos = [self.segundos_a_pasos(SEGUNDOS_QUEMAR), residuo, False]
        else:
            return False
        self.matriz[f][c] = FUEGO
        self.fuego[(f, c)] = datos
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
        for pos in [p for p in self.semillas if self.matriz[p[0]][p[1]] != SEMILLA]:
            del self.semillas[pos]

        columnas = range(self.cols) if self._paso_cuenta % 2 == 0 else range(self.cols - 1, -1, -1)
        for f in range(self.filas - 1, -1, -1):                  # de abajo hacia arriba
            fila = self.matriz[f]
            for c in columnas:
                regla = REGLAS.get(fila[c])
                if regla and (f, c) not in self._procesado:
                    regla(self, f, c)

        self._paso_plantas()
        self._paso_animales()

    def _apoyada(self, p):
        f = p.fila + 1
        if f >= self.filas:
            return True
        cod = self.matriz[f][p.col]
        return cod in SOLIDOS_SOPORTE or cod == FUEGO

    def _intacta(self, p):
        return all(self.matriz[f][c] == cod or self.superpuesto.get((f, c)) == cod
                   for f, c, cod in p.celdas)
    
    def _paso_plantas(self):
        vivas = []
        for p in self.plantas:
            if not self._intacta(p):                         # dañada (quemada): se descarta
                for f, c, _ in p.celdas:
                    self.superpuesto.pop((f, c), None)
                continue
            if not self._apoyada(p):                         # se quedó sin suelo
                self._borrar_celdas_planta(p)
                continue
            p.paso(self)
            vivas.append(p)
        self.plantas = vivas

    def _sacudir(self, a):
        """Arena y semillas que CAEN en este paso dentro de los huecos de la silueta del
        animal (la muesca de la espalda, entre las patas) pasan encima de él, para que
        no lo atasquen. El material que ya estaba quieto (arena en el suelo por la que el
        animal camina) NO se toca. El agua no se sacude: atraviesa al animal."""
        propias = {(f, c) for f, c, _ in a.celdas()}
        for f in range(a.fila, a.fila + a.ALTO):
            for c in range(a.col, a.col + a.ANCHO):
                if (f, c) in propias or self.matriz[f][c] not in (ARENA, SEMILLA):
                    continue
                if (f, c) not in self._procesado:      # no cayó en este paso: es terreno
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
        