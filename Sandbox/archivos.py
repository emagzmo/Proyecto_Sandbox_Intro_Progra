"""archivos.py  (Persona A)
Guardar y cargar mapas en JSON legible, con validación.

Formato (version 1):
{
  "formato": "sandbox-elementos", "version": 1, "n": 40,
  "matriz":   [ [0,0,...], ... ]            una fila por línea, códigos de constantes.py
  "fuego":    [[fila, col, pasos_restantes, residuo], ...]
  "plantas":  [{"fila","col","etapa","contador","celdas":[[f,c,codigo],...]}, ...]
  "animales": [{"fila","col","direccion","contador"}, ...]
}
La etapa de cada planta se conserva en "plantas" (etapa y contador).
Los errores de lectura/validación lanzan ArchivoInvalido (la app muestra el mensaje
y sigue funcionando); los de escritura lanzan OSError.
"""
import json
from constantes import *
from mundo import Mundo
from plantas import Planta
from animales import Animal

FORMATO = "sandbox-elementos"


class ArchivoInvalido(Exception):
    pass


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def guardar_mapa(mundo, ruta):
    filas = ",\n".join("    " + json.dumps(f, separators=(",", ":")) for f in mundo.matriz)
    fuego = [[f, c, v[0], v[1]] for (f, c), v in mundo.fuego.items()]
    texto = (
        "{\n"
        f'  "formato": "{FORMATO}",\n'
        f'  "version": {VERSION_ARCHIVO},\n'
        f'  "n": {mundo.n},\n'
        '  "matriz": [\n' + filas + "\n  ],\n"
        f'  "fuego": {json.dumps(fuego)},\n'
        f'  "plantas": {json.dumps([p.a_dict() for p in mundo.plantas])},\n'
        f'  "animales": {json.dumps([a.a_dict() for a in mundo.animales])}\n'
        "}\n"
    )
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(texto)


def cargar_mapa(ruta):
    """Devuelve un Mundo nuevo. Lanza ArchivoInvalido si algo no es válido."""
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (OSError, UnicodeDecodeError) as e:
        raise ArchivoInvalido(f"No se pudo leer el archivo: {e}")
    except json.JSONDecodeError as e:
        raise ArchivoInvalido(f"El archivo no es un JSON válido: {e}")

    if not isinstance(datos, dict) or datos.get("formato") != FORMATO:
        raise ArchivoInvalido("No es un mapa del Sandbox de Elementos.")
    if datos.get("version") != VERSION_ARCHIVO:
        raise ArchivoInvalido(f"Versión de archivo no soportada: {datos.get('version')}.")
    n = datos.get("n")
    if not _int(n) or not (N_MIN <= n <= N_MAX):
        raise ArchivoInvalido(f"N inválido (debe estar entre {N_MIN} y {N_MAX}).")

    matriz = datos.get("matriz")
    if not isinstance(matriz, list) or len(matriz) != n:
        raise ArchivoInvalido(f"La matriz debe tener {n} filas.")
    for i, fila in enumerate(matriz):
        if not isinstance(fila, list) or len(fila) != n:
            raise ArchivoInvalido(f"La fila {i} debe tener {n} columnas.")
        for j, cod in enumerate(fila):
            if not _int(cod) or cod not in CODIGOS_VALIDOS:
                raise ArchivoInvalido(f"Código inválido en fila {i}, columna {j}: {cod!r}.")

    mundo = Mundo(n, con_suelo=False)
    mundo.matriz = [fila[:] for fila in matriz]

    def en(f, c):
        return _int(f) and _int(c) and 0 <= f < n and 0 <= c < n

    try:
        for e in datos.get("fuego", []):
            f, c, vida, residuo = e
            if not (en(f, c) and matriz[f][c] == FUEGO and _int(vida) and vida >= 1
                    and residuo in CODIGOS_VALIDOS):
                raise ValueError
            mundo.fuego[(f, c)] = [vida, residuo]
    except (ValueError, TypeError):
        raise ArchivoInvalido("Datos de fuego inválidos.")

    try:
        for d in datos.get("plantas", []):
            etapa, contador = d["etapa"], d["contador"]
            if not (en(d["fila"], d["col"]) and _int(etapa) and 1 <= etapa <= ETAPA_MAXIMA
                    and _int(contador) and contador >= 0 and d["celdas"]):
                raise ValueError
            celdas = []
            for f, c, cod in d["celdas"]:
                if not en(f, c) or matriz[f][c] != cod:
                    raise ValueError
                celdas.append((f, c, cod))
            mundo.plantas.append(Planta(d["fila"], d["col"], etapa, contador, celdas))
    except (ValueError, TypeError, KeyError):
        raise ArchivoInvalido("Datos de plantas inválidos o que no coinciden con la matriz.")

    try:
        for d in datos.get("animales", []):
            fila, col = d["fila"], d["col"]
            if not (_int(fila) and _int(col) and d["direccion"] in (1, -1)
                    and _int(d["contador"]) and d["contador"] >= 0
                    and 0 <= fila and fila + Animal.ALTO <= n
                    and 0 <= col and col + Animal.ANCHO <= n):
                raise ValueError
            a = Animal(fila, col, d["direccion"], d["contador"])
            if not a.intacto(mundo):
                raise ValueError
            mundo.animales.append(a)
    except (ValueError, TypeError, KeyError):
        raise ArchivoInvalido("Datos de animales inválidos o que no coinciden con la matriz.")

    return mundo
