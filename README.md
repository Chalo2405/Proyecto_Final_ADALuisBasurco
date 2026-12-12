# Evacúa Ya

**Sistema de cálculo de rutas de evacuación en edificios**
Proyecto final del curso de Análisis y Diseño de Algoritmos.

Dado el plano de un edificio, modelado como un **grafo no dirigido y ponderado** (vértices =
aulas, pasillos, escaleras, hall y salidas; aristas = conexiones con su distancia en metros),
el sistema determina para cada ambiente la **ruta más corta hacia la salida más cercana** y la
**recalcula** cuando un pasillo o una escalera queda bloqueado.

**Aplicación publicada:** <https://evacua-ya.vercel.app>

## Algoritmos implementados

Todos están implementados desde cero. De la librería estándar solo se usan `heapq` (cola de
prioridad) y `collections.deque` (cola).

| Algoritmo | Archivo | Para qué sirve | Estrategia | Complejidad |
|-----------|---------|----------------|------------|-------------|
| **Dijkstra multifuente** (principal) | `algoritmos/dijkstra.py` | Salida más cercana, distancia y ruta de **todos** los ambientes en una sola ejecución | Greedy (voraz) | O((V+E) log V) |
| Dijkstra por ambiente | `algoritmos/dijkstra.py` | La forma directa: un Dijkstra por cada ambiente. Se usa para comparar rendimiento | Greedy | O(V·(V+E) log V) |
| BFS multifuente | `algoritmos/bfs.py` | Ruta con **menos tramos** (criterio alternativo, ignora los metros) | Recorrido por niveles | O(V+E) |
| DFS iterativo | `algoritmos/dfs.py` | **Validación**: qué ambientes quedan sin ninguna salida | Recorrido en profundidad | O(V+E) |

## Funcionalidades

- Plano del edificio en SVG, al estilo de los planos «Usted está aquí»: clic en un ambiente para
  elegir el origen y clic en una conexión para bloquearla o desbloquearla.
- Ruta resaltada como señal de evacuación, con distancia, tiempo estimado caminando y salida.
- **Recálculo automático** al bloquear o desbloquear una conexión.
- Comparación Dijkstra vs BFS en cada consulta.
- **Validación con DFS en vivo**: los ambientes que quedan sin salida se marcan en rojo.
- Tabla con la salida asignada a cada ambiente (una sola ejecución de Dijkstra multifuente).
- **Carga de planos desde CSV**, desde la página o desde la carpeta `datos/`, con validación
  (por ejemplo, rechaza distancias negativas porque Dijkstra exige pesos no negativos).
- Vista **Rendimiento de los algoritmos**: gráficos y tablas con los tiempos medidos.

## Requisitos

- Python 3.8 o superior
- Flask (única dependencia externa)
- Un navegador web (la interfaz no usa internet ni CDN)

## Instalación

```bash
pip install -r requirements.txt
```

(Opcional) con un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate      # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecución

```bash
python app.py
```

Luego abrir <http://127.0.0.1:5000> en el navegador.

> **Nota para macOS:** el puerto 5000 suele estar ocupado por el «Receptor AirPlay».
> En ese caso: `PUERTO=5050 python app.py` y abrir <http://127.0.0.1:5050>.

## Despliegue en la nube (Vercel)

La aplicación está publicada en <https://evacua-ya.vercel.app>. Vercel importa el objeto
`app` de `app.py` y lo atiende como una función serverless de Python; `requirements.txt`
indica la dependencia (Flask) y `.vercelignore` excluye el entorno virtual.

Para volver a publicarla después de un cambio:

```bash
npx vercel login          # solo la primera vez
npx vercel deploy --prod
```

En Vercel el disco del proyecto es de solo lectura: los planos que se suben por CSV se
guardan en `/tmp` y duran mientras la instancia del servidor siga activa. Los edificios de
la carpeta `datos/` están siempre disponibles.

## Pruebas

```bash
python -m unittest discover -s pruebas -v     # 27 pruebas unitarias (algoritmos + API)
python pruebas/ejecutar_pruebas.py             # 10 pruebas de funcionamiento, en formato legible
```

Incluyen recálculos con 3, 4 y 5 pasillos bloqueados a la vez y edificios sintéticos de hasta
2 000 nodos con el 5 % de sus conexiones bloqueadas al azar.

## Análisis experimental

```bash
python experimentos/medir_tiempos.py
```

Genera edificios sintéticos de 100 a 20 000 nodos (`experimentos/generador.py`, con semilla
fija para que sean reproducibles), mide cada algoritmo (mediana de varias ejecuciones) y guarda
los resultados en `experimentos/resultados/` (`tiempos.json` y `tiempos.csv`). La página
también puede repetir la medición en el equipo donde se ejecuta.

Resultados obtenidos (milisegundos):

| V (nodos) | E (aristas) | Multifuente | Por ambiente | Veces más rápido | BFS | DFS |
|----------:|------------:|------------:|-------------:|-----------------:|----:|----:|
| 99 | 100 | 0.07 | 1.39 | 19.7 | 0.03 | 0.03 |
| 486 | 499 | 0.36 | 37.09 | 102.2 | 0.16 | 0.16 |
| 963 | 994 | 0.72 | 152.81 | 212.2 | 0.32 | 0.30 |
| 1 915 | 1 984 | 1.55 | 662.87 | 427.1 | 0.70 | 0.61 |
| 4 758 | 4 939 | 4.09 | 4 387.47 | 1 072.4 | 1.67 | 1.60 |
| 9 498 | 9 861 | 8.66 | — | — | 3.46 | 3.17 |
| 18 963 | 19 676 | 17.48 | — | — | 7.08 | 6.55 |

- El tiempo de **Dijkstra multifuente** crece casi en proporción al tamaño (≈ V^1.05), como
  predice O((V+E) log V) cuando E ≈ V.
- **Dijkstra por ambiente** crece casi de forma cuadrática (≈ V^2.08): repite V veces un
  recorrido completo. Con ~4 800 nodos ya es más de 1 000 veces más lento, y en todas las
  mediciones ambos dan **exactamente las mismas distancias**.
- **BFS y DFS** son los más rápidos (O(V+E), sin cola de prioridad), pero BFS minimiza tramos y
  no metros, por eso no sirve como criterio principal.

## Estructura del proyecto

```
evacua-ya/
├── app.py                         # Servidor Flask y endpoints
├── requirements.txt               # Solo: flask
├── algoritmos/
│   ├── grafo.py                   # Clase Grafo (lista de adyacencia), carga JSON y CSV
│   ├── dijkstra.py                # Dijkstra multifuente, reconstrucción de ruta y Dijkstra por ambiente
│   ├── bfs.py                     # Ruta con menos tramos
│   └── dfs.py                     # Ambientes sin salida
├── datos/
│   ├── ejemplo_propuesta.json     # Grafo pequeño de la propuesta (7 nodos)
│   ├── edificio_pabellon.json     # Pabellón de 2 pisos (25 nodos)
│   ├── biblioteca_central_nodos.csv    # Biblioteca de 3 pisos en CSV (33 nodos)
│   └── biblioteca_central_aristas.csv
├── experimentos/
│   ├── generador.py               # Edificios sintéticos de cualquier tamaño
│   ├── medir_tiempos.py           # Medición de tiempos y comparación con la teoría
│   └── resultados/                # tiempos.json y tiempos.csv
├── pruebas/
│   ├── test_algoritmos.py         # Pruebas unitarias de los algoritmos
│   ├── test_api.py                # Pruebas de los endpoints
│   └── ejecutar_pruebas.py        # Pruebas legibles en consola
├── templates/index.html
└── static/
    ├── styles.css
    ├── app.js                     # Vista de rutas
    └── rendimiento.js             # Vista de rendimiento (gráficos SVG)
```

## API

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/edificios` | Edificios disponibles (JSON y CSV) |
| GET | `/api/edificio/<id>` | Nodos y aristas para dibujar el plano |
| POST | `/api/ruta` | `{edificio, origen, bloqueadas, criterio}` → ruta, comparación Dijkstra/BFS, tabla y ambientes sin salida |
| POST | `/api/validacion` | `{edificio, bloqueadas}` → ambientes sin salida (DFS) |
| POST | `/api/cargar_csv` | Formulario con `nombre`, `nodos` y `aristas` (archivos CSV) |
| GET / POST | `/api/experimentos` | Resultados guardados / medir de nuevo |

## Formato de los datos

**JSON** (un archivo):

```json
{
  "nombre": "...",
  "velocidad_caminata": 1.2,
  "nodos": [{"id": "A101", "nombre": "Aula 101", "tipo": "aula", "piso": 1, "x": 120, "y": 80}],
  "aristas": [{"origen": "A101", "destino": "PA", "distancia": 5}]
}
```

**CSV** (dos archivos, `<nombre>_nodos.csv` y `<nombre>_aristas.csv`):

```
id,nombre,tipo,piso,x,y              origen,destino,distancia
A101,Aula 101,aula,1,120,80          A101,PA,5
PA,Pasillo A,pasillo,1,280,80        PA,SE,6
SE,Salida,salida,1,420,80
```

`tipo` puede ser `aula`, `pasillo`, `escalera`, `hall` o `salida`. Las coordenadas `x`, `y`
solo se usan para dibujar el plano. Las distancias deben ser no negativas.
