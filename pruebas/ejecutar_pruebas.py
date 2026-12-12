"""
Muestra las pruebas en consola con un formato legible (para capturas del
informe): título, datos de entrada, esperado, obtenido y veredicto.

Ejecutar desde la carpeta raíz del proyecto:
    python pruebas/ejecutar_pruebas.py
"""

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from algoritmos.grafo import Grafo
from algoritmos.dijkstra import calcular_ruta_evacuacion, dijkstra_multifuente, dijkstra_por_ambiente
from experimentos.generador import generar_por_tamano
from algoritmos.bfs import ruta_menos_tramos
from algoritmos.dfs import ambientes_sin_salida

RUTA_EJEMPLO = os.path.join(RAIZ, "datos", "ejemplo_propuesta.json")
RUTA_PABELLON = os.path.join(RAIZ, "datos", "edificio_pabellon.json")
RUTA_BIB_NODOS = os.path.join(RAIZ, "datos", "biblioteca_central_nodos.csv")
RUTA_BIB_ARISTAS = os.path.join(RAIZ, "datos", "biblioteca_central_aristas.csv")

LINEA = "=" * 64


def nombres(grafo, ruta):
    """Convierte una lista de ids en 'Nombre 1 → Nombre 2 → ...'."""
    if ruta is None:
        return "(sin ruta)"
    return " → ".join(grafo.nombre_de(n) for n in ruta)


def mostrar(numero, titulo, entrada, esperado, obtenido, correcto):
    print(LINEA)
    print("PRUEBA " + str(numero) + ": " + titulo)
    print(LINEA)
    print("Datos de entrada:")
    for linea in entrada:
        print("   • " + linea)
    print("Resultado esperado:")
    for linea in esperado:
        print("   • " + linea)
    print("Resultado obtenido:")
    for linea in obtenido:
        print("   • " + linea)
    print(">> ✔ CORRECTO" if correcto else ">> ✘ INCORRECTO")
    print()
    return correcto


def prueba_1():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO)
    r = calcular_ruta_evacuacion(g, "A101", g.salidas())
    return mostrar(
        1, "Dijkstra multifuente - ejemplo de la propuesta",
        ["Archivo: ejemplo_propuesta.json", "Origen: Aula 101", "Bloqueos: ninguno"],
        ["Salida: Salida de emergencia", "Distancia: 31 m",
         "Ruta: Aula 101 → Pasillo A → Pasillo B → Salida de emergencia"],
        ["Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m",
         "Ruta: " + nombres(g, r["ruta"])],
        r["salida"] == "SE" and r["distancia"] == 31 and r["ruta"] == ["A101", "PA", "PB", "SE"],
    )


def prueba_2():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO).copia_sin_aristas([["PA", "PB"]])
    r = calcular_ruta_evacuacion(g, "A101", g.salidas())
    return mostrar(
        2, "Dijkstra multifuente - recálculo con pasillo bloqueado",
        ["Archivo: ejemplo_propuesta.json", "Origen: Aula 101",
         "Bloqueos: Pasillo A – Pasillo B"],
        ["Salida: Salida principal", "Distancia: 35 m",
         "Ruta: Aula 101 → Pasillo A → Escalera 1 → Hall → Salida principal"],
        ["Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m",
         "Ruta: " + nombres(g, r["ruta"])],
        r["salida"] == "SP" and r["distancia"] == 35
        and r["ruta"] == ["A101", "PA", "E1", "HALL", "SP"],
    )


def prueba_3():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO)
    r = calcular_ruta_evacuacion(g, "SP", g.salidas())
    return mostrar(
        3, "Caso borde - el origen ya es una salida",
        ["Archivo: ejemplo_propuesta.json", "Origen: Salida principal", "Bloqueos: ninguno"],
        ["Distancia: 0 m", "Ruta: Salida principal"],
        ["Distancia: " + str(r["distancia"]) + " m", "Ruta: " + nombres(g, r["ruta"])],
        r["distancia"] == 0 and r["ruta"] == ["SP"],
    )


def prueba_4():
    g = Grafo().cargar_desde_json(RUTA_EJEMPLO).copia_sin_aristas([["A101", "PA"]])
    r = calcular_ruta_evacuacion(g, "A101", g.salidas())
    sin_salida = ambientes_sin_salida(g, g.salidas())
    return mostrar(
        4, "Caso borde - ambiente aislado (Dijkstra + DFS)",
        ["Archivo: ejemplo_propuesta.json", "Origen: Aula 101",
         "Bloqueos: Aula 101 – Pasillo A (su única conexión)"],
        ["Dijkstra: sin salida disponible", "DFS ambientes_sin_salida(): ['Aula 101']"],
        ["Dijkstra: " + r["mensaje"],
         "DFS ambientes_sin_salida(): " + str([g.nombre_de(n) for n in sin_salida])],
        r["ruta"] is None and sin_salida == ["A101"],
    )


def prueba_5():
    g = Grafo().cargar_desde_json(RUTA_PABELLON)
    r = calcular_ruta_evacuacion(g, "A202", g.salidas())
    return mostrar(
        5, "Dijkstra multifuente - pabellón de 2 pisos (cálculo a mano)",
        ["Archivo: edificio_pabellon.json", "Origen: Aula 202 (piso 2)", "Bloqueos: ninguno",
         "A mano: a SO = 4+18+14+6+10 = 52 m | a SE = 70 m | a SP = 80 m"],
        ["Salida: Salida de emergencia oeste", "Distancia: 52 m",
         "Ruta: Aula 202 → Pasillo 2B → Pasillo 2A → Escalera 1 (oeste) → "
         "Pasillo 1A → Salida de emergencia oeste"],
        ["Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m",
         "Ruta: " + nombres(g, r["ruta"])],
        r["salida"] == "SO" and r["distancia"] == 52,
    )


def prueba_6():
    g = Grafo().cargar_desde_json(RUTA_PABELLON)
    d = calcular_ruta_evacuacion(g, "A102", g.salidas())
    ruta_bfs, tramos = ruta_menos_tramos(g, "A102", g.salidas())
    return mostrar(
        6, "BFS (menos tramos) vs Dijkstra (menor distancia)",
        ["Archivo: edificio_pabellon.json", "Origen: Aula 102", "Bloqueos: ninguno"],
        ["Dijkstra: Aula 102 → Pasillo 1B → Hall principal → Pasillo de ingreso → "
         "Salida principal (24 m, 4 tramos)",
         "BFS: Aula 102 → Pasillo 1B → Pasillo 1A → Salida de emergencia oeste (3 tramos)",
         "Las dos rutas son distintas"],
        ["Dijkstra: " + nombres(g, d["ruta"]) + " (" + str(d["distancia"]) + " m, "
         + str(len(d["ruta"]) - 1) + " tramos)",
         "BFS: " + nombres(g, ruta_bfs) + " (" + str(tramos) + " tramos)"],
        d["distancia"] == 24 and tramos == 3 and ruta_bfs != d["ruta"],
    )


def prueba_7():
    g = Grafo().cargar_desde_json(RUTA_PABELLON).copia_sin_aristas([["E1", "P2A"], ["E2", "P2D"]])
    sin_salida = sorted(ambientes_sin_salida(g, g.salidas()))
    esperados = sorted(["P2A", "P2B", "P2C", "P2D", "A201", "A202", "A203", "A204", "L205"])
    return mostrar(
        7, "DFS - piso completo aislado por bloqueo de las dos escaleras",
        ["Archivo: edificio_pabellon.json",
         "Bloqueos: Escalera 1 – Pasillo 2A y Escalera 2 – Pasillo 2D"],
        ["9 ambientes sin salida (todo el piso 2): " + ", ".join(esperados)],
        [str(len(sin_salida)) + " ambientes sin salida: " + ", ".join(sin_salida)],
        sin_salida == esperados,
    )


def prueba_8():
    g = Grafo().cargar_desde_csv(RUTA_BIB_NODOS, RUTA_BIB_ARISTAS, "Biblioteca central")
    r = calcular_ruta_evacuacion(g, "S301", g.salidas())
    return mostrar(
        8, "Carga desde CSV - biblioteca de 3 pisos (cálculo a mano)",
        ["Archivos: biblioteca_central_nodos.csv y biblioteca_central_aristas.csv",
         "Origen: Sala de tesis (piso 3)",
         "A mano: a SP = 5+6+16+16+6+18+9+6 = 82 m | a SE = 5+18+18+18+6+16+16+7 = 104 m"],
        ["Grafo cargado: 33 nodos, 34 aristas", "Salida: Salida principal", "Distancia: 82 m"],
        ["Grafo cargado: " + str(len(g.nodos())) + " nodos, " + str(g.numero_aristas()) + " aristas",
         "Salida: " + g.nombre_de(r["salida"]), "Distancia: " + str(r["distancia"]) + " m"],
        len(g.nodos()) == 33 and r["distancia"] == 82 and r["salida"] == "SP",
    )


def prueba_9():
    obtenido = []
    correcto = True
    for tamano in (100, 400, 1000):
        g = generar_por_tamano(tamano)
        iguales = dijkstra_multifuente(g, g.salidas())[0] == dijkstra_por_ambiente(g, g.salidas())[0]
        correcto = correcto and iguales
        obtenido.append(str(len(g.nodos())) + " nodos: " + ("distancias idénticas" if iguales else "DIFERENTES"))
    return mostrar(
        9, "Dijkstra multifuente (1 ejecución) vs Dijkstra por ambiente (V ejecuciones)",
        ["Edificios sintéticos de ~100, ~400 y ~1000 nodos (generador con semilla fija)"],
        ["En los 3 tamaños, ambas versiones dan las mismas distancias para todos los nodos"],
        obtenido,
        correcto,
    )


def prueba_10():
    base = Grafo().cargar_desde_json(RUTA_PABELLON)
    bloqueos = [["P1B", "HALL"], ["P1A", "SO"], ["P1C", "P1D"], ["P1C", "HALL"], ["E2", "P2D"]]
    g3 = base.copia_sin_aristas(bloqueos[:3])
    g4 = base.copia_sin_aristas(bloqueos[:4])
    g5 = base.copia_sin_aristas(bloqueos)
    r3 = calcular_ruta_evacuacion(g3, "A102", g3.salidas())
    r4 = calcular_ruta_evacuacion(g4, "A102", g4.salidas())
    sin_salida = ambientes_sin_salida(g5, g5.salidas())
    return mostrar(
        10, "Varios pasillos bloqueados a la vez (3, 4 y 5 bloqueos)",
        ["Archivo: edificio_pabellon.json | Origen: Aula 102",
         "Bloqueos 1 a 3: Pasillo 1B – Hall, Pasillo 1A – Salida oeste, Pasillo 1C – Pasillo 1D",
         "Bloqueo 4: Pasillo 1C – Hall | Bloqueo 5: Escalera 2 – Pasillo 2D"],
        ["3 bloqueos: Salida principal, 4+18+12+4+4 = 42 m",
         "4 bloqueos: Salida de emergencia este por el piso 2, 4+18+6+14+18+18+18+14+6+10 = 126 m",
         "5 bloqueos: 17 ambientes sin salida (DFS)"],
        ["3 bloqueos: " + g3.nombre_de(r3["salida"]) + ", " + str(r3["distancia"]) + " m",
         "4 bloqueos: " + g4.nombre_de(r4["salida"]) + ", " + str(r4["distancia"]) + " m | "
         + nombres(g4, r4["ruta"]),
         "5 bloqueos: " + str(len(sin_salida)) + " ambientes sin salida"],
        r3["distancia"] == 42 and r4["distancia"] == 126 and r4["salida"] == "SE"
        and len(sin_salida) == 17,
    )


if __name__ == "__main__":
    print()
    print("EVACÚA YA - PRUEBAS DE FUNCIONAMIENTO")
    print()
    resultados = [prueba_1(), prueba_2(), prueba_3(), prueba_4(), prueba_5(), prueba_6(),
                  prueba_7(), prueba_8(), prueba_9(), prueba_10()]
    print(LINEA)
    print("RESUMEN: " + str(sum(resultados)) + " de " + str(len(resultados))
          + " pruebas correctas")
    print(LINEA)
