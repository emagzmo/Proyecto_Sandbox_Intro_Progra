"""Constantes globales del simulador Sandbox de Elementos.

Códigos de la matriz (la matriz es la fuente de verdad del mundo):
    0 Aire | 1 Arena | 2 Agua | 3 Piedra | 4 Tierra | 5 Fuego | 6 Semilla
    7 Pasto | 8, 9, 10 Planta (etapas 1, 2, 3) | 11 Animal terrestre
    Códigos extra (documentados): 12 Tronco y 16 Flor (planta, etapa 3);
    13 Cabeza, 14 Ojo y 15 Pata (partes del animal)
"""

# --- Códigos de elementos ---
AIRE = 0
ARENA = 1
AGUA = 2
PIEDRA = 3
TIERRA = 4
FUEGO = 5
SEMILLA = 6
PASTO = 7
PLANTA_1 = 8
PLANTA_2 = 9
PLANTA_3 = 10
ANIMAL = 11
TRONCO = 12          # extra: tronco de la planta (etapa 3)
ANIMAL_CABEZA = 13   # extra: cabeza del animal
ANIMAL_OJO = 14      # extra: ojo del animal
ANIMAL_PATA = 15     # extra: patas del animal
FLOR = 16            # extra: flores de la planta (etapa 3)
ANIMAL_NARIZ = 17    # extra: hocico del animal
ANIMAL_VIENTRE = 18  # extra: vientre claro del animal

NOMBRES = {
    AIRE: "Aire", ARENA: "Arena", AGUA: "Agua", PIEDRA: "Piedra",
    TIERRA: "Tierra", FUEGO: "Fuego", SEMILLA: "Semilla", PASTO: "Pasto",
    PLANTA_1: "Planta (etapa 1)", PLANTA_2: "Planta (etapa 2)",
    PLANTA_3: "Planta (etapa 3)", ANIMAL: "Animal", TRONCO: "Tronco",
    ANIMAL_CABEZA: "Animal (cabeza)", ANIMAL_OJO: "Animal (ojo)",
    ANIMAL_PATA: "Animal (pata)", FLOR: "Flor",
    ANIMAL_VIENTRE: "Animal (vientre)", ANIMAL_NARIZ: "Animal (nariz)",
}

CODIGOS_VALIDOS = set(NOMBRES.keys())
CODIGOS_PLANTA = {PLANTA_1, PLANTA_2, PLANTA_3, TRONCO, FLOR}
CODIGOS_ANIMAL = {ANIMAL, ANIMAL_CABEZA, ANIMAL_OJO, ANIMAL_PATA}
# Plantas en su tamaño máximo: el agua y los animales las atraviesan y no se comen
CODIGOS_PLANTA_MADURA = {PLANTA_3, TRONCO, FLOR}
# Plantas en etapa 1 o 2: los animales se las comen
CODIGOS_PLANTA_COMESTIBLE = {PLANTA_1, PLANTA_2}

# Materiales que el fuego puede quemar
INFLAMABLES = {PASTO, SEMILLA, PLANTA_1, PLANTA_2, PLANTA_3, TRONCO, FLOR}
# Materiales sobre los que puede apoyarse una planta
SOLIDOS_SOPORTE = {PIEDRA, TIERRA, PASTO, ARENA}

# --- Tamaño del mundo ---
N_MIN = 20           # mínimo de filas (y de columnas)
N_MAX = 100          # máximo de filas
N_INICIAL = 40       # filas iniciales; las columnas salen de la proporción de la pantalla
COLS_MAX = 400       # máximo de columnas

# --- Parámetros de la simulación ---
SEGUNDOS_SEMILLA = 3         # segundos que dura una semilla que no cayó sobre pasto
SEGUNDOS_QUEMAR = 3          # segundos que arde CADA bloque inflamable antes de pasar el fuego a sus vecinos
SEGUNDOS_CHISPA = 3          # segundos que espera una chispa en el suelo antes de apagarse o propagarse
SEGUNDOS_COMER = 5           # cada cuántos segundos al animal le da hambre de pasto
SEGUNDOS_MASTICAR = 2        # segundos que se queda quieto comiéndose un bloque de pasto
SEGUNDOS_AHOGO = 1           # segundos en contacto con agua quieta para que el animal se ahogue
ALTURA_APLASTA = 5           # bloques de arena sobre un animal atrapado que lo aplastan (más de este valor)
TICKS_POR_SEGUNDO = 16.0     # valor inicial; la interfaz lo actualiza según el retardo por paso
TICKS_POR_ETAPA = 40         # pasos entre etapas de crecimiento de una planta
ETAPA_MAXIMA = 3
VELOCIDAD_ANIMAL = 3         # el animal se mueve cada 3 pasos
MAX_CAIDA_ANIMAL = 2         # bloques que baja de un escalón; con más vacío delante da la vuelta
ANIMAL_CAE_AL_VACIO = True   # sin suelo en el borde inferior del mundo cae fuera y desaparece
                             # (False: se queda quieto)
ANIMAL_COME_PLANTAS = True   # funcionalidad opcional
ANIMAL_MUERE_FUEGO = True    # funcionalidad opcional

VERSION_ARCHIVO = 1
