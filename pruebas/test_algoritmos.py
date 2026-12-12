"""
Pruebas unitarias de los algoritmos de Evacúa Ya (unittest).

Ejecutar desde la carpeta raíz del proyecto:
    python -m unittest pruebas/test_algoritmos.py -v
"""

import os
import sys
import unittest

# Permite importar el paquete 'algoritmos' desde la carpeta raíz
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from algoritmos.grafo import Grafo
import tempfile

from algoritmos.dijkstra import (calcular_ruta_evacuacion, dijkstra_multifuente,
                                 dijkstra_por_ambiente, dijkstra_un_origen)
from algoritmos.bfs import ruta_menos_tramos
from algoritmos.dfs import ambientes_sin_salida

RUTA_EJEMPLO = os.path.join(RAIZ, "datos", "ejemplo_propuesta.json")
RUTA_PABELLON = os.path.join(RAIZ, "datos", "edificio_pabellon.json")
RUTA_BIBLIOTECA_NODOS = os.path.join(RAIZ, "datos", "biblioteca_central_nodos.csv")
RUTA_BIBLIOTECA_ARISTAS = os.path.join(RAIZ, "datos", "biblioteca_central_aristas.csv")


def cargar(ruta):
    return Grafo().cargar_desde_json(ruta)


class PruebasDijkstra(unittest.TestCase):

    def test_1_ejemplo_sin_bloqueos(self):
        """PRUEBA 1: Aula 101 sin bloqueos -> Salida de emergencia, 31 m."""
        grafo = cargar(RUTA_EJEMPLO)
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        self.assertEqual(resultado["salida"], "SE")
        self.assertEqual(resultado["distancia"], 31)
        self.assertEqual(resultado["ruta"], ["A101", "PA", "PB", "SE"])

    def test_2_ejemplo_con_bloqueo(self):
        """PRUEBA 2: Pasillo A - Pasillo B bloqueado -> Salida principal, 35 m."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["PA", "PB"]])
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        self.assertEqual(resultado["salida"], "SP")
        self.assertEqual(resultado["distancia"], 35)
        self.assertEqual(resultado["ruta"], ["A101", "PA", "E1", "HALL", "SP"])

    def test_2b_bloqueo_en_sentido_inverso(self):
        """El bloqueo funciona igual si se escribe [PB, PA] en vez de [PA, PB]."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["PB", "PA"]])
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        self.assertEqual(resultado["distancia"], 35)

    def test_3_origen_es_salida(self):
        """PRUEBA 3: si el origen ya es una salida, la distancia es 0 m."""
        grafo = cargar(RUTA_EJEMPLO)
        resultado = calcular_ruta_evacuacion(grafo, "SP", grafo.salidas())
        self.assertEqual(resultado["distancia"], 0)
        self.assertEqual(resultado["ruta"], ["SP"])
        self.assertEqual(resultado["salida"], "SP")

    def test_4_ambiente_aislado(self):
        """PRUEBA 4: se bloquean todas las conexiones del Aula 101."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["A101", "PA"]])
        resultado = calcular_ruta_evacuacion(grafo, "A101", grafo.salidas())
        # Dijkstra: no hay salida disponible
        self.assertIsNone(resultado["ruta"])
        self.assertIsNone(resultado["distancia"])
        self.assertIn("No existe una salida alcanzable", resultado["mensaje"])
        # DFS: el Aula 101 aparece como ambiente sin salida
        self.assertEqual(ambientes_sin_salida(grafo, grafo.salidas()), ["A101"])

    def test_5_pabellon_calculo_a_mano(self):
        """
        PRUEBA 5 (edificio_pabellon.json): origen Aula 202 (piso 2).

        Cálculo a mano de las tres alternativas (una por salida):
          a) Hacia Salida de emergencia oeste (SO):
             A202 -> P2B (4) -> P2A (18) -> E1 (14) -> P1A (6) -> SO (10)
             = 4 + 18 + 14 + 6 + 10 = 52 m
          b) Hacia Salida de emergencia este (SE):
             A202 -> P2B (4) -> P2C (18) -> P2D (18) -> E2 (14) -> P1D (6) -> SE (10)
             = 4 + 18 + 18 + 14 + 6 + 10 = 70 m
          c) Hacia Salida principal (SP), bajando por la Escalera 1:
             A202 -> P2B (4) -> P2A (18) -> E1 (14) -> P1A (6) -> P1B (18)
                  -> HALL (12) -> PI (4) -> SP (4)
             = 4 + 18 + 14 + 6 + 18 + 12 + 4 + 4 = 80 m
        Mínimo = 52 m -> Salida de emergencia oeste.
        """
        grafo = cargar(RUTA_PABELLON)
        resultado = calcular_ruta_evacuacion(grafo, "A202", grafo.salidas())
        self.assertEqual(resultado["salida"], "SO")
        self.assertEqual(resultado["distancia"], 52)
        self.assertEqual(resultado["ruta"], ["A202", "P2B", "P2A", "E1", "P1A", "SO"])


class PruebasBFS(unittest.TestCase):

    def test_6_bfs_distinto_de_dijkstra(self):
        """
        PRUEBA 6 (edificio_pabellon.json): origen Aula 102.
          - Dijkstra (menor distancia):
              A102 -> P1B (4) -> HALL (12) -> PI (4) -> SP (4) = 24 m, 4 tramos
          - BFS (menos tramos):
              A102 -> P1B (4) -> P1A (18) -> SO (10) = 32 m, 3 tramos
        La ruta con menos tramos NO es la más corta en metros.
        """
        grafo = cargar(RUTA_PABELLON)
        salidas = grafo.salidas()

        dijkstra = calcular_ruta_evacuacion(grafo, "A102", salidas)
        self.assertEqual(dijkstra["ruta"], ["A102", "P1B", "HALL", "PI", "SP"])
        self.assertEqual(dijkstra["distancia"], 24)

        ruta_bfs, tramos = ruta_menos_tramos(grafo, "A102", salidas)
        self.assertEqual(ruta_bfs, ["A102", "P1B", "P1A", "SO"])
        self.assertEqual(tramos, 3)
        self.assertNotEqual(ruta_bfs, dijkstra["ruta"])

    def test_bfs_sin_salida(self):
        """BFS devuelve (None, None) si el ambiente está aislado."""
        grafo = cargar(RUTA_EJEMPLO).copia_sin_aristas([["A101", "PA"]])
        self.assertEqual(ruta_menos_tramos(grafo, "A101", grafo.salidas()), (None, None))


class PruebasDFS(unittest.TestCase):

    def test_dfs_todos_con_salida(self):
        """En el pabellón completo, todos los ambientes tienen salida."""
        grafo = cargar(RUTA_PABELLON)
        self.assertEqual(ambientes_sin_salida(grafo, grafo.salidas()), [])


class PruebasDFSCompleto(unittest.TestCase):

    def test_dfs_piso_aislado(self):
        """
        PRUEBA 7: en el pabellón se bloquean las DOS escaleras en el piso 2
        (Escalera 1 - Pasillo 2A y Escalera 2 - Pasillo 2D). Todo el piso 2
        queda aislado: 4 pasillos + 4 aulas + 1 laboratorio = 9 ambientes.
        """
        grafo = cargar(RUTA_PABELLON).copia_sin_aristas([["E1", "P2A"], ["E2", "P2D"]])
        sin_salida = ambientes_sin_salida(grafo, grafo.salidas())
        self.assertEqual(sorted(sin_salida),
                         sorted(["P2A", "P2B", "P2C", "P2D", "A201", "A202", "A203", "A204", "L205"]))
        # Dijkstra coincide: esos 9 ambientes quedan con distancia infinita
        distancia = dijkstra_multifuente(grafo, grafo.salidas())[0]
        infinitos = [n for n in grafo.nodos() if distancia[n] == float("inf")]
        self.assertEqual(sorted(infinitos), sorted(sin_salida))


class PruebasCSV(unittest.TestCase):

    def escribir(self, carpeta, nombre, texto):
        ruta = os.path.join(carpeta, nombre)
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(texto)
        return ruta

    def test_carga_biblioteca(self):
        """PRUEBA 8: la biblioteca en CSV se carga con 33 nodos, 34 aristas y 2 salidas."""
        grafo = Grafo().cargar_desde_csv(RUTA_BIBLIOTECA_NODOS, RUTA_BIBLIOTECA_ARISTAS)
        self.assertEqual(len(grafo.nodos()), 33)
        self.assertEqual(grafo.numero_aristas(), 34)
        self.assertEqual(sorted(grafo.salidas()), ["SE", "SP"])
        self.assertEqual(ambientes_sin_salida(grafo, grafo.salidas()), [])

    def test_biblioteca_calculo_a_mano(self):
        """
        Sala de tesis (S301, piso 3) a mano:
          a) S301 -> P3A (5) -> EO3 (6) -> EO2 (16) -> EO1 (16) -> P1A (6)
                  -> P1B (18) -> HALL (9) -> SP (6)                         = 82 m
          b) S301 -> P3A (5) -> P3B (18) -> P3C (18) -> P3D (18) -> EE3 (6)
                  -> EE2 (16) -> EE1 (16) -> SE (7)                         = 104 m
        Mínimo: 82 m por la Salida principal.
        """
        grafo = Grafo().cargar_desde_csv(RUTA_BIBLIOTECA_NODOS, RUTA_BIBLIOTECA_ARISTAS)
        resultado = calcular_ruta_evacuacion(grafo, "S301", grafo.salidas())
        self.assertEqual(resultado["distancia"], 82)
        self.assertEqual(resultado["salida"], "SP")

    def test_csv_con_errores(self):
        """El CSV se rechaza con un mensaje claro: distancia negativa, nodo inexistente o sin salidas."""
        with tempfile.TemporaryDirectory() as carpeta:
            nodos = self.escribir(carpeta, "n.csv",
                                  "id,nombre,tipo,piso,x,y\nA,Aula,aula,1,0,0\nS,Salida,salida,1,9,0\n")
            negativa = self.escribir(carpeta, "a1.csv", "origen,destino,distancia\nA,S,-4\n")
            inexistente = self.escribir(carpeta, "a2.csv", "origen,destino,distancia\nA,X,4\n")
            with self.assertRaisesRegex(ValueError, "negativa"):
                Grafo().cargar_desde_csv(nodos, negativa)
            with self.assertRaisesRegex(ValueError, "no existe"):
                Grafo().cargar_desde_csv(nodos, inexistente)

            sin_salidas = self.escribir(carpeta, "n2.csv", "id,nombre,tipo,piso,x,y\nA,Aula,aula,1,0,0\n")
            vacia = self.escribir(carpeta, "a3.csv", "origen,destino,distancia\n")
            with self.assertRaisesRegex(ValueError, "salida"):
                Grafo().cargar_desde_csv(sin_salidas, vacia)


class PruebasComparacionDijkstra(unittest.TestCase):

    def test_multifuente_igual_a_por_ambiente(self):
        """
        PRUEBA 9: en edificios sintéticos de 3 tamaños, el Dijkstra multifuente
        (1 ejecución) da EXACTAMENTE las mismas distancias que ejecutar Dijkstra
        por cada ambiente (V ejecuciones).
        """
        from experimentos.generador import generar_por_tamano
        for tamano in (100, 400, 1000):
            grafo = generar_por_tamano(tamano)
            salidas = grafo.salidas()
            dist_multi = dijkstra_multifuente(grafo, salidas)[0]
            dist_por = dijkstra_por_ambiente(grafo, salidas)[0]
            self.assertEqual(dist_multi, dist_por, "difieren con " + str(tamano) + " nodos")

    def test_por_ambiente_con_bloqueos(self):
        """También coinciden cuando hay pasillos bloqueados y ambientes aislados."""
        grafo = cargar(RUTA_PABELLON).copia_sin_aristas([["E1", "P2A"], ["P1B", "HALL"]])
        salidas = grafo.salidas()
        self.assertEqual(dijkstra_multifuente(grafo, salidas)[0], dijkstra_por_ambiente(grafo, salidas)[0])

    def test_un_origen_mejor_caso(self):
        """Mejor caso: si el origen ya es una salida, termina de inmediato con 0 m."""
        grafo = cargar(RUTA_PABELLON)
        self.assertEqual(dijkstra_un_origen(grafo, "SP", grafo.salidas()), (0, "SP"))


class PruebasVariosBloqueos(unittest.TestCase):
    """Varios pasillos bloqueados a la vez, en el pabellón y en edificios grandes."""

    BLOQUEOS_3 = [["P1B", "HALL"], ["P1A", "SO"], ["P1C", "P1D"]]

    def test_tres_bloqueos(self):
        """
        PRUEBA 10a: desde el Aula 102 con 3 bloqueos a la vez. La ruta rodea el
        bloqueo por el Pasillo 1C: 4 + 18 + 12 + 4 + 4 = 42 m hasta la Salida principal.
        """
        grafo = cargar(RUTA_PABELLON).copia_sin_aristas(self.BLOQUEOS_3)
        resultado = calcular_ruta_evacuacion(grafo, "A102", grafo.salidas())
        self.assertEqual(resultado["ruta"], ["A102", "P1B", "P1C", "HALL", "PI", "SP"])
        self.assertEqual(resultado["distancia"], 42)

    def test_cuatro_bloqueos_ruta_por_el_segundo_piso(self):
        """
        PRUEBA 10b: con un 4.° bloqueo (Pasillo 1C - Hall) el único camino sube al
        piso 2, lo cruza y baja por la escalera este:
        4 + 18 + 6 + 14 + 18 + 18 + 18 + 14 + 6 + 10 = 126 m hasta la salida este.
        """
        grafo = cargar(RUTA_PABELLON).copia_sin_aristas(self.BLOQUEOS_3 + [["P1C", "HALL"]])
        resultado = calcular_ruta_evacuacion(grafo, "A102", grafo.salidas())
        self.assertEqual(resultado["salida"], "SE")
        self.assertEqual(resultado["distancia"], 126)
        self.assertIn("P2B", resultado["ruta"])
        self.assertEqual(ambientes_sin_salida(grafo, grafo.salidas()), [])

    def test_cinco_bloqueos_ambientes_sin_salida(self):
        """
        PRUEBA 10c: con un 5.° bloqueo (Escalera 2 - Pasillo 2D) quedan encerrados
        17 ambientes (el lado oeste del piso 1 y todo el piso 2). DFS los detecta y
        Dijkstra informa que no hay salida, sin fallar.
        """
        bloqueos = self.BLOQUEOS_3 + [["P1C", "HALL"], ["E2", "P2D"]]
        grafo = cargar(RUTA_PABELLON).copia_sin_aristas(bloqueos)
        sin_salida = ambientes_sin_salida(grafo, grafo.salidas())
        self.assertEqual(len(sin_salida), 17)
        self.assertIn("A202", sin_salida)
        self.assertNotIn("A104", sin_salida)
        self.assertIsNone(calcular_ruta_evacuacion(grafo, "A102", grafo.salidas())["ruta"])

    def test_edificio_grande_con_muchos_bloqueos(self):
        """
        PRUEBA 10d: en edificios sintéticos de ~500 a ~2 000 nodos se bloquea al azar
        el 5 % de las conexiones (semilla fija). En todos los casos:
          - Dijkstra multifuente y Dijkstra por ambiente dan las mismas distancias;
          - DFS marca exactamente los ambientes con distancia infinita;
          - BFS nunca usa más tramos que la ruta de Dijkstra.
        """
        import random
        from experimentos.generador import generar_por_tamano
        from algoritmos.dijkstra import INFINITO, reconstruir_ruta
        azar = random.Random(15)
        for tamano in (500, 1000, 2000):
            base = generar_por_tamano(tamano)
            aristas = [[a, b] for a in base.nodos() for b, _ in base.vecinos(a) if a < b]
            bloqueadas = azar.sample(aristas, len(aristas) // 20)
            grafo = base.copia_sin_aristas(bloqueadas)
            salidas = grafo.salidas()

            distancia, previo, _ = dijkstra_multifuente(grafo, salidas)
            self.assertEqual(distancia, dijkstra_por_ambiente(grafo, salidas)[0])

            infinitos = {v for v, d in distancia.items() if d == INFINITO}
            self.assertEqual(set(ambientes_sin_salida(grafo, salidas)), infinitos)

            for origen in azar.sample(sorted(set(distancia) - infinitos), 20):
                _, tramos_bfs = ruta_menos_tramos(grafo, origen, salidas)
                self.assertLessEqual(tramos_bfs, len(reconstruir_ruta(previo, origen)) - 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
