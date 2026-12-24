# Pendientes y decisiones abiertas

Lista viva. Se actualiza en cada sesión: lo cerrado se tacha con su versión, lo
nuevo se añade arriba de su bloque. Última revisión: **24 de diciembre de 2026 · v2.19**

Tres estados: **Decisión de Ramses** (no se toca sin su visto bueno porque rompe
algo), **Bloqueado** (falta información que solo él tiene), **Listo para hacer**
(no rompe nada, solo falta tiempo).

---

## Decisión de Ramses — rompen algo que ya funciona

| # | Qué | Por qué no se ha hecho |
|---|---|---|
| 1 | **Dónde vive el manual interactivo** | El PDF está hecho. La galería viva —piezas nuevas según se aprueban— pide un artifact, que es lo único que se actualiza sin reimprimir |
| 6 | **Logos arriba o abajo en reels** | El manual LiFE pide el logo del grupo arriba; la regla del 28-oct (`reglas-derivadas.md`, «En video y reels» §2) los pone abajo para no tapar a la gente. Conviene confirmarlo con el Líder de Portafolio. Mientras, se avisa al entregar un reel |

## Bloqueado — falta información que solo tiene Ramses

| # | Qué | Qué hace falta |
|---|---|---|
| 7 | **Bloque LiFE en los carruseles** | Que el Líder de Portafolio confirme el uso. Los aprobados lo llevan en portada y cierre |

## Listo para hacer — no rompe nada

| # | Qué | Nota |
|---|---|---|
| 8 | **Código y encargos de los carruseles aprobados** | Los dibujos nuevos de diciembre de 2026 se hicieron fuera de este repositorio. Falta traerlos a `claudetec-posts/` para poder rearmar las láminas |
| 4 | **Subir el ZIP a Claude web** | Ya está armado: `anthro-pic-brand-2026-09-17.zip` en el escritorio, 14.75 MB. Solo falta arrastrarlo |
| 5 | **Montar el Brand Kit en Canva** | Son pasos manuales dentro de Canva, ~40 min. El paquete de subida lo arma `scripts/preparar_canva.py` y el procedimiento está en `references/guia-canva.md` |

---

## Cerrado

- ~~Rediseño de las láminas de carrusel~~ · v2.19: diez carruseles reales aprobados.
  Lo aprendido, en `references/carruseles-aprobados.md`
- ~~Logo LiFE~~ · v2.18 — los originales llegaron con el módulo LiFE, en
  `assets/life/logos/`: negro y blanco con la flor a color (los aceptados) y
  las versiones mono, más los del Tec
- ~~Las tres skills sin copia de seguridad~~ · v2.15 — las tres en GitHub,
  privadas, bajo `ramydominguezc-lgtm`. Tres repositorios y no uno porque se
  instalan por separado y `git init` se hizo **en la carpeta de trabajo**: así
  no hay copia que se desincronice ni junción que rehacer
- ~~Qué hacer con las piezas de ejemplo y la inspiración~~ · v2.15 — fuera del
  ZIP, dentro del repositorio. Se comprobó que **ningún paso del flujo las
  abre**: `manual_pdf.py` las lee solo para las miniaturas del PDF, y
  `referencias/inspiracion/` no la lee ningún script
- ~~Veredicto de la tanda 02~~ · v2.15 — dado. 01, 02, 04, 05 y 09 aprobadas
  tal cual; 03 y 10 aprobadas con corrección; 06, 07 y 08 rehechas y a la
  espera de confirmación (fila 1)
- ~~Qué pixel usar para titular~~ · v2.15 — **Press Start 2P**. Pixelify Sans
  fuera por ilegible: redondea la esquina y la `D` se lee `O`. No se vuelve a
  proponer una pixel de esquina redondeada
- ~~Qué tramas de fondo se quedan vivas~~ · v2.13 — las once, cerradas. No se
  vuelve a preguntar
- ~~Más colores en la paleta~~ · v2.13 — cerrada. Celeste, verde claro y lila
  como principales; azul y verde como contrapartes fuertes. No se añaden más
- ~~La sombra acotada de `capas.css`~~ · v2.13 — **aprobada por Ramses.** Ya no
  es excepción a debate: es regla. Anotada en `capas.css` y en `capas.md`
- ~~Permiso de las fotos de Conecta Tec~~ · v2.13 — concedido. Anotado en
  `assets/fotos/LEEME.md`
- ~~Las seis versiones de patrocinio~~ · v2.13 — entregadas; los archivos se
  retiraron de `salida/`
- ~~Material real para el primer collage~~ · v2.13 — no hace falta: la
  herramienta está probada y la receta la escribe Ramses cuando toque
- ~~Corpus de `regresion.py` vacío~~ · v2.12 — se retiró el corpus de imágenes
  entero. Lo sustituye `references/veredictos.md`
- ~~Conectar con las skills de animaciones~~ · v2.12 — puente
  `scripts/clawd_biblioteca.py` y referencias cruzadas en las tres
- ~~`flags.json` de la bandera~~ · la animación existe y está aprobada en
  `clawd-biblioteca`
- ~~Contexto de ClaudeTec~~ · v2.6 — en `references/claudetec.md`
- ~~Las 14 láminas obsoletas~~ · v2.6 — su función en `laminas-carrusel.md`
- ~~WebP en la biblioteca~~ · v2.4 — solo PNG y SVG
