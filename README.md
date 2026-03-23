# Maze Solver - Proyecto #2

Implementacion en Python para resolver laberintos con algoritmos de busqueda no informada e informada:

- BFS
- DFS
- Greedy Best-First Search
- A*

Incluye interfaz grafica con Pygame para visualizacion, comparacion y simulaciones.

## Requisitos

- Python 3.10+
- Dependencias de `requirements.txt`
  - Nota: se usa `pygame-ce` (compatible con versiones recientes de Python).

## Instalacion

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecutar la interfaz (Pygame)

Desde la raiz del proyecto:

```bash
python app/pygame_app.py
```

Opcionalmente puedes pasar un laberinto:

```bash
python app/pygame_app.py "/ruta/a/maze.txt"
```

## Funcionalidades clave

- Carga de laberinto `.txt` (o uso de `test_maze.txt`).
- Seleccion de algoritmo y heuristica.
- Animacion del proceso de exploracion.
- Metricas por corrida:
  - nodos visitados,
  - largo del camino,
  - tiempo de ejecucion,
  - branching factor promedio y efectivo.
- Comparacion entre algoritmos.
- Simulaciones con inicios aleatorios.
- Exportacion de resultados (CSV/JSON).

## Flujo de la UI (menu + ejecucion)

La interfaz ahora funciona en escenas:

1. **Menu previo (retro arcade):**
   - Configuras algoritmo, heuristica, inicio, velocidad, corridas de simulacion y modo comparativo.
   - Presionas `ENTER` para iniciar.
2. **Escena de resolucion:**
   - Se visualiza el laberinto siendo resuelto en tiempo real.
3. **Escena de resultado:**
   - Muestra metricas y opciones para volver al menu o exportar.

## Controles en la UI

- **En menu**
  - `UP/DOWN`: seleccionar ajuste
  - `LEFT/RIGHT`: cambiar valor del ajuste seleccionado
  - `ENTER`: iniciar resolucion con la configuracion actual
  - `R`: correr simulacion aleatoria
  - `E`: exportar resultados
  - `ESC`: salir
- **En resultado**
  - `M`: volver al menu y probar otra configuracion
  - `E`: exportar resultados
  - `Q`: salir
  - `ESC`: volver al menu

## Formato del laberinto

- `0` camino libre
- `1` pared
- `2` punto de partida
- `3` salida

Se respeta la jerarquia de movimientos: Arriba, Derecha, Abajo, Izquierda.

