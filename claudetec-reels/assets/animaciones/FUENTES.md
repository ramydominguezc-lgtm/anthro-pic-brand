# Animaciones de pixel art

Salen de la skill **clawd-animaciones de ClaudeTec** (pedidos hechos por el grupo, dic 2026):
son material propio del grupo, no de Anthropic. Aquí solo se copian las que usan las piezas
de `pruebas/animaciones-pixel/`, bajadas a 1 px por celda (sin pérdida: el motor comprueba
que al volver a subirlas quedan idénticas) con su secuencia y ritmo de la hoja CSS original.

| Carpeta | Pedido de origen | Celdas | Celda original | Ciclo | Cuadro de la lámina fija |
|---|---|---|---|---|---|
| `laboratorio-microscopio/` | `laboratorio-microscopio` (pizarrón que se escribe solo, microscopio, monitor con células) | 128×72 | 9 px | 7.68 s | 30 (pizarrón completo) |
| `cohete/` | `cohete` (cuenta, despegue y regreso) | 48×60 | 12 px | 6.24 s | 42 |
| `sobre/` | `sobre` (se abre y sale la carta) | 48×50 | 12 px | 4.80 s | 22 |
| `reloj/` | `reloj` (reloj de arena que se voltea) | 41×41 | 14 px | 3.84 s | 33 |
| `lupa/` | `lupa` (recorre la hoja y encuentra la línea) | 64×52 | 10 px | 4.80 s | 27 |
| `foco/` | `foco` (se prende) | 48×40 | 12 px | 4.80 s | 6 |
| `check/` | `check` (círculo que se dibuja y palomita) | 45×45 | 14 px | 4.64 s | 18 |

Se regeneran (o se agrega otra) con
`python3 claudetec-posts/scripts/preparar_animacion.py <pedido>/fotogramas <nombre> --representativo N`,
que escribe la carpeta en las dos skills. El personaje `cientifico` de esos pedidos no se usa
(no es Clawd y no gustó).
