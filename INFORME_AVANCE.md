# Informe de Avance N.° 1

**Curso:** Análisis y Diseño de Algoritmos
**Proyecto:** Evacúa Ya: sistema de cálculo de rutas de evacuación en edificios

---

## 1. Descripción del avance

### 1.1 Nombre del proyecto

Evacúa Ya: sistema de cálculo de rutas de evacuación en edificios.

### 1.2 Integrantes

1. ________________________________________
2. ________________________________________
3. ________________________________________
4. ________________________________________
5. ________________________________________

### 1.3 Descripción del problema

Ante una emergencia (sismo, incendio), los ocupantes de un edificio deben dirigirse a la
salida segura más cercana por el camino más corto. El problema consiste en, dado el plano de
un edificio, determinar para cada ambiente la ruta más corta hacia la salida más cercana, y
recalcular dicha ruta cuando un pasillo o una escalera queda bloqueado.

El edificio se modela como un **grafo no dirigido y ponderado** G = (V, E):

- **Vértices (V):** aulas, pasillos, escaleras, hall y salidas.
- **Aristas (E):** conexiones físicas entre ambientes; el peso de cada arista es la distancia
  en metros.

### 1.4 Funcionalidades desarrolladas en este avance

- Representación del edificio mediante la clase `Grafo` (lista de adyacencia), con carga
  desde archivos JSON y generación de una copia del grafo sin las aristas bloqueadas.
- **Dijkstra multifuente** completamente implementado: con una sola ejecución calcula, para
  cada ambiente, la salida más cercana, la distancia mínima y la ruta.
- **BFS** implementado como criterio alternativo («menos tramos») e integrado al frontend.
- Función básica de **DFS** `ambientes_sin_salida()` implementada y probada (sin integrar al
  frontend).
- Servidor **Flask** con cuatro endpoints (`/`, `/api/edificios`, `/api/edificio/<nombre>`,
  `/api/ruta`) y validación de entradas con mensajes de error en JSON.
- Interfaz web (HTML, CSS y JavaScript puro) con el plano dibujado en SVG: selección del
  origen con un clic, bloqueo y desbloqueo de conexiones con un clic, ruta resaltada con
  animación, indicadores de distancia, tiempo estimado y salida asignada, y tabla con la
  salida asignada a cada ambiente.
- Dos edificios de prueba: el ejemplo de la propuesta (7 nodos) y un pabellón universitario
  de 2 pisos (25 nodos, 10 aulas, 2 escaleras, 1 hall y 3 salidas).
- Batería de 9 pruebas unitarias (`unittest`) y un script que muestra 6 pruebas de
  funcionamiento en consola. Todas las pruebas pasan.

### 1.5 Aspectos pendientes

- Integrar la validación con DFS (`ambientes_sin_salida()`) al frontend, de modo que se
  advierta visualmente qué ambientes quedan sin salida.
- Carga de planos desde archivos CSV.
- Comparación experimental de tiempos de ejecución (Dijkstra multifuente frente a ejecutar
  Dijkstra una vez por ambiente; Dijkstra frente a BFS).
- Ampliar la batería de pruebas (edificios más grandes, varios bloqueos simultáneos).

---

## 2. Implementación de algoritmos

### 2.1 Dijkstra multifuente (algoritmo principal)

**Idea.** El enfoque directo sería ejecutar Dijkstra una vez desde cada ambiente hasta todas
las salidas, lo que costaría O(V · (V + E) log V). Como el grafo es no dirigido, la distancia
de un ambiente a una salida es igual a la distancia de la salida al ambiente. Por ello se
ejecuta Dijkstra **una sola vez** partiendo de **todas las salidas a la vez**, cada una con
distancia 0. Es equivalente a agregar una «súper fuente» conectada a todas las salidas con
aristas de peso 0.

Al terminar se tiene, para cada nodo `n`:

- `distancia[n]`: metros hasta la salida más cercana.
- `previo[n]`: siguiente nodo en el camino hacia esa salida.
- `salida_asignada[n]`: cuál es esa salida.

**Estrategia de diseño: Greedy (voraz).** En cada iteración se extrae de la cola de
prioridad el nodo no procesado con **menor distancia conocida** y se fija como definitiva.
Esa elección local nunca se corrige después.

**¿Por qué la elección voraz es correcta?**

1. **Pesos no negativos.** Todas las distancias en metros son ≥ 0. Supongamos que se extrae
   el nodo `u` con distancia `d(u)` y que existiera un camino más corto hacia `u`. Ese camino
   tendría que salir del conjunto de nodos ya procesados por algún nodo `y` todavía en la
   cola, con `d(y) ≥ d(u)` (porque `u` fue el mínimo). Como el resto del camino desde `y`
   hasta `u` tiene peso ≥ 0, ese camino mide al menos `d(u)`: contradicción. Por lo tanto,
   `d(u)` es la distancia mínima en el momento en que `u` se extrae.
2. **Subestructura óptima.** Todo subcamino de un camino mínimo también es mínimo: si la ruta
   óptima de A101 a la salida pasa por PA, entonces el tramo PA → salida también es óptimo.
   Por eso basta con guardar un solo predecesor por nodo (`previo`) para reconstruir la ruta
   completa.

**Complejidad.**

- Temporal: **O((V + E) log V)**. Cada nodo se extrae del heap una vez de forma efectiva y
  cada arista puede provocar una inserción en el heap; cada operación del heap cuesta
  O(log V).
- Espacial: O(V + E).

Fragmento principal (`algoritmos/dijkstra.py`):

```python
# 2. Todas las salidas empiezan con distancia 0 (MULTIFUENTE)
cola = []  # cola de prioridad (min-heap) con tuplas (distancia, nodo)
for salida in salidas:
    if grafo.existe_nodo(salida):
        distancia[salida] = 0
        salida_asignada[salida] = salida
        heapq.heappush(cola, (0, salida))

procesados = set()

# 3. Bucle principal
while cola:
    # Elección voraz: el nodo con menor distancia conocida
    dist_actual, nodo = heapq.heappop(cola)

    # Eliminación perezosa: si el nodo ya fue procesado, esta entrada
    # del heap es obsoleta (se insertó antes con una distancia mayor).
    if nodo in procesados:
        continue
    procesados.add(nodo)

    # 4. Relajación de las aristas del nodo extraído
    for vecino, peso in grafo.vecinos(nodo):
        nueva_distancia = dist_actual + peso
        if nueva_distancia < distancia[vecino]:
            distancia[vecino] = nueva_distancia
            previo[vecino] = nodo  # desde 'vecino' se avanza hacia 'nodo'
            salida_asignada[vecino] = salida_asignada[nodo]
            heapq.heappush(cola, (nueva_distancia, vecino))
```

**Reconstrucción de la ruta.** Como la búsqueda parte de las salidas, `previo[n]` apunta al
nodo que está un paso **más cerca de la salida**. Basta con seguir `previo` desde el origen
y la ruta queda directamente en el orden de evacuación, sin necesidad de invertirla:

```python
def reconstruir_ruta(previo, origen):
    ruta = [origen]
    actual = origen
    while previo[actual] is not None:
        actual = previo[actual]
        ruta.append(actual)
    return ruta
```

**Casos borde tratados.**

- El origen es una salida: `previo[origen]` es `None`, la ruta es `[origen]` y la distancia es 0 m.
- El origen no tiene salida alcanzable: su distancia queda en infinito; se devuelve
  `ruta = None` y el mensaje «No existe una salida alcanzable desde …».

**Aristas bloqueadas.** El método `Grafo.copia_sin_aristas(bloqueadas)` genera un grafo nuevo
sin las conexiones bloqueadas. Cada par se guarda como `frozenset`, de modo que bloquear
`[PA, PB]` o `[PB, PA]` elimina la arista en ambos sentidos:

```python
conjunto_bloqueadas = set()
for par in bloqueadas:
    conjunto_bloqueadas.add(frozenset(par))
...
for origen, destino, distancia in self.aristas():
    if frozenset([origen, destino]) not in conjunto_bloqueadas:
        nuevo.agregar_arista(origen, destino, distancia)
```

### 2.2 BFS: ruta con menos tramos (implementado e integrado)

`ruta_menos_tramos(grafo, origen, salidas)` realiza un **BFS multifuente** con
`collections.deque`: todas las salidas entran a la cola en el nivel 0 y el recorrido avanza
por niveles ignorando los pesos. El primer nivel en que se alcanza un nodo es su número
mínimo de tramos. Complejidad O(V + E).

En el frontend aparece como «Menos tramos – BFS» (criterio alternativo). Sirve para mostrar
que la ruta con menos tramos no siempre es la más corta en metros (Prueba 6).

```python
while cola:
    nodo = cola.popleft()
    for vecino, _distancia in grafo.vecinos(nodo):  # se ignora el peso
        if vecino not in tramos:  # primera vez que se visita
            tramos[vecino] = tramos[nodo] + 1
            previo[vecino] = nodo
            cola.append(vecino)
```

### 2.3 DFS: ambientes sin salida (implementación parcial)

`ambientes_sin_salida(grafo, salidas)` recorre el grafo en profundidad de forma
**iterativa con una pila**, partiendo de todas las salidas. Los nodos que no se visitan son
los ambientes que no tienen ninguna salida alcanzable. Complejidad O(V + E).

En este avance la función está implementada y verificada (Prueba 4), pero **todavía no está
integrada al frontend**; su integración está planificada para la semana 15.

---

## 3. Pruebas de funcionamiento

Las pruebas se ejecutaron con `python pruebas/ejecutar_pruebas.py` (formato legible) y con
`python -m unittest pruebas/test_algoritmos.py -v` (9 pruebas, todas correctas: `OK`). Los
resultados de esta sección corresponden a la ejecución real.

### Prueba 1: Dijkstra multifuente, ejemplo de la propuesta

| | |
|---|---|
| **Datos de entrada** | Archivo `ejemplo_propuesta.json`; origen: Aula 101; sin bloqueos |
| **Resultado esperado** | Salida de emergencia; 31 m; Aula 101 → Pasillo A → Pasillo B → Salida de emergencia |
| **Resultado obtenido** | Salida de emergencia; 31 m; Aula 101 → Pasillo A → Pasillo B → Salida de emergencia; tiempo estimado 25,8 s |

[CAPTURA: consola con la salida de `python pruebas/ejecutar_pruebas.py`, bloque «PRUEBA 1» hasta «✔ CORRECTO».]

[CAPTURA: interfaz web con el edificio «ejemplo propuesta», origen «Aula 101», criterio «Menor distancia – Dijkstra», sin conexiones bloqueadas, tras pulsar «Calcular ruta»: ruta azul en el plano y los indicadores 31 m / 25.8 s / Salida de emergencia.]

**Análisis.** El resultado es **correcto**. Las dos alternativas son 5 + 20 + 6 = 31 m (por
Pasillo B) y 5 + 12 + 8 + 10 = 35 m (por Escalera 1 y Hall). Dijkstra elige la de 31 m. El
tiempo estimado es 31 / 1,2 = 25,8 s.

### Prueba 2: recálculo con el Pasillo A – Pasillo B bloqueado

| | |
|---|---|
| **Datos de entrada** | Archivo `ejemplo_propuesta.json`; origen: Aula 101; bloqueo: Pasillo A – Pasillo B |
| **Resultado esperado** | Salida principal; 35 m; Aula 101 → Pasillo A → Escalera 1 → Hall → Salida principal |
| **Resultado obtenido** | Salida principal; 35 m; Aula 101 → Pasillo A → Escalera 1 → Hall → Salida principal; tiempo estimado 29,2 s |

[CAPTURA: consola, bloque «PRUEBA 2» de `ejecutar_pruebas.py` con «✔ CORRECTO».]

[CAPTURA: interfaz web con «ejemplo propuesta», origen «Aula 101», casilla «Pasillo A – Pasillo B» marcada (arista roja y punteada en el plano), tras «Calcular ruta»: nueva ruta por Escalera 1 y Hall, indicadores 35 m / 29.2 s / Salida principal.]

**Análisis.** El resultado es **correcto**. Al eliminar la arista PA–PB, el único camino
restante es el de 35 m hacia la Salida principal. Se verificó además (prueba unitaria
`test_2b`) que el bloqueo funciona igual si se indica en sentido inverso `[PB, PA]`.

### Prueba 3: el origen ya es una salida

| | |
|---|---|
| **Datos de entrada** | Archivo `ejemplo_propuesta.json`; origen: Salida principal |
| **Resultado esperado** | 0 m; ruta: Salida principal |
| **Resultado obtenido** | 0 m; ruta: Salida principal |

[CAPTURA: consola, bloque «PRUEBA 3» con «✔ CORRECTO».]

**Análisis.** **Correcto.** Las salidas se inicializan con distancia 0 y sin predecesor, por
lo que la ruta tiene un solo nodo.

### Prueba 4: ambiente aislado (Dijkstra + DFS)

| | |
|---|---|
| **Datos de entrada** | Archivo `ejemplo_propuesta.json`; origen: Aula 101; bloqueo: Aula 101 – Pasillo A (su única conexión) |
| **Resultado esperado** | Dijkstra: sin salida disponible. DFS `ambientes_sin_salida()`: ['Aula 101'] |
| **Resultado obtenido** | Dijkstra: «No existe una salida alcanzable desde Aula 101.» DFS: ['Aula 101'] |

[CAPTURA: consola, bloque «PRUEBA 4» con «✔ CORRECTO».]

[CAPTURA: interfaz web con «ejemplo propuesta», origen «Aula 101», casilla «Aula 101 – Pasillo A» marcada, tras «Calcular ruta»: mensaje rojo «⚠ No existe una salida alcanzable desde Aula 101…» e indicadores con «–».]

**Análisis.** **Correcto.** La distancia del Aula 101 queda en infinito y el sistema lo
informa con un mensaje claro en lugar de fallar. El DFS confirma de forma independiente que
el Aula 101 es el único ambiente sin salida (resultado mostrado solo en consola, ya que el
DFS aún no está integrado al frontend).

### Prueba 5: pabellón de 2 pisos (cálculo a mano)

| | |
|---|---|
| **Datos de entrada** | Archivo `edificio_pabellon.json`; origen: Aula 202 (piso 2); sin bloqueos |
| **Resultado esperado** | Salida de emergencia oeste; 52 m |
| **Resultado obtenido** | Salida de emergencia oeste; 52 m; Aula 202 → Pasillo 2B → Pasillo 2A → Escalera 1 (oeste) → Pasillo 1A → Salida de emergencia oeste; tiempo estimado 43,3 s |

Cálculo a mano de las tres alternativas:

| Salida | Camino | Distancia |
|--------|--------|-----------|
| Emergencia oeste | A202 → P2B → P2A → E1 → P1A → SO | 4 + 18 + 14 + 6 + 10 = **52 m** |
| Emergencia este | A202 → P2B → P2C → P2D → E2 → P1D → SE | 4 + 18 + 18 + 14 + 6 + 10 = 70 m |
| Principal | A202 → P2B → P2A → E1 → P1A → P1B → HALL → PI → SP | 4 + 18 + 14 + 6 + 18 + 12 + 4 + 4 = 80 m |

[CAPTURA: consola, bloque «PRUEBA 5» con «✔ CORRECTO».]

[CAPTURA: interfaz web con «edificio pabellon», origen «Aula 202 (piso 2)», criterio Dijkstra, sin bloqueos: ruta azul que baja por la Escalera 1 (oeste), indicadores 52 m / 43.3 s / Salida de emergencia oeste.]

**Análisis.** **Correcto.** El valor obtenido coincide con el mínimo calculado a mano.
Como prueba adicional en la interfaz, al bloquear «Escalera 1 (oeste) – Pasillo 2A» la ruta
se recalcula hacia la Salida de emergencia este con 70 m, lo que coincide con la segunda
alternativa de la tabla.

### Prueba 6: BFS (menos tramos) frente a Dijkstra (menor distancia)

| | |
|---|---|
| **Datos de entrada** | Archivo `edificio_pabellon.json`; origen: Aula 102; sin bloqueos |
| **Resultado esperado** | Dijkstra: Aula 102 → Pasillo 1B → Hall principal → Pasillo de ingreso → Salida principal (24 m, 4 tramos). BFS: Aula 102 → Pasillo 1B → Pasillo 1A → Salida de emergencia oeste (3 tramos). Rutas distintas |
| **Resultado obtenido** | Dijkstra: 24 m, 4 tramos, Salida principal. BFS: 3 tramos (32 m), Salida de emergencia oeste |

[CAPTURA: consola, bloque «PRUEBA 6» con «✔ CORRECTO».]

[CAPTURA: dos capturas de la interfaz con «edificio pabellon» y origen «Aula 102»: una con criterio «Menor distancia – Dijkstra» (24 m, Salida principal) y otra con «Menos tramos – BFS» (32 m, Salida de emergencia oeste, mensaje «Criterio alternativo: menos tramos (BFS) · 3 tramos»).]

**Análisis.** **Correcto.** La ruta con menos tramos (3) mide 32 m, mientras que la ruta
más corta en metros (24 m) necesita 4 tramos. Esto justifica usar Dijkstra como algoritmo
principal: en una evacuación importa la distancia real, no la cantidad de tramos.

### Resumen de la ejecución

[CAPTURA: consola con la salida completa de `python -m unittest pruebas/test_algoritmos.py -v`, terminando en «Ran 9 tests … OK».]

[CAPTURA: interfaz web con la tabla plegable «Salida asignada a cada ambiente» desplegada (edificio pabellón, sin bloqueos).]

---

## 4. Dificultades y trabajo pendiente

### 4.1 Dificultades encontradas y soluciones

1. **Reconstrucción de la ruta en Dijkstra multifuente.** En el Dijkstra clásico se
   reconstruye el camino desde el destino hacia el origen y luego se invierte. En la versión
   multifuente la búsqueda parte de las salidas, por lo que no era evidente en qué sentido
   quedaba la ruta ni cómo saber a qué salida llegaba cada ambiente. Se resolvió notando que
   `previo[n]` apunta al nodo más cercano a la salida, de modo que seguir los predecesores
   desde el origen ya da la ruta en orden de evacuación. Además, se agregó el diccionario
   `salida_asignada`, que se hereda del nodo que relaja la arista.

2. **Entradas obsoletas en el heap.** `heapq` no permite disminuir la prioridad de un
   elemento ya insertado. Cuando se encuentra una distancia menor para un nodo se inserta
   una nueva entrada, y la antigua queda en el heap. Se aplicó **eliminación perezosa**: al
   extraer un nodo ya procesado, esa entrada simplemente se ignora (`continue`). Esto
   mantiene la complejidad O((V + E) log V).

3. **Aristas bloqueadas en ambos sentidos.** Como el grafo es no dirigido, cada arista está
   guardada dos veces en la lista de adyacencia (A→B y B→A). Si solo se elimina la
   dirección indicada por el usuario (`[PA, PB]`), la dirección `PB → PA` sigue disponible y
   el algoritmo podría usar un pasillo bloqueado. Se resolvió representando cada par
   bloqueado como `frozenset`, que no depende del orden, y construyendo un grafo nuevo sin
   esas aristas (el original no se modifica).

4. **Dibujo del plano en SVG.** Los nombres de los nodos se superponían con las líneas
   verticales y con los textos de las distancias, y algunos quedaban cortados en los bordes.
   Se resolvió calculando el `viewBox` a partir de las coordenadas de los nodos (con margen)
   y ubicando cada etiqueta arriba, abajo o a un costado según dónde tenga vecinos el nodo.
   Para que hacer clic en las aristas fuera fácil se agregó una línea invisible más gruesa
   encima de cada una.

5. **Puerto 5000 ocupado en macOS.** El servicio «Receptor AirPlay» usa el puerto 5000. Se
   permitió configurar el puerto con la variable de entorno `PUERTO` (por ejemplo,
   `PUERTO=5050 python app.py`), sin cambiar el valor por defecto.

### 4.2 Cronograma del trabajo pendiente

| Semana | Actividades |
|--------|-------------|
| **15** | Integrar `ambientes_sin_salida()` (DFS) al frontend: endpoint de validación y resaltado en el plano de los ambientes sin salida. Pruebas adicionales de DFS con varios bloqueos simultáneos. |
| **16** | Carga de planos desde archivos CSV (nodos y aristas) con validación del formato. Comparación experimental de tiempos de ejecución: Dijkstra multifuente frente a V ejecuciones de Dijkstra, y Dijkstra frente a BFS, con edificios generados de distintos tamaños. |
| **17** | Ampliación de la batería de pruebas, ajustes finales de la interfaz, redacción del informe final y preparación de la demostración. |

---

## Enlace del repositorio

GitHub: ______________________________________________
