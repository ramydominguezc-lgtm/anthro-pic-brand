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
| `05-ganadores-reto.json` | Ganadores de un reto (marfil), **Clawd con confeti** bajo el titular | titular + Clawd → notificaciones (podio) → foto 09 con píldora → cierre |
| `06-tip-claude-code-plan.json` | Tip de Claude Code (azul, cierre en tinta con LiFE blanco), sin Clawd | trazo (círculo) → código (terminal con título) → titular con fundido → cierre |
| `07-voluntariado-feria.json` | Convocatoria a voluntariado (crema), **Clawd con bandera** parado en la primera tarjeta | titular a la izquierda → notificaciones + Clawd en repisa → foto 07 con píldora → cierre |
| `08-bienvenida-enero.json` | Bienvenida de enero (salvia), **Clawd caminando** bajo el titular | foto 04 con píldora → titular + Clawd → notificaciones con fundido → cierre |
| `09-resumen-semestre.json` | Resumen del semestre en datos (greige), sin Clawd | titular → trazo (lazo) → notificaciones con cifras marcadas «ejemplo» → cierre |

### Reels de 45 s (10–17)

| Archivo | Qué prueba | Escenas |
|---|---|---|
| `10-navidad-lo-que-construimos.json` | Fin de año (azul con nieve, cierre en tinta), **Clawd caminando con gorro** | titular → camino (el año en 4 momentos) → código → foto 09 → ventana con clip → trazo → titular + Clawd → cierre |
| `11-navidad-vacaciones-ritmo.json` | Ideas de vacaciones (arcilla con nieve), **Clawd con gorro** solo en la apertura | titular + Clawd → camino en modo lista → código plano → foto 13 → trazo → ventana con foto 03 → titular → cierre |
| `12-ciencia-leer-paper.json` | Divulgación seria (crema), sin Clawd | trazo → **pasos** (4) → código plano → lista → foto 08 → titular en tinta → cierre |
| `13-ciencia-ventana-contexto.json` | Explicación de un concepto (greige y azul), sin Clawd | titular → **pila** → trazo → código plano → pila con desborde → titular con fundido → lista → cierre |
| `14-guia-proyecto-final-claude-code.json` | Guía de 4 pasos (lavanda), sin Clawd | titular a la izquierda → **pasos** (4) → código → ventana con clip de terminal → trazo → foto 12 → cierre |
| `15-guia-5-habitos-estudiar.json` | Guía de 5 hábitos (crema), sin Clawd | trazo → **carpetas** (5, con nivel) → código plano → foto 01 → titular → cierre |
| `16-comunidad-hackathon-invierno.json` | Evento (greige), **Clawd con bandera** en apertura y cierre | titular + Clawd → **camino** (agenda) → ventana con clip → notificaciones → código → trazo → foto 02 → cierre + Clawd |
| `17-comunidad-staff-enero.json` | Convocatoria (salvia), **Clawd caminando** en titular y cierre | foto 11 → titular + Clawd → **carpetas** (4 áreas) → lista → ventana con clip → trazo → cierre + Clawd |

Todo lo de 10–17 es de ejemplo: fechas, horarios, cupos, cifras, áreas y lugares
(cada brief lo dice en `notas` y el copy lo marca donde aparece un dato). Los
clips son los de prueba de `claudetec-posts/assets/videos-prueba/`.

En los cortos, Clawd va solo en 05, 07 y 08 (ganadores, comunidad, bienvenida); el tip de
Claude Code y la pieza de datos no lo llevan, como en el feed de Claude. Las
cifras, equipos, fechas y puestos de 05–09 son de ejemplo (cada brief lo dice en
`notas`; en 09 el propio copy lo marca).

Los renders de `pruebas/` llevan el bloque LiFE, que no está en el repo: se
pasa con `--life /ruta/a/life-ge_negro_flor-color.png`.

Fotos: Unsplash, citadas desde `claudetec-posts/assets/fotos/libres/` (los
créditos están en el `FUENTES.md` de esa carpeta). Las personas de las fotos
no tienen relación con ClaudeTec: no usar en una pieza real como si fueran
miembros del grupo.

Los renders y sus hojas de cuadros están en `../pruebas/`. En las hojas, las
líneas rojas punteadas marcan la zona segura de Reels (no salen en el MP4).

Para hacer uno nuevo: copia el que más se parezca, cambia textos y duraciones,
y corre

```
python3 scripts/reel.py ejemplos/mi-brief.json pruebas/mi-reel.mp4 --preview --life <ruta LiFE>
python3 scripts/reel.py ejemplos/mi-brief.json pruebas/mi-reel.mp4 --life <ruta LiFE>
python3 scripts/revisar_reel.py ejemplos/mi-brief.json pruebas/mi-reel.mp4 --life <ruta LiFE>
```
