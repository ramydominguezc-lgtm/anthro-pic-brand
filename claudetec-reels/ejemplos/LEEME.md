# Ejemplos de brief

Todo el texto de estos briefs es **inventado** para probar el motor. Las
fechas, horarios, lugares, cupos, nombres de equipos y premios no son reales
ni están confirmados por ClaudeTec. Ningún ejemplo pone una frase en boca de
una persona real.

| Archivo | Qué prueba | Escenas |
|---|---|---|
| `01-convocatoria-staff.json` | Convocatoria de staff (greige) | titular → foto → notificaciones → cierre |
| `02-buenas-practicas-prompts.json` | Tips de prompts (lavanda) | trazo (lazo) → código (terminal) → titular con fundido → cierre |
| `03-hackathon.json` | Aviso de hackathon (marfil) | código (terminal, sin título) → foto → trazo (círculo) → cierre |
| `04-taller-jueves.json` | Aviso de taller (salvia) | foto vertical de Monterrey → titular a la izquierda → código plano con fundido → cierre |

Fotos: Unsplash, citadas desde `claudetec-posts/assets/fotos/libres/` (los
créditos están en el `FUENTES.md` de esa carpeta). Las personas de las fotos
no tienen relación con ClaudeTec: no usar en una pieza real como si fueran
miembros del grupo.

Los renders y sus hojas de cuadros están en `../pruebas/`. En las hojas, las
líneas rojas punteadas marcan la zona segura de Reels (no salen en el MP4).

Para hacer uno nuevo: copia el que más se parezca, cambia textos y duraciones,
y corre

```
python3 scripts/reel.py ejemplos/mi-brief.json pruebas/mi-reel.mp4 --preview
python3 scripts/reel.py ejemplos/mi-brief.json pruebas/mi-reel.mp4
python3 scripts/revisar_reel.py ejemplos/mi-brief.json pruebas/mi-reel.mp4
```
