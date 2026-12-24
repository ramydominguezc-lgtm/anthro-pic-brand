"""Lámina `vacante`: convocatorias de puestos (coordinaciones, staff, voluntariado) en cinco
direcciones de diseño, cada una con sus cuatro partes de carrusel.

No se corre solo: `laminas.py` lo carga la primera vez que un encargo pide el tipo `vacante`.
Sale de la convocatoria de directores (dic 2026): la versión con `notificaciones`, `tareas` y
`diagonal` se veía simple. Aquí cada lámina cuenta una escena completa con el lenguaje de Claude
que Ramses eligió en el top 10 y en la comparativa de demos: foto real a sangre con tarjetas de
UI encima, conversación de claude.ai con la caja del prompt en foco, antes y después con
flechas a mano, texto con marcatexto y llaves, y tarjetas con pestaña apiladas en diagonal.

    {"tipo": "vacante", "diseno": "foto", "parte": "puesto", "titulo": "...", ...}

`diseno`:  foto, chat, antes_despues, anotado, expediente
`parte`:   portada, puesto, postula, cierre

Campos (todos opcionales salvo el titular; ver references/encargos.md):
    titulo, texto            titular serif con **clave** y bajada sans
    estado                   píldora «Convocatoria abierta · cierra el 18 de diciembre»
    puestos                  portada: [{nombre, resumen, icono}]
    puesto, descripcion      puesto: nombre del puesto y su frase
    tareas                   puesto: [{texto, icono, etiqueta}] (lo que hará, 3)
    rotulo                   «Qué harás»
    fecha, enlace, bio       postula y cierre: «18 de diciembre», «claudetec.com», «o el link en la bio»
    aviso                    cierre: el aviso del grupo
    foto, foco               diseño foto (y alguna otra parte)
    pregunta, respuesta      diseño chat
    antes                    diseño antes_despues: renglones de la hoja de antes
    notas                    notas a mano [{texto, a}] (a: índice de la tarea o parte a la que señala)
"""
import math, re

import laminas as LM
from laminas import (ancho, envolver_rico, ajustar_rico, ancho_linea, balancear, _titulo, _mezcla, _carpeta,
                     BLANCO, GRIS_UI, ESTADO)
from componer import CREMA, TINTA, MUTED, LINEA, NARANJA
from movimiento import prog, clamp
import laminas_codigo as LC
from flechas import conecta

TEJA = "#c96442"            # tinta naranja para notas a mano (más oscura que la del logo)
PAPEL = "#fbf8f1"
TILES = {"salvia": "#dbe7df", "azul": "#dce5ee", "lavanda": "#e4e0ef", "arena": "#f1e6cf", "rosa": "#f3dcd5"}

# iconos de línea propios, en un cuadro de 30 x 30 (como los de laminas.Lam.icono)
ICONOS = {
    "llave": "M20 3.5 a6.5 6.5 0 0 0 -6.4 8.4 L3.8 21.7 a2.6 2.6 0 0 0 3.7 3.7 L17.3 15.6 a6.5 6.5 0 0 0 "
             "8.4 -6.4 l-4.3 4.3 l-3.9 -1.2 l-1.2 -3.9 z",
    "codigo": "M10 8 L3 15 L10 22 M20 8 L27 15 L20 22 M17.5 5 L12.5 25",
    "soporte": "M5 18 v-3 a10 10 0 0 1 20 0 v3 M4.5 16.5 h4.5 v8 h-4.5 z M21 16.5 h4.5 v8 h-4.5 z "
               "M23.2 24.5 c0 2.6 -2.8 3.6 -7 3.6",
    "hoja": "M6 25 C5 13 12 5 26 4 C27 17 19 25 7 25 z M6 25 L18 13",
    "brote": "M15 28 V16 M15 16 C15 10 11 7 4.5 7 C4.5 13 8.5 16 15 16 z M15 13 C15 7 19 4 25.5 4 "
             "C25.5 10 21.5 13 15 13 z",
    "grafica": "M3 27 H27 M7 27 V19 M13 27 V12 M19 27 V16 M25 27 V6",
    "maletin": "M4 10 h22 a2 2 0 0 1 2 2 v12 a2 2 0 0 1 -2 2 h-22 a2 2 0 0 1 -2 -2 v-12 a2 2 0 0 1 2 -2 z "
               "M11 10 v-3 a2 2 0 0 1 2 -2 h4 a2 2 0 0 1 2 2 v3 M2 17 h26",
    "enlace": "M13 17 a5 5 0 0 0 7.1 0 l4.3 -4.3 a5 5 0 0 0 -7.1 -7.1 l-1.6 1.6 M17 13 a5 5 0 0 0 -7.1 0 "
              "l-4.3 4.3 a5 5 0 0 0 7.1 7.1 l1.6 -1.6",
    "chispa": "M15 3 V9 M15 21 V27 M3 15 H9 M21 15 H27 M6.5 6.5 L10.5 10.5 M19.5 19.5 L23.5 23.5 "
              "M23.5 6.5 L19.5 10.5 M10.5 19.5 L6.5 23.5",
    "mas": "M15 6 V24 M6 15 H24",
}


def icono(L, nombre, x, y, s=30, color=TINTA, sw=2.6):
    if nombre in ICONOS:
        L.camino(ICONOS[nombre], color, sw * 30 / s if s < 30 else sw,
                 extra=f' transform="translate({x:.1f},{y:.1f}) scale({s / 30:.3f})"')
    else:
        L.icono(nombre, x, y, s, color, sw)


# ---------------------------------------------------------------- color en acentos e iconos ilustrados
# Convocatoria v5 (24 dic 2026). Ramses: "los veo muy pastel... muy apagado, le falta más contraste",
# pero "el fondo crema, ese sí quiero que esté así": el color va en lugares específicos (chips,
# marcatexto en la palabra clave, hojas de color detrás de las tarjetas, sellos) y en iconos
# ilustrados a color, nunca en el fondo. Y "un icono que no sea genérico": los iconos de las tareas y
# de los puestos son ilustraciones con contorno tinta y colores planos (lienzo de 64 x 64), no line art.

_T, _W = TINTA, "#ffffff"
VIVOS = {"azul": "#5b9be0", "salvia": "#5fae76", "lavanda": "#a48be8", "arena": "#f5bd3d",
         "rosa": "#f3a48e", "coral": "#e2734f"}
# hojas de color detrás de tarjetas y chips: con presencia, sin llegar al vivo de los iconos
HOJAS = {"azul": "#a9c9f0", "salvia": "#a8d8b4", "lavanda": "#cbbdf4", "arena": "#f8d77f", "rosa": "#f7c3b2"}
# marcatexto: más presente que los pastel de antes (LC.MARCAS)
MARCAS_V = {"azul": "#bfd8f6", "salvia": "#bfe6c8", "lavanda": "#dcd2f8", "arena": "#fbe18f", "rosa": "#f9cfc1"}
_A, _V, _L, _O, _N = VIVOS["azul"], VIVOS["salvia"], VIVOS["lavanda"], VIVOS["arena"], VIVOS["coral"]
_S = f'stroke="{_T}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"'
ILUSTRADOS = {
    # tecnología
    "codigo": f'<rect x="6" y="9" width="46" height="36" rx="6" fill="{_T}" {_S}/><path d="M6 19V15a6 6 0 0 1 6-6h34a6 6 0 0 1 6 6v4z" fill="{_A}" {_S}/><path d="M14 27l6 5-6 5" fill="none" stroke="{_O}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M26 38h9" stroke="{_W}" stroke-width="3.6" stroke-linecap="round"/><path d="M29 45v5q0 6 7 6h7" fill="none" {_S}/><rect x="43" y="49" width="10" height="13" rx="3" fill="{_N}" {_S}/><path d="M53 53h6M53 59h6" {_S}/>',
    "llave": f'<path d="M22 4l8 14 8-14" fill="none" stroke="{_N}" stroke-width="5"/><rect x="8" y="16" width="42" height="40" rx="7" fill="{_W}" {_S}/><rect x="23" y="13" width="12" height="7" rx="2" fill="{_O}" {_S}/><circle cx="21" cy="33" r="6" fill="{_L}" {_S}/><path d="M12 47q9-10 18 0" fill="{_L}" {_S}/><path d="M35 30h9M35 37h6" {_S}/><circle cx="45" cy="46" r="7" fill="{_O}" {_S}/><path d="M50 51l9 9M55 56l3-3" fill="none" {_S}/>',
    "web": f'<rect x="5" y="8" width="54" height="44" rx="6" fill="{_W}" {_S}/><path d="M5 19v-5a6 6 0 0 1 6-6h42a6 6 0 0 1 6 6v5z" fill="{_L}" {_S}/><rect x="12" y="26" width="17" height="18" rx="2" fill="{_O}" {_S}/><rect x="35" y="26" width="17" height="7" rx="2" fill="{_A}" {_S}/><g transform="rotate(14 46 50)"><rect x="36" y="42" width="21" height="13" rx="3" fill="{_N}" {_S}/></g>',
    "soporte": f'<path d="M20 28L58 6v40z" fill="{_O}" opacity=".75"/><rect x="4" y="24" width="38" height="24" rx="6" fill="{_A}" {_S}/><circle cx="29" cy="36" r="8" fill="{_W}" {_S}/><circle cx="29" cy="36" r="2.6" fill="{_T}"/><path d="M10 32h6M10 38h6M12 48v7M34 48v7" {_S}/><path d="M50 22v8M46 26h8" stroke="{_T}" stroke-width="2.8" stroke-linecap="round"/>',
    # sostenibilidad
    "planta": f'<path d="M32 48V24" {_S}/><path d="M32 32C17 33 10 25 9 12c14 0 23 6 23 20z" fill="{_V}" {_S}/><path d="M32 27c0-12 8-18 22-18 0 12-8 19-22 18z" fill="{_V}" {_S}/><path d="M6 57c4-9 14-11 26-11s22 2 26 11z" fill="#9a6748" {_S}/>',
    "vaso": f'<path d="M14 20h34l-4 38a4 4 0 0 1-4 3H22a4 4 0 0 1-4-3z" fill="{_W}" {_S}/><path d="M16 33h30l-2 15H18z" fill="{_V}" {_S}/><rect x="11" y="12" width="40" height="9" rx="4" fill="{_N}" {_S}/><path d="M34 12L39 2h8" fill="none" {_S}/><path d="M26 45q-1-9 11-9 0 10-11 9zM24 47l6-6" fill="{_W}" {_S}/>',
    "hoja": f'<path d="M20 60c-8 0-10-9-7-17 2-6-1-10 1-16 2-7 15-9 19-1 4 9-1 14-2 20-1 8-3 14-11 14z" fill="{_V}" {_S}/><path d="M20 54V32M20 42l6-5M20 47l-4-4" fill="none" stroke="{_W}" stroke-width="2.6" stroke-linecap="round"/><ellipse cx="14" cy="13" rx="4.5" ry="6" fill="{_O}" {_S}/><ellipse cx="25" cy="10" rx="4" ry="5.4" fill="{_O}" {_S}/><ellipse cx="35" cy="14" rx="3.6" ry="4.8" fill="{_O}" {_S}/><path d="M51 30v20M44 43l7 7 7-7" fill="none" {_S}/>',
    "brote": f'<path d="M32 36V18" {_S}/><path d="M32 22C20 24 14 17 14 7c12-1 18 5 18 15z" fill="{_V}" {_S}/><path d="M32 26c1-10 8-14 18-13 0 9-7 15-18 13z" fill="{_O}" {_S}/><rect x="16" y="35" width="32" height="24" rx="5" fill="{_L}" {_S}/><rect x="25" y="42" width="14" height="10" rx="2" fill="{_W}" {_S}/><path d="M16 42H8M16 52H8M48 42h8M48 52h8" {_S}/>',
    "grafica": f'<path d="M6 26h10l18-12v36L16 38H6z" fill="{_N}" {_S}/><path d="M12 38l4 16h8l-4-14" fill="{_W}" {_S}/><rect x="40" y="33" width="6" height="12" rx="1.5" fill="{_A}" {_S}/><rect x="48" y="24" width="6" height="21" rx="1.5" fill="{_O}" {_S}/><rect x="56" y="13" width="6" height="32" rx="1.5" fill="{_V}" {_S}/>',
    # postulación
    "enlace": f'<rect x="12" y="3" width="32" height="58" rx="7" fill="{_W}" {_S}/><circle cx="28" cy="19" r="7" fill="{_N}" {_S}/><path d="M20 32h16" {_S}/><rect x="18" y="38" width="36" height="13" rx="6.5" fill="{_A}" {_S}/><path d="M26 44.5h9M40 41l5 3.5-5 3.5" fill="none" stroke="{_W}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "calendario": f'<rect x="7" y="12" width="50" height="46" rx="7" fill="{_W}" {_S}/><path d="M7 26v-7a7 7 0 0 1 7-7h36a7 7 0 0 1 7 7v7z" fill="{_A}" {_S}/><path d="M20 6v11M44 6v11" {_S}/><rect x="15" y="33" width="9" height="8" rx="2" fill="{_T}" fill-opacity=".14"/><rect x="28" y="33" width="9" height="8" rx="2" fill="{_T}" fill-opacity=".14"/><rect x="15" y="45" width="9" height="8" rx="2" fill="{_T}" fill-opacity=".14"/><circle cx="45" cy="44" r="9" fill="{_O}" {_S}/><path d="M41 44l3 3 5-6" fill="none" {_S}/>',
    "globo": f'<circle cx="30" cy="32" r="24" fill="{_A}" {_S}/><path d="M14 20c6 2 8 7 5 11s1 8 6 9c3 1 3 6 1 9M36 9c-2 5 1 8 6 8s7 6 4 10 0 8 5 9" fill="{_V}" {_S}/><path d="M6 32h48M30 8c-9 9-9 39 0 48M30 8c9 9 9 39 0 48" fill="none" stroke="{_T}" stroke-width="2" stroke-opacity=".45"/><circle cx="50" cy="50" r="9" fill="{_O}" {_S}/><path d="M50 45v5l3 2" fill="none" {_S}/>',
    "maletin": f'<path d="M24 18v-5a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4v5" fill="none" {_S}/><rect x="6" y="18" width="52" height="38" rx="7" fill="{_O}" {_S}/><path d="M6 32h52" {_S}/><rect x="27" y="27" width="10" height="10" rx="2.5" fill="{_N}" {_S}/>',
    "chispa": f'<path d="M32 6c2 14 8 20 22 22-14 2-20 8-22 22-2-14-8-20-22-22 14-2 20-8 22-22z" fill="{_O}" {_S}/><circle cx="52" cy="52" r="5" fill="{_L}" {_S}/><circle cx="12" cy="50" r="3.5" fill="{_A}" {_S}/>',
}


def ilustrado(L, nombre, x, y, s=64):
    """Icono ilustrado (contorno tinta, colores planos) en un cuadro de s px."""
    L.capas.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({s / 64:.4f})">{ILUSTRADOS[nombre]}</g>')


def icono_v(L, nombre, x, y, s=30, color=TINTA, sw=2.6):
    """El ilustrado si lo hay; si no, el de línea."""
    if nombre in ILUSTRADOS:
        ilustrado(L, nombre, x, y, s)
    else:
        icono(L, nombre, x, y, s, color, sw)


def hoja_color(L, x, y, w_, h_, color="azul", giro=-2.5, rx=30):
    """Hoja de color detrás de una tarjeta (se pinta antes que la tarjeta), girada y sin sombra."""
    c = HOJAS.get(color, color)
    L.capas.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" rx="{rx}" fill="{c}" '
                   f'transform="rotate({giro} {x + w_ / 2:.1f} {y + h_ / 2:.1f})"/>')


def chip_color(L, x, y, txt, color="azul", px=24, icono_=None, alto=54, ancla="start", fuerte=False, ilus=True):
    """Chip relleno de color con el texto en tinta (y un icono ilustrado opcional; `ilus=False`, de
    línea, para no juntarlo con Clawd). Devuelve el ancho."""
    ic = alto - 16 if icono_ else 0
    tw = ancho(txt, "sans", 600 if fuerte else 500, px) + 48 + (ic + 10 if icono_ else 0)
    x0 = x - tw if ancla == "end" else x
    L.caja(x0, y, tw, alto, fill=HOJAS.get(color, color), rx=alto / 2, sombra=None)
    tx = x0 + 24
    if icono_ and ilus:
        icono_v(L, icono_, tx - 8, y + 8, ic)
        tx += ic + 2
    elif icono_:
        icono(L, icono_, tx - 4, y + alto * 0.26, alto * 0.48, TINTA, 2.4)
        tx += ic + 2
    L.plano(txt, tx, y + alto / 2 + px * 0.36, "sans", 600 if fuerte else 500, px, TINTA)
    return tw


def marca_clave(L, ctx, texto, y, px_max=86, px_min=56, max_l=3, ancho_max=None, color="arena", t0=None, x=None):
    """Marcatexto de color detrás de la palabra clave en negrita de un titular a la izquierda (se pinta
    ANTES que el titular, con la misma y y los mismos tamaños). Barre cuando termina el titular."""
    w, m = ctx["w"], ctx["m"]
    x = m if x is None else x
    px, ls = ajustar_rico(texto, "serif", ancho_max or (w - 2 * m), max_l, px_max, px_min)
    yb0 = y + px * 0.8
    c = MARCAS_V.get(color, color)
    for i, ln in enumerate(ls):
        neg = [j for j, (_, n) in enumerate(ln) if n]
        if not neg:
            continue
        a = x + ancho_linea(ln[:neg[0]], "serif", px) + (ancho(" ", "serif", 400, px) if neg[0] else 0)
        b = x + ancho_linea(ln[:neg[-1] + 1], "serif", px)
        if ln[neg[-1]][0][-1:] in ".,":
            b -= ancho(ln[neg[-1]][0][-1], "serif", 600, px)
        base = yb0 + i * px * 1.08
        caja = (a - 12, base - px * 0.9, b - a + 28, px * 1.2)
        with L.entra((0.9 if t0 is None else t0) + i * 0.15, 0.45, "barre", caja=caja):
            L.resaltador(a - 4, base - px * 0.7, b - a + 8, px * 0.86, c)


def sello(L, cx, cy, r, arriba, centro, abajo=None, color="azul", giro=-10, t0=0.0):
    """Sello redondo de color (como el de un expediente aprobado): texto en arco arriba, una cifra o
    palabra grande al centro y una línea corta abajo. Relleno de color, tinta encima."""
    c = HOJAS.get(color, color)
    uid = L._id("arco")
    ra = r - 30
    L.defs.append(f'<path id="{uid}" d="M{cx - ra:.1f} {cy:.1f} A{ra:.1f} {ra:.1f} 0 0 1 {cx + ra:.1f} {cy:.1f}"/>')
    with L.entra(t0, 0.4, "escala", centro=(cx, cy)):
        L.capas.append(f'<g transform="rotate({giro} {cx:.1f} {cy:.1f})">'
                       f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{c}"/>'
                       f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 12}" fill="none" stroke="{TINTA}" stroke-width="2.4" '
                       f'stroke-dasharray="2 7" stroke-linecap="round"/>'
                       f'<text font-family="{LM.NOMBRES["sans"]}" font-weight="600" font-size="{round(r * 0.2)}" '
                       f'fill="{TINTA}" letter-spacing="1.5" text-anchor="middle">'
                       f'<textPath href="#{uid}" startOffset="50%">{LM.escape(arriba)}</textPath></text>'
                       f'<text x="{cx:.1f}" y="{cy + r * 0.3:.1f}" font-family="{LM.NOMBRES["serif"]}" font-weight="500" '
                       f'font-size="{round(r * 0.72)}" fill="{TINTA}" text-anchor="middle" letter-spacing="-2">'
                       f'{LM.escape(centro)}</text>'
                       + (f'<text x="{cx:.1f}" y="{cy + r * 0.62:.1f}" font-family="{LM.NOMBRES["sans"]}" font-weight="500" '
                          f'font-size="{round(r * 0.17)}" fill="{TINTA}" text-anchor="middle">{LM.escape(abajo)}</text>'
                          if abajo else "")
                       + "</g>")


def credito_foto(L, txt, x_der, y_baj, px=17, vertical=False):
    """Crédito de una foto con licencia que lo pide (CC BY-SA): píldora tinta translúcida en la
    esquina de la foto, texto blanco. Con `vertical`, sube por el canto izquierdo: x_der es entonces
    el borde derecho de la píldora girada y y_baj su pie."""
    tw = ancho(txt, "sans", 500, px) + 28
    if vertical:
        L.capas.append(f'<g transform="rotate(-90 {x_der:.1f} {y_baj:.1f})">')
        L.caja(x_der, y_baj - 32, tw, 32, fill=TINTA, rx=16, sombra=None, opacidad=0.55)
        L.plano(txt, x_der + 14, y_baj - 10, "sans", 500, px, BLANCO)
        L.capas.append("</g>")
        return
    L.caja(x_der - tw, y_baj - 32, tw, 32, fill=TINTA, rx=16, sombra=None, opacidad=0.55)
    L.plano(txt, x_der - tw + 14, y_baj - 10, "sans", 500, px, BLANCO)


def nota_conecta(L, texto, x, y, objetivo, fondos, t0, evita=(), color=TEJA, px=27, ancho_max=240, ancla="start",
                 **kw):
    """Nota a mano y su flecha con `flechas.conecta`: la flecha nace en el borde de la caja del texto
    y llega de frente a la caja `objetivo`. y es la base de la primera línea."""
    lns = envolver_rico(texto, "sans", px, ancho_max, 500)
    wl = max(ancho_linea(ln, "sans", px, 500) for ln in lns)
    x0 = x - wl if ancla == "end" else x
    caja = (x0 - 4, y - px * 0.9, wl + 8, px * 1.22 * (len(lns) - 1) + px * 1.25)
    with L.entra(t0, 0.55, "dibuja"):
        conecta(L, caja, objetivo, fondos, evita=evita, color=color, lienzo=(L.w, L.h), **kw)
    with L.entra(t0 + 0.3, 0.4, "sube", dy=8):
        L.rico(lns, x, y, "sans", px, color, 1.22, tracking=0, peso=500, ancla=ancla)
    return caja


# ---------------------------------------------------------------- piezas comunes

def _fondo(L):
    m_ = re.search(r'fill="(#[0-9a-fA-F]{6})"', L.capas[0])
    return m_.group(1) if m_ else "#e3dad0"


def _tareas(lam):
    out = []
    for t in lam.get("tareas", []):
        out.append({"texto": t} if isinstance(t, str) else dict(t))
    return out


def logo_arriba(L, ctx, claro=True, x=None, ancla="start"):
    """Logo del grupo arriba: con bloque LiFE es el más grande (270 px). Devuelve la y de su base."""
    m = ctx["m"]
    w_ = 270 if ctx.get("life") else 220
    with L.fijo():
        a = L.logo("claudetec.svg" if claro else "claudetec--claro.svg", m if x is None else x, m * 0.62, w_, ancla=ancla)
    return m * 0.62 + a


def estado(L, txt, x, y, px=23, ancla="start", fill=BLANCO, t0=0.0):
    """Píldora de estado: punto verde de «abierta» y el texto. Devuelve el ancho."""
    tw = ancho(txt, "sans", 500, px) + 72
    x0 = x - tw if ancla == "end" else x
    with L.entra(t0, 0.45, "fade"):
        L.caja(x0, y, tw, 50, fill=fill, rx=25, sombra=None)
        L.capas.append(f'<circle cx="{x0 + 29:.1f}" cy="{y + 25:.1f}" r="7.5" fill="{ESTADO}"/>')
        L.plano(txt, x0 + 48, y + 33, "sans", 500, px, TINTA)
    return tw


def chip_abierta(L, x, y, txt="Abierta", px=22, ancla="end"):
    tw = ancho(txt, "sans", 500, px) + 58
    x0 = x - tw if ancla == "end" else x
    L.caja(x0, y, tw, 44, fill="#eef2ea", rx=22, sombra=None)
    L.capas.append(f'<circle cx="{x0 + 23:.1f}" cy="{y + 22:.1f}" r="6.5" fill="{ESTADO}"/>')
    L.plano(txt, x0 + 38, y + 30, "sans", 500, px, "#3f5a44")
    return tw


def tile(L, x, y, s, nombre, color="salvia", rx=None):
    """Cuadro de color pálido con un icono de línea (como el icono de una app o de un puesto)."""
    L.caja(x, y, s, s, fill=TILES.get(color, color), rx=rx or s * 0.26, sombra=None)
    if nombre in ILUSTRADOS:                    # v5: icono ilustrado a color, no de línea
        k = s * 0.76
        ilustrado(L, nombre, x + (s - k) / 2, y + (s - k) / 2, k)
        return
    k = s * 0.5
    icono(L, nombre, x + (s - k) / 2, y + (s - k) / 2, k, TINTA, 2.6)


def boton(L, x, y, txt, px=26, oscuro=True, presion=0.0, ancla="start", alto=64):
    tw = ancho(txt, "sans", 500, px) + 64
    x0 = x - tw if ancla == "end" else x
    L.caja(x0, y, tw, alto, fill=TINTA if oscuro else BLANCO, rx=alto / 2, sombra=None,
           stroke=None if oscuro else TINTA, sw=2)
    L.plano(txt, x0 + 32, y + alto / 2 + px * 0.36, "sans", 500, px, CREMA if oscuro else TINTA)
    if presion > 0:
        L.caja(x0, y, tw, alto, fill="#000", rx=alto / 2, sombra=None, opacidad=round(0.25 * presion, 3))
    return x0, tw


def titular(L, ctx, texto, y, px_max=86, px_min=56, max_l=3, ancla="start", ancho_max=None, ini=0.15, color=TINTA):
    """Titular serif palabra por palabra. Devuelve (base de la última línea + aire, px)."""
    with L.palabras(ini):
        yb, px = _titulo(L, ctx, texto, y, ancla=ancla, max_lineas=max_l, px_max=px_max, px_min=px_min,
                         ancho_max=ancho_max, color=color)
    return yb, px


def subraya_clave(L, ctx, texto, y, px_max=86, px_min=56, max_l=3, ancho_max=None, color=None, t0=None):
    """Subrayado a mano (naranja de las notas) bajo la palabra clave en negrita de un titular a la
    izquierda, puesto con `titular` en la misma y. Se dibuja cuando termina el titular."""
    w, m = ctx["w"], ctx["m"]
    px, ls = ajustar_rico(texto, "serif", ancho_max or (w - 2 * m), max_l, px_max, px_min)
    yb0 = y + px * 0.8
    with L.entra(L.ultimo + 0.05 if t0 is None else t0, 0.5, "dibuja"):
        for i, ln in enumerate(ls):
            neg = [j for j, (_, n) in enumerate(ln) if n]
            if not neg:
                continue
            a = m + ancho_linea(ln[:neg[0]], "serif", px) + (ancho(" ", "serif", 400, px) if neg[0] else 0)
            b = m + ancho_linea(ln[:neg[-1] + 1], "serif", px)
            if ln[neg[-1]][0][-1:] in ".,":
                b -= ancho(ln[neg[-1]][0][-1], "serif", 600, px)
            LC.subraya(L, a - 2, b + 6, yb0 + i * px * 1.08 + px * 0.2, color or TEJA, max(4, px * 0.06), semilla=i)


def alto_titular(ctx, texto, px_max=86, px_min=56, max_l=3, ancho_max=None):
    px, ls = ajustar_rico(texto, "serif", ancho_max or (ctx["w"] - 2 * ctx["m"]), max_l, px_max, px_min)
    return px * 1.08 * (len(ls) - 1) + px * 1.1, px


def bajada(L, ctx, texto, x, y, w_, px=30, t0=0.6, color=MUTED, ancla="start"):
    ls = envolver_rico(texto, "sans", px, w_)
    with L.entra(t0, 0.5, "sube"):
        return L.rico(ls, x, y + px * 0.8, "sans", px, color, 1.36, tracking=0, ancla=ancla) + px * 0.4


def aviso_pie(L, ctx, texto, t0, claro=True):
    """El aviso del grupo abajo a la izquierda (el bloque LiFE ocupa la esquina derecha)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    der = ctx.get("life_izq")
    ancho_a = w - 2 * m - (340 if ctx.get("life") else 0)
    ls = envolver_rico(texto, "sans", 21, ancho_a)
    x = (w - m) if der else m
    with L.entra(t0, 0.5, "fade"):
        L.rico(ls, x, h - m * 0.85 - 21 * 1.3 * (len(ls) - 1), "sans", 21, MUTED if claro else BLANCO, 1.3,
               tracking=0, ancla="end" if der else "start")


def flecha_desliza(L, x, y, t0, largo=120):
    with L.entra(t0, 0.55, "dibuja"):
        L.flecha_mano(x, y, largo, TINTA, 4)


def nota_mano(L, texto, x, y, desde, hasta, t0, giro=1, px=26, ancho_max=240, color=TINTA, ancla="start"):
    return LC.nota(L, texto, x, y, desde, hasta, t0, giro=giro, px=px, ancho_max=ancho_max, color=color, ancla=ancla)


def alto_fila(texto, w_, px):
    return len(envolver_rico(texto, "sans", px, w_))


def filas_tareas(L, x, y, w_, tareas, t0, px=28, sep=34, tile_s=58, colores=None, marca=None, paso=0.2,
                 estilo="tile"):
    """Las tareas del puesto: un cuadro con su icono y el texto sans. Devuelve la y final."""
    colores = colores or ["salvia", "azul", "arena"]
    for k, t in enumerate(tareas):
        ls = envolver_rico(t["texto"], "sans", px, w_ - tile_s - 28)
        alto = max(tile_s, px * 1.36 * len(ls) - px * 0.36 + px * 0.2)
        with L.entra(t0 + k * paso, 0.45, "sube", dy=12):
            if estilo == "check":
                L.capas.append(f'<circle cx="{x + tile_s / 2:.1f}" cy="{y + tile_s / 2:.1f}" r="{tile_s / 2 - 2:.1f}" '
                               f'fill="none" stroke="{TINTA}" stroke-width="2.4"/>')
                L.icono("check", x + tile_s * 0.2, y + tile_s * 0.2, tile_s * 0.6, NARANJA, 3.2)
            elif t.get("icono") in ILUSTRADOS:
                ilustrado(L, t["icono"], x - 2, y + (alto - tile_s - 4) / 2, tile_s + 4)
            else:
                tile(L, x, y, tile_s, t.get("icono", "check"), colores[k % len(colores)])
            yt = y + (alto - (px * 1.36 * (len(ls) - 1))) / 2 + px * 0.34
            L.rico(ls, x + tile_s + 28, yt, "sans", px, TINTA, 1.36, tracking=0)
        y += alto + sep
    return y - sep


def alto_tareas(w_, tareas, px=28, sep=34, tile_s=58):
    a = 0
    for t in tareas:
        ls = envolver_rico(t["texto"], "sans", px, w_ - tile_s - 28)
        a += max(tile_s, px * 1.36 * len(ls) - px * 0.36 + px * 0.2) + sep
    return a - sep


def cabecera_puesto(L, x, y, w_, nombre, sub, icono_, color="salvia", chip="Abierta", px=36, tile_s=76):
    """Cabecera de una ficha de puesto: cuadro con icono, nombre, línea gris y chip de estado."""
    tile(L, x, y, tile_s, icono_, color)
    L.plano(nombre, x + tile_s + 24, y + tile_s / 2 - 4, "sans", 600, px, TINTA)
    if sub:
        L.plano(sub, x + tile_s + 24, y + tile_s / 2 + 30, "sans", 400, 23, MUTED)
    if chip:
        chip_abierta(L, x + w_, y + (tile_s - 44) / 2, chip)
    return y + tile_s


def ventana_web(L, x, y, w_, h_, url, oscura=False, sombra="sombra"):
    """Ventana de navegador: tres puntos y la barra de dirección con el candado y la url."""
    L.caja(x, y, w_, h_, fill=BLANCO, rx=26, sombra=sombra)
    for k in range(3):
        L.capas.append(f'<circle cx="{x + 34 + k * 24:.1f}" cy="{y + 36:.1f}" r="7.5" fill="#dcd8cf"/>')
    bx = x + 130
    bw = min(w_ - 160, ancho(url, "sans", 500, 22) + 110)
    L.caja(bx, y + 14, bw, 44, fill="#f2efe8", rx=22, sombra=None)
    icono(L, "globo", bx + 18, y + 25, 22, MUTED, 2.4)
    L.plano(url, bx + 52, y + 44, "sans", 500, 22, TINTA)
    L.linea(x, y + 72, x + w_, y + 72, "#ece8df", 1.5)
    return y + 72


def opcion(L, x, y, txt, activa=False, px=27, w_=None, icono_=None, color=None):
    """Opción de formulario (círculo y texto); la activa con anillo relleno y fondo tenue (de color
    con `color`). Con `icono_`, el icono ilustrado a la derecha."""
    tw = w_ or (ancho(txt, "sans", 500, px) + 110)
    fa = MARCAS_V.get(color, "#f6f3ec") if color else "#f6f3ec"
    L.caja(x, y, tw, 70, fill=fa if activa else BLANCO, rx=18, sombra=None,
           stroke=TINTA if activa else LINEA, sw=2 if activa else 1.5)
    cx, cy = x + 36, y + 35
    L.capas.append(f'<circle cx="{cx}" cy="{cy}" r="12" fill="{BLANCO if activa else "none"}" stroke="{TINTA}" stroke-width="2.2"/>')
    if activa:
        L.capas.append(f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="{TINTA}"/>')
    L.plano(txt, x + 64, y + 35 + px * 0.36, "sans", 500, px, TINTA)
    if icono_ and icono_ in ILUSTRADOS:
        ilustrado(L, icono_, x + tw - 64, y + 11, 48)
    return tw


# ================================================================ 1. FOTO (editorial)

def _pastillas_foto(L, x, y, etiquetas, t0, px=24, iconos=None):
    """Etiquetas blancas sobre la foto (como los pasos encima de la foto en demo_foto)."""
    for k, e in enumerate(etiquetas):
        ic = (iconos or [None] * 3)[k]
        tw = ancho(e, "sans", 500, px) + 52 + (40 if ic else 0)
        with L.entra(t0 + k * 0.12, 0.4, "sube", dy=-12):
            L.caja(x, y, tw, 54, fill=BLANCO, rx=27, sombra="sombra2")
            tx = x + 26
            if ic:
                icono_v(L, ic, tx - 8, y + 9, 36, TINTA, 2.4)
                tx += 40
            L.plano(e, tx, y + 36, "sans", 500, px, TINTA)
        x += tw + 12


def foto_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    fy0 = yl + 54
    fy1 = round(h * 0.60)
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(lam["foto"], 0, fy0, w, fy1 - fy0, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    # tarjetas de los puestos montadas sobre el canto de abajo de la foto, escalonadas
    puestos = lam.get("puestos", [])
    cw = 720
    xs = [w - m - cw + 40, m - 40]
    y = fy1 - 150
    t = 0.5
    for k, p in enumerate(puestos[:2]):
        x = xs[k % 2]
        with L.entra(t, 0.55, "sube", dy=40, opaco=2.5):
            L.caja(x, y, cw, 124, rx=28)
            tile(L, x + 26, y + 26, 72, p.get("icono", "maletin"), ["salvia", "azul"][k % 2])
            L.plano(p["nombre"], x + 122, y + 56, "sans", 600, 30, TINTA)
            L.plano(p.get("resumen", ""), x + 122, y + 92, "sans", 400, 23, MUTED)
            chip_abierta(L, x + cw - 26, y + 40)
        t += 0.3
        y += 104
    yb_cards = y + 20
    # titular y bajada debajo
    yt = yb_cards + 54
    yb, _ = titular(L, ctx, lam["titulo"], yt, px_max=104, px_min=70, max_l=2)
    if lam.get("texto"):
        bajada(L, ctx, lam["texto"], m, yb + 8, w * 0.62, 31, L.ultimo - 0.1)
    flecha_desliza(L, w - m - 150, h - m * 2.1, L.fin_anim, 130)
    ctx["life_izq"] = True


def foto_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    fy1 = round(h * lam.get("alto_foto", 0.42))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(lam["foto"], 0, 0, w, fy1, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    _pastillas_foto(L, m, m * 0.7, [t.get("etiqueta", "") for t in tareas], 0.35,
                    iconos=[t.get("icono") for t in tareas])
    if lam.get("credito"):
        credito_foto(L, lam["credito"], w - 22, fy1 - 190)
    _ficha_sobre_foto(L, lam, ctx, fy1, tareas)


def _ficha_sobre_foto(L, lam, ctx, fy1, tareas, x=None, extra_y=0):
    """Ficha del puesto montada sobre el canto de abajo de una foto (o collage) que termina en fy1,
    con el titular abajo. Con `pestana` la ficha lleva pestaña de carpeta (y `otra`, la carpeta de
    la otra vacante asomando detrás); con `subraya_titulo`, la palabra clave del titular subrayada a
    mano."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    # ficha del puesto sobre el canto de la foto; se sale por la derecha. La letra crece hasta
    # que la ficha y el titular llenan la lámina (sin franja vacía entre los dos)
    x = m if x is None else x
    cw = w - x + 60
    iw = w - m - x - 56          # ancho útil visible
    a_t, _ = alto_titular(ctx, lam["titulo"], 80, 56, 2)
    y = fy1 - 170 + extra_y
    for px_t in range(34, 25, -1):
        px_d = px_t + 4
        dl = envolver_rico(lam.get("descripcion", ""), "serif", px_d, iw - 20) if lam.get("descripcion") else []
        sep = round(px_t * 1.15)
        alto = 44 + 76 + 34 + (px_d * 1.3 * len(dl) + 20 if dl else 0) + 64 + alto_tareas(iw, tareas, px_t, sep, 64) + 52
        if y + alto + 70 + a_t <= h - m * 0.95:
            break
    yt = h - m * 0.95 - a_t
    t0 = 0.55
    if lam.get("pestana") and lam.get("otra"):
        # la carpeta de la otra vacante asoma detrás, arriba a la derecha
        ox, oy = x + 300, y - 52 - 62
        with L.entra(t0 - 0.25, 0.5, "sube", dx=80, dy=0, opaco=2.5):
            L.capas.append(f'<g transform="rotate(2.2 {ox + 300:.1f} {oy + 100:.1f})">')
            pestana_tarjeta(L, ox, oy, w - ox + 60, 240, lam["otra"], fill="#f3efe6", sombra="sombra2",
                            chip=(lam.get("otra_n", "02"), "#d9d4c8"))
            L.capas.append("</g>")
    if not lam.get("pestana") and lam.get("hoja", True):
        # v5: hoja de color del puesto que asoma detrás de la ficha (el color va en acentos)
        with L.entra(t0 - 0.15, 0.5, "sube", dy=40, opaco=2.5):
            hoja_color(L, x - 24, y + 30, cw, alto, lam.get("color", "salvia"), giro=-2.0)
    with L.entra(t0, 0.6, "sube", dy=50, opaco=2.5):
        if lam.get("pestana"):
            pestana_tarjeta(L, x, y - 52, cw, alto + 52, lam["pestana"], chip=(lam.get("chip_n", "01"), NARANJA))
        else:
            L.caja(x, y, cw, alto, rx=30)
        cabecera_puesto(L, x + 44, y + 44, iw - 44, lam.get("puesto", ""), lam.get("sub"), lam.get("icono", "maletin"),
                        lam.get("color", "salvia"), lam.get("chip", "Abierta"))
    yy = y + 44 + 76 + 34
    if dl:
        # toque de los otros diseños (anotado): marcatexto pastel detrás de una frase de la descripción
        if lam.get("resalta"):
            tramos = LC.frase_en(dl, lam["resalta"], x + 44, yy + px_d * 0.8, "serif", px_d, 1.3)
            with L.entra(t0 + 1.0, 0.5, "barre", caja=(x + 44, yy, iw, px_d * 1.3 * len(dl) + 10)):
                for a_, b_, base in tramos:
                    L.resaltador(round(a_ - 2, 1), round(base - px_d * 0.82, 1), round(b_ - a_ + 4, 1),
                                 round(px_d * 1.04, 1), MARCAS_V.get(lam.get("color_resalta", "arena"), MARCAS_V["arena"]))
        with L.palabras(t0 + 0.4, por=0.04, dur=0.3):
            L.rico(dl, x + 44, yy + px_d * 0.8, "serif", px_d, TINTA, 1.3, tracking=-0.3)
        yy += px_d * 1.3 * len(dl) + 20
    with L.entra(t0 + 0.7, 0.4, "dibuja"):
        L.capas.append(f'<line x1="{x + 44}" y1="{yy:.1f}" x2="{w - m:.1f}" y2="{yy:.1f}" stroke="{TINTA}" '
                       f'stroke-opacity="0.18" stroke-width="1.5"/>')
    with L.entra(t0 + 0.75, 0.4, "fade"):
        chip_color(L, x + 44, yy + 18, lam.get("rotulo", "Qué harás"), lam.get("color", "salvia"), 22, alto=42,
                   fuerte=True)
    filas_tareas(L, x + 44, yy + 80, iw, tareas, t0 + 0.9, px_t, sep, 64)
    titular(L, ctx, lam["titulo"], yt, px_max=80, px_min=56, max_l=2, ini=0.15)
    if lam.get("subraya_titulo"):
        subraya_clave(L, ctx, lam["titulo"], yt, 80, 56, 2)


def foto_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=84, px_min=58, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 6, w - 2 * m, 30, L.ultimo - 0.1)
    fy0 = round(max(yb + 150, h * 0.36))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(lam["foto"], 0, fy0, w, h - fy0, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    # navegador con la página de la convocatoria, montado sobre el canto de arriba de la foto
    bw, bx = 820, m
    by = fy0 - 70
    bh, clic = _navegador_postula(L, lam, bx, by, bw, hoja=lam.get("hoja", "azul"))
    if lam.get("bio"):
        # la otra vía: una notificación que monta sobre la foto, abajo a la derecha
        tw_ = ancho(lam["bio"], "sans", 500, 26) + 130
        tx = w - m - tw_ + 40
        ty = min(h - 170, by + bh + 46)
        with L.entra(clic + 0.2, 0.5, "sube", dy=30, opaco=2.5):
            L.caja(tx, ty, tw_, 96, rx=28, sombra="sombra")
            tile(L, tx + 20, ty + 18, 60, "enlace", "lavanda")
            L.plano(lam["bio"], tx + 100, ty + 57, "sans", 500, 26, TINTA)


ICONOS_PUESTOS = ["codigo", "planta"]


def _icono_puesto(p, k):
    return (p.get("icono") if isinstance(p, dict) else None) or ICONOS_PUESTOS[k % 2]


def _navegador_postula(L, lam, bx, by, bw, t0=0.5, hoja=None):
    """Navegador con la página de la convocatoria: elige la coordinación y el cursor hace clic en
    «Postularme». Con `hoja` (un color), una hoja de color asoma detrás. Devuelve (alto, segundo del clic)."""
    puestos = lam.get("puestos", [])
    bh = 72 + 40 + 50 + 36 + len(puestos) * 86 + 30 + 64 + 44
    if hoja:
        with L.entra(t0 - 0.15, 0.5, "sube", dy=30, opaco=2.5):
            hoja_color(L, bx - 26, by - 22, bw + 10, bh + 20, hoja, giro=-2.6)
    with L.entra(t0, 0.6, "sube", dy=50, opaco=2.5):
        y0 = ventana_web(L, bx, by, bw, bh, lam.get("enlace", "claudetec.com"))
        L.plano(lam.get("pagina", "Convocatoria de directores"), bx + 44, y0 + 40 + 36, "serif", 500, 40, TINTA,
                tracking=-0.6)
        L.plano(lam.get("elige", "Elige la coordinación"), bx + 44, y0 + 40 + 36 + 46, "sans", 500, 23, MUTED)
    yy = y0 + 40 + 50 + 36 + 34
    for k, p in enumerate(puestos):
        with L.entra(t0 + 0.4 + k * 0.15, 0.4, "sube", dy=10):
            opcion(L, bx + 44, yy, p if isinstance(p, str) else p["nombre"], activa=(k == 0), w_=bw - 88,
                   icono_=_icono_puesto(p, k), color=lam.get("color_opcion", "azul"))
        yy += 86
    yy += 14
    tb = t0 + 0.9
    llega = tb + 0.5
    clic = llega + 0.12
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, bx + 44, yy, lam.get("boton", "Postularme"), 27, presion=L.pulso(clic))
        if lam.get("fecha"):
            chip_color(L, bx + bw - 44, yy + 5, f"Cierra el {lam['fecha']}", "arena", 23, "calendario", alto=54,
                       ancla="end")
    L.cursor(bx0 + btw - 22, yy + 38, 62, llega, sale=False)
    return bh, clic


def foto_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx)
    fy0 = yl + 50
    fy1 = round(h * 0.50)
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(lam["foto"], 0, fy0, w, fy1 - fy0, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    col = 280 if lam.get("clawd") else 0           # columna libre a la derecha para Clawd
    yb, px = titular(L, ctx, lam["titulo"], fy1 + 46, px_max=96, px_min=64, max_l=2, ancho_max=w - 2 * m - col)
    t1 = L.ultimo
    y = yb + 30
    _enlace_y_fecha(L, lam, m, y, t1, apilar=bool(col))
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], t1 + 0.25)


def _sello_cierre(L, lam, cx, cy, t0, r=118, giro=-10, color=None):
    """Sello de color del cierre: «Convocatoria abierta» en arco y el día de cierre al centro (solo
    datos de la convocatoria: `dia` o el número de `fecha`)."""
    if lam.get("sello") is False:
        return
    dia = str(lam.get("dia") or (re.match(r"\d+", lam.get("fecha", "")) or [""])[0])
    if not dia:
        return
    mes = lam.get("mes_txt") or (lam.get("fecha", "").split(" de ", 1)[1] if " de " in lam.get("fecha", "") else "")
    sello(L, cx, cy, r, lam.get("sello_arco", "Convocatoria abierta"), dia, f"cierra en {mes}" if mes else None,
          color or lam.get("color_sello", "azul"), giro, t0)


def _enlace_y_fecha(L, lam, x, y, t1, apilar=False, px=34):
    """Tarjeta del enlace (globo) y píldora de la fecha de cierre, en fila o apiladas."""
    x0 = x
    if lam.get("enlace"):
        tw = ancho(lam["enlace"], "sans", 500, px) + 150
        L.repisas.append((x + 40, x + tw - 40, y))
        with L.entra(t1 - 0.1, 0.5, "escala", centro=(x + tw / 2, y + 50)):
            L.caja(x, y, tw, 100, rx=50)
            L.icono("globo", x + 40, y + 31, 38)
            L.plano(lam["enlace"], x + 100, y + 63, "sans", 500, px, TINTA)
        if apilar:
            y += 124
        else:
            x += tw + 18
    if lam.get("fecha"):
        dy = 0 if apilar else 22
        with L.entra(t1 + 0.1, 0.45, "fade"):
            pw = chip_color(L, x + (14 if apilar else 0), y + dy, f"Cierre: {lam['fecha']}", lam.get("color_fecha", "arena"),
                            26, "calendario", alto=56, ilus=False)
        L.fecha = (x, y + dy, pw, 56)
        y += 52
    return y



# ================================================================ 2. CHAT (claude.ai)

def _home_atenuado(L, x, y, w_, h_, fondo, saludo=None, k_saludo=0.0):
    """Pantalla de inicio de claude.ai atenuada de base: barra lateral con renglones y el saludo."""
    base = _mezcla(LC.VENTANA, fondo, 0.42)
    gris = _mezcla(TINTA, base, 0.86)
    LC.ventana(L, x, y, w_, h_, fill=base, sombra="sombra2")
    L.rect(x + 24, y + 70, 190, 44, gris, rx=12)
    for k in range(int((h_ - 170) // 54)):
        ww = [150, 120, 170, 96, 140, 110, 160, 130, 90, 150][k % 10]
        L.rect(x + 30, y + 150 + k * 54, ww, 16, gris, rx=8)
    L.linea(x + 240, y + 60, x + 240, y + h_ - 20, gris, 2)
    if saludo:
        cx = x + 240 + (min(x + w_, L.w) - x - 240) / 2
        sw_ = ancho(saludo, "serif", 400, 44)
        L.capas.append('<g opacity="0.45">')
        L.logo("claude-glyph.svg", cx - sw_ / 2 - 30, y + 104 + k_saludo, 42)
        L.capas.append("</g>")
        L.plano(saludo, cx - sw_ / 2 + 28, y + 140 + k_saludo, "serif", 400, 44, _mezcla(TINTA, base, 0.55))
    return base, gris


def _respuesta_claude(L, x, y, w_, texto, t0, px=30, frase=None, opacidad=0.97):
    """Tarjeta con la respuesta de Claude (asterisco y serif), que aparece por palabras; la `frase`
    queda subrayada a mano. Devuelve el alto."""
    ls = envolver_rico(texto, "serif", px, w_ - 120)
    rh = 40 + px * 0.85 + px * 1.34 * (len(ls) - 1) + 38
    with L.entra(t0, 0.45, "escala", centro=(x + w_ / 2, y + rh / 2), opaco=2):
        L.caja(x, y, w_, rh, rx=26, sombra="sombra2", opacidad=opacidad)
        L.logo("claude-glyph.svg", x + 32, y + 34, 34)
    with L.palabras(t0 + 0.15, por=0.03, dur=0.3):
        L.rico(ls, x + 86, y + 40 + px * 0.85, "serif", px, TINTA, 1.34, tracking=-0.2)
    if frase:
        tr = LC.frase_en(ls, frase, x + 86, y + 40 + px * 0.85, "serif", px, 1.34)
        with L.entra(L.ultimo + 0.05, 0.45, "dibuja"):
            for a, b, yy in tr:
                LC.subraya(L, a - 2, b + 4, yy + px * 0.26, NARANJA, 3.6)
    return rh


def chip_puesto(L, x, y, nombre, icono_, color, px=26, alto=74):
    tw = ancho(nombre, "sans", 600, px) + 54 + 70
    L.caja(x, y, tw, alto, rx=alto / 2, sombra="sombra2")
    tile(L, x + 12, y + 12, alto - 24, icono_, color, rx=(alto - 24) / 2)
    L.plano(nombre, x + alto + 4, y + alto / 2 + px * 0.36, "sans", 600, px, TINTA)
    return tw


def chat_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    yb, _ = titular(L, ctx, lam["titulo"], yl + 60, px_max=100, px_min=70, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 31, L.ultimo - 0.1)
    t1 = L.ultimo
    vx, vy = m * 0.5, yb + 44
    vh = h - m * 0.85 - 32 - 46 - vy
    with L.entra(t1 - 0.4, 0.6, "sube", dy=50, opaco=2.5):
        _home_atenuado(L, vx, vy, w - vx + 80, vh, fondo, lam.get("saludo"), -6)
    # caja del prompt en foco, más ancha que su hueco
    cw = w - 2 * m + 20
    xc, yc = m - 10, vy + 176
    tc = t1 - 0.05
    n_car = len(" ".join(lam.get("pregunta", "").split()))
    llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
    clic = llega + 0.12
    lns = envolver_rico(lam.get("pregunta", ""), "sans", 31, cw - 84)
    alto_c = 44 + 31 * 0.8 + 31 * 1.36 * (len(lns) - 1) + 40 + 64 + 26
    with L.entra(tc, 0.55, "escala", centro=(w / 2, yc + alto_c / 2), opaco=2.5):
        hc, bt = LC.caja_prompt(L, xc, yc, cw, lam.get("pregunta", ""), 31, ini=tc + 0.35, presion=L.pulso(clic))
    L.cursor(bt[0] - 6, bt[1] - 4, 60, llega, sale=True)
    y = yc + hc + 28
    if lam.get("respuesta"):
        y += _respuesta_claude(L, m + 60, y, w - 2 * m - 60 + 40, lam["respuesta"], clic + 0.2, 29,
                               lam.get("frase")) + 28
    x = m + 60
    tp = L.ultimo
    for k, p in enumerate(lam.get("puestos", [])[:2]):
        with L.entra(tp + 0.1 + k * 0.15, 0.45, "sube", dy=14, opaco=2):
            x += chip_puesto(L, x, y, p["nombre"], p.get("icono", "maletin"), ["azul", "salvia"][k % 2]) + 16
    ctx["life_izq"] = False


def alto_doc(w_, tareas, px):
    return 30 + 54 + 26 + alto_tareas(w_ - 60, tareas, px, round(px * 0.85), 54) + 30


def _doc_tareas(L, x, y, w_, titulo, tareas, t0, px=26, rotulo="Qué harás", icono_=None, color="azul"):
    """Documento que Claude entrega dentro del chat: cabecera con el nombre y las tareas."""
    sep = round(px * 0.85)
    a = alto_doc(w_, tareas, px)
    with L.entra(t0, 0.5, "sube", dy=24, opaco=2.5):
        L.caja(x, y, w_, a, fill="#f6f3ec", rx=22, sombra=None, stroke=LINEA, sw=1.5)
        icono(L, "maletin" if not icono_ else icono_, x + 30, y + 30, 30, TINTA, 2.4)
        L.plano(titulo, x + 74, y + 54, "sans", 600, 27, TINTA)
        L.plano(rotulo, x + w_ - 30, y + 54, "sans", 500, 22, MUTED, ancla="end")
    filas_tareas(L, x + 30, y + 30 + 54 + 26, w_ - 60, tareas, t0 + 0.3, px, sep, 54,
                 colores=[color, color, color], paso=0.15)
    return a


def chat_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=74, px_min=52, max_l=2)
    t1 = L.ultimo
    x0 = 300
    y0 = yb + 46
    with L.entra(t1 - 0.4, 0.6, "sube", dy=60, opaco=2.5):
        LC.ventana(L, x0, y0, w - x0 + 80, h - y0 + 80, titulo=lam.get("chat", "Convocatoria ClaudeTec"))
    cx, cw = x0 + 40, w - x0 - 40 - 30
    y = y0 + 84
    t = t1 + 0.1
    if lam.get("previo"):
        # la pregunta anterior, ya contestada, atenuada arriba
        with L.entra(t, 0.4, "fade"):
            L.capas.append('<g opacity="0.45">')
            LC.mensaje_tu(L, cx, y, cw, lam["previo"], 25)
            L.capas.append("</g>")
        y += 96
    pt, ps = 27, 30
    caja_h = 44 + 28 * 0.8 + 40 + 64 + 26
    tope = h - 34 - caja_h
    # alturas antes de pintar: la letra del documento crece y lo que sobra se reparte entre bloques
    ha_ = 34 + pt * 0.8 + pt * 1.36 * (len(envolver_rico(lam["pregunta"], "sans", pt, cw - 120)) - 1) + 30
    ls = envolver_rico(lam["respuesta"], "serif", ps, cw - 56)
    hr_ = ps * 0.85 + ps * 1.34 * (len(ls) - 1) + ps * 0.35
    fijo_ = ha_ + hr_
    pxd = next((p_ for p_ in range(31, 23, -1) if y + fijo_ + 3 * 34 + alto_doc(cw - 56, tareas, p_) <= tope), 24)
    g = clamp((tope - y - fijo_ - alto_doc(cw - 56, tareas, pxd)) / 3, 30, 84)
    with L.entra(t, 0.35, "sube", dy=14, opaco=2):
        ha, _ = LC.mensaje_tu(L, cx, y, cw, lam["pregunta"], pt, ini=t + 0.1)
    y_tu = y
    y += ha + g
    t = L.ultimo - 0.3
    with L.entra(t, 0.3, "fade"):
        L.logo("claude-glyph.svg", cx, y + 2, 34)
    with L.palabras(t + 0.05, por=0.02, dur=0.25):
        L.rico(ls, cx + 56, y + ps * 0.85, "serif", ps, TINTA, 1.34, tracking=-0.2)
    y_r = y
    tr = LC.frase_en(ls, lam["frase"], cx + 56, y + ps * 0.85, "serif", ps, 1.34) if lam.get("frase") else []
    y += hr_ + g
    t = L.ultimo
    y_doc = y
    a = _doc_tareas(L, cx + 56, y, cw - 56, lam.get("puesto", ""), tareas, t, pxd, lam.get("rotulo", "Qué harás"),
                    lam.get("icono"), lam.get("color", "azul"))
    y += a + g
    t = L.ultimo
    with L.entra(t, 0.45, "sube", dy=20, opaco=2):
        LC.caja_prompt(L, cx, max(y, h - 34 - caja_h), cw, "", 28, placeholder=lam.get("entrada", "Responde a Claude"))
    # subrayado en la frase y notas a mano en el margen
    if tr:
        with L.entra(t + 0.1, 0.45, "dibuja"):
            for a_, b_, yy in tr:
                LC.subraya(L, a_ - 2, b_ + 4, yy + ps * 0.26, NARANJA, 3.4)
    notas = lam.get("notas", [])
    anclas = {"pregunta": (y_tu + 40, cx - 14), "respuesta": ((tr[0][2] - 8) if tr else y_r + 30, cx - 14),
              "tareas": (y_doc + 60, cx + 40)}
    libre = 0
    for j, nt in enumerate(notas):
        ay, ax = anclas.get(nt.get("a", "pregunta"), anclas["pregunta"])
        el = envolver_rico(nt["texto"], "sans", 25, 190, 500)
        ly = max(ay - 4, libre + 25)
        libre = ly + 25 * 1.22 * (len(el) - 1) + 60
        lw = max(ancho_linea(e, "sans", 25, 500) for e in el)
        nota_mano(L, nt["texto"], m - 20, ly, (m - 20 + lw + 12, ly + 25 * 1.22 * (len(el) - 1) + 14),
                  (ax, ay + 6), t + 0.2 + j * 0.25, giro=-1, px=25, ancho_max=190)


def chat_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=80, px_min=56, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 30, L.ultimo - 0.1)
    t1 = L.ultimo
    vx, vy = m * 0.5, yb + 46
    with L.entra(t1 - 0.4, 0.6, "sube", dy=50, opaco=2.5):
        _home_atenuado(L, vx, vy, w - vx + 80, h - vy + 80, fondo, lam.get("saludo"), -6)
    cw = w - 2 * m + 20
    xc, yc = m - 10, vy + 176
    tc = t1 - 0.05
    n_car = len(" ".join(lam["pregunta"].split()))
    llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
    clic = llega + 0.12
    lns = envolver_rico(lam["pregunta"], "sans", 31, cw - 84)
    alto_c = 44 + 31 * 0.8 + 31 * 1.36 * (len(lns) - 1) + 40 + 64 + 26
    with L.entra(tc, 0.55, "escala", centro=(w / 2, yc + alto_c / 2), opaco=2.5):
        hc, bt = LC.caja_prompt(L, xc, yc, cw, lam["pregunta"], 31, ini=tc + 0.35, presion=L.pulso(clic))
    L.cursor(bt[0] - 6, bt[1] - 4, 60, llega, sale=True)
    y = yc + hc + 30
    rx_ = m + 40
    rw = w - m - rx_ + 20
    # respuesta con el enlace y la fecha como tarjetas dentro
    px = 30
    ls = envolver_rico(lam["respuesta"], "serif", px, rw - 120)
    rh = 40 + px * 0.85 + px * 1.34 * (len(ls) - 1) + 40 + 100 + 40
    with L.entra(clic + 0.2, 0.45, "escala", centro=(rx_ + rw / 2, y + rh / 2), opaco=2):
        L.caja(rx_, y, rw, rh, rx=26, sombra="sombra")
        L.logo("claude-glyph.svg", rx_ + 32, y + 34, 34)
    with L.palabras(clic + 0.35, por=0.03, dur=0.3):
        L.rico(ls, rx_ + 86, y + 40 + px * 0.85, "serif", px, TINTA, 1.34, tracking=-0.2)
    tr = LC.frase_en(ls, lam["frase"], rx_ + 86, y + 40 + px * 0.85, "serif", px, 1.34) if lam.get("frase") else []
    yy = y + 40 + px * 0.85 + px * 1.34 * (len(ls) - 1) + 40
    t2 = L.ultimo
    xx = rx_ + 86
    for k, (ic, txt, col) in enumerate([("globo", lam.get("enlace", ""), "azul"), ("calendario", f"Cierra el {lam.get('fecha', '')}", "arena")]):
        tw = ancho(txt, "sans", 600, 26) + 120
        with L.entra(t2 + k * 0.15, 0.4, "sube", dy=12, opaco=2):
            L.caja(xx, yy, tw, 92, fill="#f6f3ec", rx=20, sombra=None, stroke=LINEA, sw=1.5)
            tile(L, xx + 18, yy + 16, 60, ic, col)
            L.plano(txt, xx + 96, yy + 56, "sans", 600, 26, TINTA)
        xx += tw + 16
    if tr:
        with L.entra(t2 + 0.3, 0.45, "dibuja"):
            for a, b, y3 in tr:
                LC.subraya(L, a - 2, b + 4, y3 + px * 0.26, NARANJA, 3.6)
    if lam.get("nota"):
        ny = y + rh + 70
        nota_mano(L, lam["nota"], m + 260, ny + 20, (m + 240, ny + 6), (rx_ + 140, y + rh - 20), t2 + 0.5, giro=1,
                  px=26, ancho_max=w - 2 * m - 260)


def chat_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    with L.fijo():
        L.logo("claudetec.svg", w / 2, m * 0.7, 300 if ctx.get("life") else 260, ancla="middle")
    cw = w - 2 * m
    a_t, _ = alto_titular(ctx, lam["titulo"], 100, 66, 2)
    hueco = 300 if lam.get("clawd") else 90
    alto_c = 44 + 32 * 0.8 + 40 + 64 + 26
    bloque = a_t + hueco + alto_c + 40 + 54
    y0 = max(h * 0.15, (h * 0.07 + 60 + h - m * 1.6) / 2 - bloque / 2)
    yb, px = titular(L, ctx, lam["titulo"], y0, px_max=100, px_min=66, max_l=2, ancla="middle")
    t1 = L.ultimo
    yc = yb + hueco
    tc = t1
    texto = lam.get("pregunta", "")
    n_car = len(" ".join(texto.split()))
    llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
    clic = llega + 0.12
    with L.entra(tc, 0.55, "sube", dy=30, opaco=2.5):
        hc, bt = LC.caja_prompt(L, m, yc, cw, texto, 32, ini=tc + 0.35, presion=L.pulso(clic))
    L.repisas.append((m + 40, m + cw - 40, yc))
    L.cursor(bt[0] - 6, bt[1] - 4, 60, llega, sale=True)
    y = yc + hc + 40
    # enlace y fecha centrados
    items = []
    if lam.get("enlace"):
        items.append(("globo", lam["enlace"]))
    if lam.get("fecha"):
        items.append(("calendario", f"Cierre: {lam['fecha']}"))
    anchos = [ancho(t, "sans", 500, 27) + round(27 * 1.5) + round(27 * 1.05) + 27 * 0.45 for _, t in items]
    xd = (w - sum(anchos) - 16 * (len(anchos) - 1)) / 2
    with L.entra(clic + 0.2, 0.45, "fade"):
        for (ic, t), aw_ in zip(items, anchos):
            L.pildora(t, xd, y, 27, icono=ic, fill=BLANCO, stroke=BLANCO)
            if ic == "calendario":
                L.fecha = (xd, y, aw_, 54)
            xd += aw_ + 16
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], clic + 0.4)



# ================================================================ 3. ANTES Y DESPUÉS

def hoja_antes(L, x, y, w_, h_, lineas, fondo, tachar=(), giro=-2.5, titulo=None, interrog=True, px=28, sep=46):
    """Hoja de apuntes girada y atenuada, con renglones a mano (serif itálica gris)."""
    hoja = _mezcla(PAPEL, fondo, 0.25)
    L.capas.append(f'<g transform="rotate({giro} {x + w_ / 2:.1f} {y + h_ / 2:.1f})">')
    L.caja(x, y, w_, h_, fill=hoja, rx=10, sombra="sombra2")
    for j in range(int((h_ - 60) // sep)):
        L.linea(x + 24, y + 70 + j * sep, x + w_ - 24, y + 70 + j * sep, "#e3ddcf", 1.5)
    yy = y + 58
    if titulo:
        L.plano(titulo, x + 30, yy, "serif-it", 400, px + 4, "#5f5c55")
        yy += sep
    for j, ln in enumerate(lineas):
        dxj = [0, 18, 6, 26, 0, 12][j % 6]
        for k, parte in enumerate(envolver_rico(ln, "serif-it", px, w_ - 70 - dxj)):
            txt = " ".join(p for p, _ in parte)
            L.plano(txt, x + 30 + dxj, yy, "serif-it", 400, px, "#77746c")
            if j in tachar:
                L.linea(x + 26 + dxj, yy - 9, x + 34 + dxj + ancho(txt, "serif-it", 400, px), yy - 7, "#77746c", 2)
            yy += sep
    if interrog:
        cx, cy = x + w_ - 86, y + h_ - 64
        L.capas.append(f'<ellipse cx="{cx}" cy="{cy}" rx="54" ry="28" fill="none" stroke="#9a968c" stroke-width="2.2" '
                       f'transform="rotate(-8 {cx} {cy})"/>')
        L.plano("??", cx - 15, cy + 10, "serif-it", 400, 28, "#77746c")
    L.capas.append("</g>")


def etiqueta(L, txt, x, y, color=MUTED, px=26):
    L.plano(txt, x, y, "sans", 600, px, color)


def avatar_vacio(L, cx, cy, r, txt="¿Tú?", px=24):
    L.capas.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="2.2" '
                   f'stroke-dasharray="7 7"/>')
    L.plano(txt, cx, cy + px * 0.35, "serif-it", 400, px, TINTA, ancla="middle")


def ad_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    yb, _ = titular(L, ctx, lam["titulo"], yl + 56, px_max=100, px_min=70, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 31, L.ultimo - 0.1)
    t1 = L.ultimo
    aw, ah = 420, 480
    ax, ay = m - 10, yb + 110
    with L.entra(t1 - 0.3, 0.4, "fade"):
        etiqueta(L, lam.get("etiqueta_antes", "Antes"), m, ay - 26)
    with L.entra(t1 - 0.25, 0.55, "sube", dy=30, opaco=2.5):
        hoja_antes(L, ax, ay, aw, ah, lam.get("antes", []), fondo, titulo=lam.get("titulo_antes"), px=29, sep=50)
    # después: el equipo con los dos lugares abiertos
    gx, gy = m + aw - 10, yb + 200
    gw = w - gx + 60
    puestos = lam.get("puestos", [])
    gh = 60 + 46 + 40 + len(puestos) * 170 + 30
    tg = t1 + 0.35
    with L.entra(tg - 0.1, 0.45, "fade"):
        etiqueta(L, lam.get("etiqueta_despues", "Después"), gx + 10, gy - 26, TINTA)
    with L.entra(tg, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(gx, gy, gw, gh, rx=28)
        L.plano(lam.get("equipo", "Equipo ClaudeTec"), gx + 40, gy + 60 + 30, "serif", 500, 40, TINTA, tracking=-0.6)
        L.plano(lam.get("equipo_sub", "Coordinaciones abiertas"), gx + 40, gy + 60 + 30 + 42, "sans", 500, 23, MUTED)
    yy = gy + 60 + 46 + 60
    vis = w - gx - 40
    for k, p in enumerate(puestos):
        with L.entra(tg + 0.4 + k * 0.2, 0.45, "sube", dy=12):
            L.linea(gx + 40, yy - 18, gx + vis, yy - 18, "#ece8df", 1.5)
            avatar_vacio(L, gx + 40 + 54, yy + 64, 52, px=26)
            L.plano(p["nombre"], gx + 40 + 132, yy + 54, "sans", 600, 29, TINTA)
            L.plano(p.get("resumen", ""), gx + 40 + 132, yy + 94, "sans", 400, 25, MUTED)
        yy += 170
    with L.entra(t1 + 0.1, 0.5, "dibuja"):
        L.flecha_curva(ax + aw - 40, ay + 40, gx + 30, gy - 60, TINTA, 3.4, giro=-1)
    if lam.get("fecha"):
        with L.entra(L.fin_anim, 0.45, "sube", dy=10):
            pw = L.pildora(f"Cierra el {lam['fecha']}", m, ay + ah + 70, 26, icono="calendario", fill=BLANCO, stroke=BLANCO)
        L.fecha = (m, ay + ah + 70, pw, 52)


def ad_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    tareas = _tareas(lam)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=76, px_min=54, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 29, L.ultimo - 0.1)
    t1 = L.ultimo
    aw, ah = 380, 440
    ax, ay = m - 10, yb + 100
    with L.entra(t1 - 0.3, 0.4, "fade"):
        etiqueta(L, lam.get("etiqueta_antes", "Sin este rol"), m, ay - 26)
    with L.entra(t1 - 0.25, 0.55, "sube", dy=30, opaco=2.5):
        hoja_antes(L, ax, ay, aw, ah, lam.get("antes", []), fondo, tachar=lam.get("tachar", []), px=24, sep=46)
    # lo que cambia: las etiquetas como fichas bajo la hoja
    yc = ay + ah + 74
    with L.entra(t1 + 0.1, 0.4, "fade"):
        etiqueta(L, lam.get("etiqueta_tu", "Lo llevas tú"), m, yc - 24)
    for k, t in enumerate(tareas):
        tw_ = ancho(t.get("etiqueta", ""), "sans", 500, 25) + 104
        with L.entra(t1 + 0.2 + k * 0.12, 0.4, "sube", dy=10):
            L.caja(m, yc + k * 74, tw_, 60, rx=30, sombra="sombra2")
            tile(L, m + 8, yc + k * 74 + 8, 44, t.get("icono", "check"), ["salvia", "azul", "arena"][k % 3], rx=22)
            L.plano(t.get("etiqueta", ""), m + 66, yc + k * 74 + 39, "sans", 500, 25, TINTA)
    # después: la ficha del puesto, blanca, que se sale por la derecha y por abajo
    gx, gy = m + aw - 24, yb + 170
    gw, gh = w - gx + 60, h - gy + 60
    vis = w - gx - 44
    tg = t1 + 0.45
    with L.entra(tg - 0.1, 0.45, "fade"):
        etiqueta(L, lam.get("etiqueta_despues", "Con este rol"), gx + 10, gy - 26, TINTA)
    with L.entra(tg, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(gx, gy, gw, gh, rx=28)
        tile(L, gx + 40, gy + 40, 70, lam.get("icono", "maletin"), lam.get("color", "salvia"))
        nl = envolver_rico(lam.get("puesto", ""), "serif", 38, vis - 140, 500)
        L.rico(nl, gx + 130, gy + 40 + 35 - (len(nl) - 1) * 20 + 12, "serif", 38, TINTA, 1.1, peso=500, peso_neg=600,
               tracking=-0.6)
    yy = gy + 40 + 70 + 34
    with L.entra(tg + 0.3, 0.4, "fade"):
        chip_abierta(L, gx + 40, yy, lam.get("chip", "Abierta"), ancla="start")
        L.plano(lam.get("rotulo", "Qué harás"), gx + vis, yy + 30, "sans", 600, 23, MUTED, ancla="end")
    yy += 44 + 36
    pie = lam.get("pie")
    fin = h - m * (2.3 if pie else 1.2)
    px = 34
    while px > 25 and yy + alto_tareas(vis - 40, tareas, px, round(px * 1.3), 54) > fin:
        px -= 1
    # lo que sobra se reparte entre las tareas (la ficha llega hasta abajo sin hueco blanco)
    sep = clamp((fin - yy - alto_tareas(vis - 40, tareas, px, 0, 54)) / max(1, len(tareas) - 1), round(px * 1.3), 110)
    filas_tareas(L, gx + 40, yy + 10, vis - 40, tareas, tg + 0.5, px, sep, 54, estilo="check")
    if pie:
        with L.entra(L.fin_anim, 0.45, "fade"):
            L.linea(gx + 40, h - m * 1.75, gx + vis, h - m * 1.75, "#ece8df", 1.5)
            icono(L, "calendario", gx + 40, h - m * 1.75 + 34, 28, MUTED, 2.4)
            L.plano(pie, gx + 84, h - m * 1.75 + 57, "sans", 500, 24, MUTED)
    with L.entra(t1 + 0.15, 0.5, "dibuja"):
        L.flecha_curva(ax + aw - 110, ay - 14, gx - 6, gy - 46, TINTA, 3.4, giro=1)


def _calendario(L, x, y, w_, h_, fondo, anio, mes, dia, nombre_mes, giro=-2.0, t_circ=None, nota=None):
    """Hoja de calendario girada y atenuada con un día encerrado a mano en naranja."""
    import calendar
    hoja = _mezcla(PAPEL, fondo, 0.2)
    gris = "#8a867d"
    L.capas.append(f'<g transform="rotate({giro} {x + w_ / 2:.1f} {y + h_ / 2:.1f})">')
    L.caja(x, y, w_, h_, fill=hoja, rx=12, sombra="sombra2")
    L.plano(nombre_mes, x + 34, y + 66, "serif", 500, 38, "#5f5c55", tracking=-0.5)
    dias = ["L", "M", "M", "J", "V", "S", "D"]
    cw_ = (w_ - 50) / 7
    for k, d in enumerate(dias):
        L.plano(d, x + 25 + cw_ * (k + 0.5), y + 120, "sans", 600, 20, gris, ancla="middle")
    prim, n = calendar.monthrange(anio, mes)
    fila_h = (h_ - 150) / 6
    pos = None
    for d in range(1, n + 1):
        i = prim + d - 1
        cx = x + 25 + cw_ * (i % 7 + 0.5)
        cy = y + 160 + fila_h * (i // 7) + fila_h * 0.35
        L.plano(str(d), cx, cy, "sans", 500, 24, TINTA if d == dia else gris, ancla="middle")
        if d == dia:
            pos = (cx, cy - 8)
    L.capas.append("</g>")
    if pos:
        # el círculo a mano va fuera del giro, sobre el número (con el mismo giro aplicado al centro)
        a = math.radians(giro)
        ox, oy = x + w_ / 2, y + h_ / 2
        px_, py_ = pos[0] - ox, pos[1] - oy
        cx = ox + px_ * math.cos(a) - py_ * math.sin(a)
        cy = oy + px_ * math.sin(a) + py_ * math.cos(a)
        with L.entra(t_circ or 0, 0.55, "dibuja"):
            L.camino(f"M{cx + 30:.1f} {cy - 22:.1f} C{cx + 4:.1f} {cy - 34:.1f} {cx - 36:.1f} {cy - 24:.1f} "
                     f"{cx - 36:.1f} {cy + 2:.1f} C{cx - 36:.1f} {cy + 28:.1f} {cx + 30:.1f} {cy + 30:.1f} "
                     f"{cx + 38:.1f} {cy + 2:.1f} C{cx + 42:.1f} {cy - 14:.1f} {cx + 30:.1f} {cy - 26:.1f} "
                     f"{cx + 14:.1f} {cy - 30:.1f}", TEJA, 3.6)
        return cx, cy
    return None


def _pagina_postula(L, x, y, w_, lam, t0, clic_en=None):
    """Navegador con la página de la convocatoria: las dos coordinaciones y el botón."""
    puestos = lam.get("puestos", [])
    bh = 72 + 40 + 50 + 36 + len(puestos) * 86 + 30 + 64 + 44
    with L.entra(t0, 0.6, "sube", dy=50, opaco=2.5):
        y0 = ventana_web(L, x, y, w_, bh, lam.get("enlace", "claudetec.com"))
        L.plano(lam.get("pagina", "Convocatoria de directores"), x + 40, y0 + 40 + 36, "serif", 500, 38, TINTA,
                tracking=-0.6)
        L.plano(lam.get("elige", "Elige la coordinación"), x + 40, y0 + 40 + 36 + 46, "sans", 500, 23, MUTED)
    yy = y0 + 40 + 50 + 36 + 34
    for k, p in enumerate(puestos):
        with L.entra(t0 + 0.4 + k * 0.15, 0.4, "sube", dy=10):
            opcion(L, x + 40, yy, p if isinstance(p, str) else p["nombre"], activa=(k == 0), w_=w_ - 80, px=26)
        yy += 86
    yy += 14
    tb = t0 + 0.9
    llega = tb + 0.5
    clic = llega + 0.12
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, x + 40, yy, lam.get("boton", "Postularme"), 26, presion=L.pulso(clic))
    L.cursor(bx0 + btw - 22, yy + 38, 60, llega, sale=False)
    return bh, clic


def ad_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=80, px_min=56, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 29, L.ultimo - 0.1)
    t1 = L.ultimo
    cx_, cy_ = m - 10, yb + 100
    cwid, chei = 430, 440
    with L.entra(t1 - 0.3, 0.4, "fade"):
        etiqueta(L, lam.get("etiqueta_antes", "Antes"), m, cy_ - 26)
    with L.entra(t1 - 0.25, 0.55, "sube", dy=30, opaco=2.5):
        pass
    an, me, di = lam.get("anio", 2026), lam.get("mes", 12), lam.get("dia", 18)
    with L.entra(t1 - 0.25, 0.55, "sube", dy=30, opaco=2.5):
        hueco = _calendario(L, cx_, cy_, cwid, chei, fondo, an, me, di, lam.get("mes_nombre", "Diciembre"),
                            t_circ=None)
    if hueco and lam.get("nota"):
        nota_mano(L, lam["nota"], cx_ + 40, cy_ + chei + 96, (cx_ + 120, cy_ + chei + 66), (hueco[0] - 20, hueco[1] + 40),
                  t1 + 0.4, giro=1, color=TEJA, px=27)
    gx = m + 300
    gy = cy_ + 330
    gw = w - gx + 80
    with L.entra(t1 + 0.3, 0.45, "fade"):
        etiqueta(L, lam.get("etiqueta_despues", "Después"), cx_ + cwid + 60, cy_ + 60, TINTA)
    bh, clic = _pagina_postula(L, gx, gy, gw, lam, t1 + 0.4)
    with L.entra(t1 + 0.2, 0.5, "dibuja"):
        L.flecha_curva(cx_ + cwid + 90, cy_ + 90, gx + 300, gy - 20, TINTA, 3.4, giro=-1)
    if lam.get("bio"):
        with L.entra(clic + 0.2, 0.45, "sube", dy=10):
            icono(L, "enlace", gx + 10, gy + bh + 34, 32, TINTA, 2.4)
            L.plano(lam["bio"], gx + 54, gy + bh + 60, "sans", 500, 26, TINTA)


def ad_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    with L.fijo():
        L.logo("claudetec.svg", w / 2, m * 0.7, 300 if ctx.get("life") else 260, ancla="middle")
    a_t, _ = alto_titular(ctx, lam["titulo"], 100, 66, 2)
    hueco = 290 if lam.get("clawd") else 90
    sh = 330
    bloque = a_t + hueco + sh + 50 + 54
    y0 = max(h * 0.13, (h * 0.07 + 60 + h - m * 1.6) / 2 - bloque / 2)
    yb, px = titular(L, ctx, lam["titulo"], y0, px_max=100, px_min=66, max_l=2, ancla="middle")
    t1 = L.ultimo
    puestos = lam.get("puestos", [])
    n = max(1, len(puestos))
    sw_ = (w - 2 * m - 30 * (n - 1)) / n
    sy = yb + hueco
    for k, p in enumerate(puestos):
        sx = m + k * (sw_ + 30)
        with L.entra(t1 + k * 0.2, 0.55, "sube", dy=40, opaco=2.5):
            L.caja(sx, sy, sw_, sh, rx=28)
            avatar_vacio(L, sx + sw_ / 2, sy + 115, 70, lam.get("tu", "¿Tú?"), 32)
            nl = envolver_rico(p["nombre"], "sans", 29, sw_ - 40, 600)
            L.rico(nl, sx + sw_ / 2, sy + 245, "sans", 29, TINTA, 1.25, ancla="middle", peso=600, tracking=0)
            chip_abierta(L, sx + sw_ / 2, sy + sh - 62, ancla="start") if False else None
        L.repisas.append((sx + 30, sx + sw_ - 30, sy))
    L.repisas.reverse()
    y = sy + sh + 50
    items = []
    if lam.get("enlace"):
        items.append(("globo", lam["enlace"]))
    if lam.get("fecha"):
        items.append(("calendario", f"Cierre: {lam['fecha']}"))
    anchos = [ancho(t, "sans", 500, 27) + round(27 * 1.5) + round(27 * 1.05) + 27 * 0.45 for _, t in items]
    xd = (w - sum(anchos) - 16 * (len(anchos) - 1)) / 2
    with L.entra(t1 + 0.6, 0.45, "fade"):
        for (ic, t), aw_ in zip(items, anchos):
            L.pildora(t, xd, y, 27, icono=ic, fill=BLANCO, stroke=BLANCO)
            if ic == "calendario":
                L.fecha = (xd, y, aw_, 54)
            xd += aw_ + 16
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], t1 + 0.8)



# ================================================================ 4. ANOTADO

MARCA = LC.MARCAS


def _marcas_en(L, lns, marcas, x, y, fam, px, lh, t0, peso=400):
    """Marcatexto detrás de cada frase de `marcas` (se pinta antes del texto). Devuelve, por marca,
    los tramos (x1, x2, base) donde quedó."""
    out = []
    for k, mk in enumerate(marcas):
        tr = LC.frase_en(lns, mk["frase"], x, y, fam, px, lh, peso)
        col = MARCA.get(mk.get("color", "arena"), mk.get("color"))
        for j, (a, b, yy) in enumerate(tr):
            with L.entra(t0 + k * 0.35 + j * 0.12, 0.35, "barre", caja=(a - 8, yy - px * 0.95, b - a + 20, px * 1.3)):
                L.resaltador(a - 2, yy - px * 0.86, b - a + 4, px * 1.14, col)
        out.append(tr)
    return out


def _etiquetas_derecha(L, tramos, marcas, xl, t0, px=26, ancho_max=200):
    """Etiquetas a mano en el margen derecho, cada una con su flecha a la frase marcada."""
    libre = -1e9
    for k, (tr, mk) in enumerate(zip(tramos, marcas)):
        if not tr or not mk.get("etiqueta"):
            continue
        a, b, yy = tr[-1]
        ly = max(yy - 10, libre)
        el = envolver_rico(mk["etiqueta"], "sans", px, ancho_max, 500)
        libre = ly + px * 1.22 * len(el) + 40
        col = mk.get("tinta", TINTA)
        nota_mano(L, mk["etiqueta"], xl + 34, ly, (xl + 24, ly - px * 0.3), (b + 14, yy - px * 0.35), t0 + k * 0.35,
                  giro=1 if k % 2 == 0 else -1, px=px, ancho_max=ancho_max, color=col)


def an_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    partes = lam.get("partes", [])
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    yb, _ = titular(L, ctx, lam["titulo"], yl + 60, px_max=104, px_min=70, max_l=2)
    t1 = L.ultimo
    cw = 720
    fin = h - m * 0.85 - 32 - 110          # deja libre la franja del bloque LiFE y la flecha
    for px in range(50, 29, -1):
        _, alto_txt = _alto_partes(partes, px, cw, 1.42, 30)
        ch = 110 + alto_txt + 50
        if fin - yb - ch >= 90:
            break
    g = max(50, min(110, (fin - yb - ch) / 2))
    x, y = m, yb + g
    with L.entra(t1 - 0.4, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(x, y, cw, ch, rx=28)
        L.plano(lam.get("encabezado", "Convocatoria"), x + 45, y + 64, "sans", 600, 24, MUTED)
        for j in range(3):
            L.capas.append(f'<circle cx="{x + cw - 70 + j * 16:.1f}" cy="{y + 56:.1f}" r="4" fill="{LINEA}"/>')
        L.linea(x + 45, y + 90, x + cw - 45, y + 90, "#ece8df", 1.5)
    _partes_llaves(L, x, y + 110, cw, partes, t1 + 0.3, px, 1.42, 30)
    flecha_desliza(L, m, h - m * 1.45, L.fin_anim, 120)


def _alto_partes(partes, px, cw, lh=1.42, sep=30):
    bloques = [envolver_rico(p["texto"], "sans", px, cw - 90) for p in partes]
    return bloques, sum(px * lh * len(b) for b in bloques) + sep * (len(bloques) - 1)


def _partes_llaves(L, x, y, cw, partes, t, px, lh=1.42, sep=30, colores=None, etiq_px=27):
    """Las partes de un texto, cada una con su marcatexto y una llave con su etiqueta a la derecha."""
    colores = colores or ["salvia", "azul", "arena", "rosa"]
    bloques = [envolver_rico(p["texto"], "sans", px, cw - 90) for p in partes]
    yy = y + px * 0.8
    for k, (p, b) in enumerate(zip(partes, bloques)):
        col = MARCA.get(p.get("color", colores[k % len(colores)]), p.get("color"))
        tk = t + k * 0.45
        y_ini = yy - px * 0.82
        for j, ln in enumerate(b):
            wl = ancho_linea(ln, "sans", px)
            yl_ = yy + j * px * lh
            with L.entra(tk + 0.25 + j * 0.12, 0.35, "barre", caja=(x + 40, yl_ - px * 0.95, wl + 16, px * 1.3)):
                L.resaltador(x + 40, yl_ - px * 0.9, wl + 6, px * 1.18, col)
        with L.entra(tk, 0.4, "fade"):
            L.rico(b, x + 45, yy, "sans", px, TINTA, lh, tracking=0)
        y_fin = yy + (len(b) - 1) * px * lh + px * 0.3
        bx = x + cw + 18
        with L.entra(tk + 0.35, 0.4, "dibuja"):
            LC.llave(L, bx, y_ini, y_fin, TINTA, 3)
        with L.entra(tk + 0.55, 0.35, "sube", dy=8):
            ic = p.get("icono")
            ym = (y_ini + y_fin) / 2
            if ic:
                icono(L, ic, bx + 40, ym - 16, 30, TINTA, 2.4)
            else:
                L.capas.append(f'<circle cx="{bx + 50:.1f}" cy="{ym - 1:.1f}" r="8" fill="{_mezcla(col, TINTA, 0.25)}"/>')
            L.plano(p["etiqueta"], bx + (80 if ic else 66), ym + 9, "sans", 600, etiq_px, TINTA)
        yy += px * lh * len(b) + sep
    return yy - px * 0.8 - sep


def an_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=76, px_min=54, max_l=2)
    t1 = L.ultimo
    cw = 680
    tp = lam.get("tip")
    alto_t = LC.alto_tip(w - 2 * m, tp, 27, lam.get("tip_rotulo", "Tip:")) if tp else 0
    pd = 30
    dl = envolver_rico(lam.get("descripcion", ""), "serif", pd, cw - 100) if lam.get("descripcion") else []
    cab = 50 + 76 + 30 + (pd * 1.36 * len(dl) + 30 if dl else 0) + 40
    for px in range(46, 29, -1):
        _, alto_txt = _alto_partes(tareas, px, cw, 1.42, 34)
        ch = cab + alto_txt + 56
        if h - m * 0.9 - yb - ch - alto_t >= 110:
            break
    libre = h - m * 0.9 - yb - ch - alto_t
    g = max(40, min(100, libre / 2.2))
    x, y = m, yb + g
    with L.entra(t1 - 0.4, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(x, y, cw, ch, rx=28)
        tile(L, x + 45, y + 50, 76, lam.get("icono", "maletin"), lam.get("color", "salvia"))
        L.plano(lam.get("puesto", ""), x + 45 + 100, y + 50 + 34, "sans", 600, 33, TINTA)
        L.plano(lam.get("sub", "Qué harás"), x + 45 + 100, y + 50 + 68, "sans", 400, 23, MUTED)
    yy = y + 50 + 76 + 30
    if dl:
        with L.palabras(t1, por=0.03, dur=0.3):
            L.rico(dl, x + 45, yy + pd * 0.8, "serif-it", pd, MUTED, 1.36, tracking=-0.2)
        yy += pd * 1.36 * len(dl) + 30
    with L.entra(t1 + 0.2, 0.4, "dibuja"):
        L.capas.append(f'<line x1="{x + 45}" y1="{yy - 6:.1f}" x2="{x + cw - 45}" y2="{yy - 6:.1f}" stroke="{TINTA}" '
                       f'stroke-opacity="0.16" stroke-width="1.5"/>')
    _partes_llaves(L, x, yy + 34, cw, [{"texto": t["texto"], "etiqueta": t.get("etiqueta", ""),
                                        "color": t.get("marca")} if t.get("marca") else
                                       {"texto": t["texto"], "etiqueta": t.get("etiqueta", "")} for t in tareas],
                   t1 + 0.4, px, 1.42, 34)
    if tp:
        with L.entra(L.fin_anim, 0.5, "sube"):
            LC.tip(L, m, y + ch + g, w - 2 * m, tp, 27, etiqueta=lam.get("tip_rotulo", "Tip:"))


def an_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    partes = lam.get("partes", [])
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=84, px_min=56, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 29, L.ultimo - 0.1)
    t1 = L.ultimo
    cw = 680
    for px in range(50, 29, -1):
        _, alto_txt = _alto_partes(partes, px, cw, 1.42, 40)
        ch = 56 + alto_txt + 40 + 64 + 30
        if h - m * 0.9 - yb - ch - 200 >= 120:
            break
    g = max(50, min(170, (h - m * 0.9 - yb - ch - 200) / 2.2))
    x, y = m, yb + g
    llega = t1 + 0.4 + len(partes) * 0.45 + 0.4
    clic = llega + 0.12
    with L.entra(t1 - 0.4, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(x, y, cw, ch, rx=28, stroke=LINEA, sw=1.5)
        yf = y + ch - 30 - 52
        L.capas.append(f'<circle cx="{x + 68:.1f}" cy="{yf + 26:.1f}" r="24" fill="none" stroke="{LINEA}" stroke-width="2"/>')
        L.camino(f"M{x + 68:.1f} {yf + 15:.1f} V{yf + 37:.1f} M{x + 57:.1f} {yf + 26:.1f} H{x + 79:.1f}", MUTED, 2.6)
    with L.entra(t1 - 0.2, 0.4, "fade"):
        bx0, btw = boton(L, x + cw - 40, yf - 6, lam.get("boton", "Postularme"), 25, presion=L.pulso(clic),
                         ancla="end", alto=62)
    _partes_llaves(L, x, y + 56, cw, partes, t1 + 0.4, px, 1.42, 40)
    L.cursor(bx0 + btw - 26, yf + 32, 60, llega, sale=False)
    # abajo: las dos coordinaciones como chips
    yy = y + ch + g
    with L.entra(clic + 0.2, 0.4, "fade"):
        etiqueta(L, lam.get("etiqueta_puestos", "Para cualquiera de las dos"), m, yy + 4)
    xx = m
    for k, p in enumerate(lam.get("puestos", [])[:2]):
        with L.entra(clic + 0.3 + k * 0.15, 0.45, "sube", dy=14, opaco=2):
            xx += chip_puesto(L, xx, yy + 30, p["nombre"], p.get("icono", "maletin"), ["azul", "salvia"][k % 2]) + 16


def an_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    with L.fijo():
        L.logo("claudetec.svg", w / 2, m * 0.7, 300 if ctx.get("life") else 260, ancla="middle")
    px, ls = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 3, 112, 70)
    ls = balancear(lam["titulo"], "serif", px, w - 2 * m)
    a_t = px * 1.08 * (len(ls) - 1) + px * 1.1
    hueco = 260 if lam.get("clawd") else 80
    bloque = a_t + 70 + 100 + 30 + 52 + hueco
    y0 = max(h * 0.14, (h * 0.07 + 60 + h - m * 1.6) / 2 - bloque / 2)
    yt = y0 + px * 0.8
    tr = []
    for i, ln in enumerate(ls):
        neg = [j for j, (_, n) in enumerate(ln) if n]
        if neg:
            wl = ancho_linea(ln, "serif", px)
            x0 = w / 2 - wl / 2
            a = x0 + ancho_linea(ln[:neg[0]], "serif", px) + (ancho(" ", "serif", 400, px) if neg[0] else 0)
            b = x0 + ancho_linea(ln[:neg[-1] + 1], "serif", px)
            tr.append((a, b, yt + i * px * 1.08))
    tm = 0.15 + 0.09 * sum(len(l) for l in ls) + 0.1
    for a, b, yy in tr:
        with L.entra(tm, 0.45, "barre", caja=(a - 10, yy - px * 0.95, b - a + 24, px * 1.3)):
            L.resaltador(a - 4, yy - px * 0.78, b - a + 10, px * 0.98, MARCA.get(lam.get("marca", "arena")))
    with L.palabras(0.15, por=0.09):
        yb = L.rico(ls, w / 2, yt, "serif", px, TINTA, 1.08, ancla="middle", tracking=-1.2)
    t1 = L.ultimo
    y = yb + px * 0.3 + 70 + hueco
    tw = ancho(lam.get("enlace", ""), "sans", 500, 36) + 160
    x = (w - tw) / 2
    if lam.get("enlace"):
        L.repisas.append((x + 40, x + tw - 40, y))
        with L.entra(t1 + 0.1, 0.5, "escala", centro=(w / 2, y + 50)):
            L.caja(x, y, tw, 104, rx=52)
            L.icono("globo", x + 44, y + 32, 40)
            L.plano(lam["enlace"], x + 106, y + 66, "sans", 500, 36, TINTA)
    if lam.get("nota"):
        nota_mano(L, lam["nota"], m, y - 40, (m + 70, y - 22), (x - 14, y + 40), t1 + 0.5, giro=-1, color=TEJA, px=27,
                  ancho_max=x - m - 30)
    if lam.get("fecha"):
        pw_ = ancho(f"Cierre: {lam['fecha']}", "sans", 500, 26) + 39 + 27 + 12
        with L.entra(t1 + 0.3, 0.45, "fade"):
            pw = L.pildora(f"Cierre: {lam['fecha']}", (w - pw_) / 2, y + 104 + 30, 26, icono="calendario")
        L.fecha = ((w - pw_) / 2, y + 134, pw, 52)
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], t1 + 0.6)



# ================================================================ 5. EXPEDIENTE

def pestana_tarjeta(L, x, y, w_, h_, pestana, fill=BLANCO, sombra="sombra", chip=None, op=1.0):
    """Tarjeta de expediente: cuerpo blanco con una pestaña arriba a la izquierda (como una ficha de
    archivo) y, en la pestaña, un chip mono opcional."""
    tw = ancho(pestana, "sans", 500, 23) + 60 + (64 if chip else 0)
    d = (f"M{x} {y + 52} L{x} {y + 18} Q{x} {y} {x + 18} {y} L{x + tw - 20} {y} Q{x + tw} {y} {x + tw + 8} {y + 18} "
         f"L{x + tw + 22} {y + 52} L{x + w_ - 26} {y + 52} Q{x + w_} {y + 52} {x + w_} {y + 78} L{x + w_} {y + h_ - 26} "
         f"Q{x + w_} {y + h_} {x + w_ - 26} {y + h_} L{x + 26} {y + h_} Q{x} {y + h_} {x} {y + h_ - 26} Z")
    o = f' fill-opacity="{op}"' if op < 1 else ""
    L.capas.append(f'<path d="{d}" fill="{fill}"{o} filter="url(#{sombra})"/>')
    tx = x + 26
    if chip:
        L.caja(tx, y + 11, 52, 32, fill=chip[1], rx=16, sombra=None)
        L.plano(chip[0], tx + 26, y + 33, "mono", 500, 19, BLANCO if chip[1] in (NARANJA, TINTA) else TINTA, ancla="middle")
        tx += 64
    L.plano(pestana, tx, y + 35, "sans", 500, 23, MUTED)
    return y + 52


def ex_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    yb, _ = titular(L, ctx, lam["titulo"], yl + 56, px_max=104, px_min=70, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 31, L.ultimo - 0.1)
    t1 = L.ultimo
    puestos = lam.get("puestos", [])[:2]
    colores = [BLANCO, HOJAS["arena"]]          # v5: fondo crema, la carpeta de atrás en color
    fh = 470
    y_f = [yb + 80 + 196, yb + 80]
    x_f = [m - 20, m + 130]
    rot = [-1.4, 2.0]
    t = t1 - 0.3
    for k in (1, 0):                                  # la de atrás primero
        if k >= len(puestos):
            continue
        p = puestos[k]
        x, y = x_f[k], y_f[k]
        fw = w - x + 60
        with L.entra(t, 0.6, "sube", dx=120 if k else -80, dy=-10, opaco=2.5):
            L.capas.append(f'<g transform="rotate({rot[k]} {x + fw / 2:.1f} {y + fh / 2:.1f})">')
            if k and lam.get("foto"):
                # con `foto`, lo que asoma de la carpeta de atrás es una foto impresa
                L.caja(x + 300, y - 54, fw - 420, 230, fill=BLANCO, rx=10, sombra="sombra2")
                L.foto_bloque(lam["foto"], x + 310, y - 44, fw - 440, 210, rx=6, foco=lam.get("foco", "xMidYMid"),
                              inicio=LM._ini(lam))
            elif k:
                # la hoja asoma de la carpeta de atrás
                L.caja(x + 330, y + 4, fw - 480, 120, fill=BLANCO, rx=8, sombra="sombra2")
                for j, fr in enumerate((0.55, 0.38)):
                    L.capas.append(f'<rect x="{x + 360}" y="{y + 32 + j * 26}" width="{(fw - 540) * fr:.1f}" height="11" '
                                   f'rx="5" fill="{TINTA}" fill-opacity="0.12"/>')
            _carpeta(L, x, y + 60, fw, fh, colores[k % 2], p.get("pestana", p["nombre"]))
            yy = y + 60 + 46 + 30
            ti = 104                                  # v5: las tarjetas de los puestos más grandes
            tile(L, x + 44, yy, ti, p.get("icono", "maletin"), ["azul", "salvia"][k % 2])
            pxn = 62
            while pxn > 36 and ancho(p["nombre"], "serif", 400, pxn) > w - m - x - 44 - ti - 50:
                pxn -= 2
            L.plano(p["nombre"], x + 44 + ti + 28, yy + ti / 2 + pxn * 0.33, "serif", 400, pxn, TINTA, tracking=-1)
            if not k:                                 # la de atrás solo enseña su nombre
                L.plano(p.get("resumen", ""), x + 44, yy + ti + 62, "sans", 400, 33, TINTA)
                cwa = chip_abierta(L, x + 44, yy + ti + 96, ancla="start")
                chip_color(L, x + 44 + cwa + 12, yy + ti + 91, lam.get("chip_portada", "Coordinación"), "azul", 22, alto=52)
            L.capas.append("</g>")
        t += 0.45
    flecha_desliza(L, m, h - m * 1.08, L.fin_anim, 120)
    ctx["life_izq"] = False


def _ficha_oferta(L, x, y, w_, lam, tareas, t0, vis_w, alto_max, op=1.0, clic=None):
    """La oferta de trabajo completa dentro de una ficha con pestaña. Devuelve (alto, y del botón)."""
    iw = vis_w - 88
    pd = 30
    dl = envolver_rico(lam.get("descripcion", ""), "serif", pd, iw) if lam.get("descripcion") else []
    base_ = 52 + 44 + 84 + 30 + 50 + 34 + pd * 1.32 * len(dl) + 34 + 56 + 44 + 64 + 46
    for px in range(35, 23, -1):
        a = base_ + alto_tareas(iw, tareas, px, round(px * 1.1), 56)
        if a <= alto_max:
            break
    # lo que sobra abre las tareas; la ficha se sale por abajo
    sep = clamp((alto_max - 40 - base_ - alto_tareas(iw, tareas, px, 0, 56)) / max(1, len(tareas) - 1),
                round(px * 1.1), 64)
    a = max(alto_max + 80, a)
    with L.entra(t0, 0.6, "sube", dy=50, opaco=2.5):
        pestana_tarjeta(L, x, y, w_, a, lam.get("pestana", "Vacante"), chip=(lam.get("chip_n", "01"), NARANJA))
        yy = y + 52 + 44
        tile(L, x + 44, yy, 84, lam.get("icono", "maletin"), lam.get("color", "salvia"))
        L.plano(lam.get("puesto", ""), x + 44 + 108, yy + 46, "serif", 500, 44 if len(lam.get("puesto", "")) < 20 else 38,
                TINTA, tracking=-0.8)
        L.plano(lam.get("sub", "ClaudeTec"), x + 44 + 108, yy + 80, "sans", 400, 24, MUTED)
        for j in range(3):
            L.capas.append(f'<circle cx="{x + vis_w - 60 + j * 16:.1f}" cy="{y + 26 + 52 + 10:.1f}" r="4" fill="{LINEA}"/>')
    yy = y + 52 + 44 + 84 + 30
    with L.entra(t0 + 0.35, 0.4, "fade"):
        cw_ = chip_abierta(L, x + 44, yy, lam.get("chip", "Abierta"), ancla="start")
        if lam.get("fecha"):
            L.pildora(f"Cierra el {lam['fecha']}", x + 44 + cw_ + 12, yy - 2, 22, icono="calendario", alto=48)
    yy += 50 + 34
    if dl:
        with L.palabras(t0 + 0.45, por=0.03, dur=0.3):
            L.rico(dl, x + 44, yy + pd * 0.8, "serif", pd, TINTA, 1.32, tracking=-0.3)
        yy += pd * 1.32 * len(dl) + 34
    with L.entra(t0 + 0.6, 0.4, "dibuja"):
        L.capas.append(f'<line x1="{x + 44}" y1="{yy:.1f}" x2="{x + vis_w - 44:.1f}" y2="{yy:.1f}" stroke="{TINTA}" '
                       f'stroke-opacity="0.16" stroke-width="1.5"/>')
    with L.entra(t0 + 0.65, 0.4, "fade"):
        L.plano(lam.get("rotulo", "Qué harás"), x + 44, yy + 44, "sans", 600, 23, MUTED)
    yy = filas_tareas(L, x + 44, yy + 76, iw, tareas, t0 + 0.75, px, sep, 56) + 44
    tb = t0 + 1.4
    llega = tb + 0.45
    clic = llega + 0.12
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, x + 44, yy, lam.get("boton", "Postularme"), 26, presion=L.pulso(clic))
        if lam.get("enlace"):
            icono(L, "globo", x + 44 + btw + 26, yy + 18, 28, MUTED, 2.4)
            L.plano(lam["enlace"], x + 44 + btw + 64, yy + 41, "sans", 500, 25, MUTED)
    L.cursor(bx0 + btw - 24, yy + 38, 60, llega, sale=False)
    return a


def ex_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    tareas = _tareas(lam)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=76, px_min=54, max_l=2)
    t1 = L.ultimo
    # la otra ficha, atrás y atenuada, asoma arriba a la derecha
    otra = lam.get("otra")
    y = yb + 110
    if otra:
        ox, oy = m + 140, y - 70
        with L.entra(t1 - 0.4, 0.5, "sube", dx=80, dy=0, opaco=2.5):
            L.capas.append(f'<g transform="rotate(2.5 {ox + 400:.1f} {oy + 300:.1f})">')
            pestana_tarjeta(L, ox, oy, w - ox + 60, 600, otra, fill=_mezcla(BLANCO, fondo, 0.35), sombra="sombra2",
                            chip=(lam.get("otra_n", "02"), "#d9d4c8"))
            L.capas.append("</g>")
    x = m - 10
    cw = w - x + 60
    _ficha_oferta(L, x, y, cw, lam, tareas, t1 - 0.2, w - x - m + 30, h - y - 30)


def ex_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=80, px_min=56, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 29, L.ultimo - 0.1)
    t1 = L.ultimo
    puestos = lam.get("puestos", [])
    # las dos fichas de antes, apiladas atrás
    y = yb + 150
    for k, p in enumerate(puestos[:2][::-1]):
        ox, oy = m + 60 + 80 * (1 - k), y - 60 - 50 * (1 - k)
        with L.entra(t1 - 0.4 + k * 0.15, 0.5, "sube", dx=80, dy=0, opaco=2.5):
            L.capas.append(f'<g transform="rotate({2.8 - k * 1.6} {ox + 400:.1f} {oy + 300:.1f})">')
            pestana_tarjeta(L, ox, oy, w - ox + 60, 600, p if isinstance(p, str) else p["nombre"],
                            fill=_mezcla(BLANCO, fondo, 0.3 + 0.15 * k), sombra="sombra2",
                            chip=(f"{2 - k:02d}", "#d9d4c8"))
            L.capas.append("</g>")
    x = m - 10
    cw = w - x + 60
    vis = w - x - m + 30
    a = h - y + 80
    t0 = t1 + 0.05
    with L.entra(t0, 0.6, "sube", dy=50, opaco=2.5):
        pestana_tarjeta(L, x, y, cw, a, lam.get("pestana", "Postulación"), chip=("03", NARANJA))
        L.plano(lam.get("encabezado", "Tu postulación"), x + 44, y + 52 + 44 + 40, "serif", 500, 44, TINTA, tracking=-0.8)
    contenido = 60 + 30 + 24 + len(puestos) * 86 + 30 + 26 + 92 + 40 + 64
    g2 = clamp((h - m * 0.9 - (y + 52 + 44) - contenido) / 4, 0, 50)
    yy = y + 52 + 44 + 60 + 30 + g2
    with L.entra(t0 + 0.3, 0.4, "fade"):
        etiqueta(L, lam.get("elige", "Elige la coordinación"), x + 44, yy, MUTED, 24)
    yy += 24
    for k, p in enumerate(puestos):
        with L.entra(t0 + 0.4 + k * 0.15, 0.4, "sube", dy=10):
            opcion(L, x + 44, yy, p if isinstance(p, str) else p["nombre"], activa=(k == 0), w_=vis - 88, px=27)
        yy += 86
    yy += 30 + g2
    with L.entra(t0 + 0.75, 0.4, "fade"):
        etiqueta(L, lam.get("donde", "Dónde y cuándo"), x + 44, yy, MUTED, 24)
    yy += 26
    xx = x + 44
    for k, (ic, txt, col) in enumerate([("globo", lam.get("enlace", ""), "azul"),
                                        ("calendario", f"Cierra el {lam.get('fecha', '')}", "arena")]):
        tw = ancho(txt, "sans", 600, 26) + 120
        with L.entra(t0 + 0.85 + k * 0.15, 0.4, "sube", dy=12, opaco=2):
            L.caja(xx, yy, tw, 92, fill="#f6f3ec", rx=20, sombra=None, stroke=LINEA, sw=1.5)
            tile(L, xx + 18, yy + 16, 60, ic, col)
            L.plano(txt, xx + 96, yy + 56, "sans", 600, 26, TINTA)
        xx += tw + 16
    yy += 92 + 40 + g2
    tb = t0 + 1.2
    llega = tb + 0.45
    clic = llega + 0.12
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, x + 44, yy, lam.get("boton", "Postularme"), 26, presion=L.pulso(clic))
        if lam.get("bio"):
            icono(L, "enlace", x + 44 + btw + 26, yy + 18, 28, MUTED, 2.4)
            L.plano(lam["bio"], x + 44 + btw + 64, yy + 41, "sans", 500, 25, MUTED)
    L.cursor(bx0 + btw - 24, yy + 38, 60, llega, sale=False)


def ex_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx, x=w / 2, ancla="middle")
    hueco = 250 if lam.get("clawd") else 60
    fx, fy = m - 20, yl + hueco + 40
    fw = w - 2 * m + 40
    fh = h - m * 0.85 - 32 - 70 - fy
    t0 = 0.1
    with L.entra(t0, 0.6, "sube", dy=40, opaco=2.5):
        _carpeta(L, fx, fy, fw, fh, lam.get("color_carpeta", BLANCO), lam.get("pestana", "ClaudeTec"))
    L.repisas.append((fx + 380, fx + fw - 20, fy + 46))
    px, ls = ajustar_rico(lam["titulo"], "serif", fw - 120, 3, 112, 60)
    bloque = px * 1.08 * len(ls) + 60 + 100
    ytop = fy + 46 + max(60, (fh - 46 - 150 - bloque) / 2)
    with L.palabras(t0 + 0.4):
        yb = L.rico(ls, fx + 60, ytop + px * 0.8, "serif", px, TINTA, 1.08, tracking=-1.2)
    t1 = L.ultimo
    y = yb + px * 0.3 + 50
    _enlace_y_fecha(L, lam, fx + 60, y, t1, apilar=False, px=32)
    # sello de archivo: renglones tenues abajo a la derecha de la carpeta
    with L.entra(t1 + 0.3, 0.4, "fade"):
        for j, fr in enumerate((0.42, 0.3, 0.36)):
            L.capas.append(f'<rect x="{fx + 60}" y="{fy + fh - 120 + j * 30:.1f}" width="{(fw - 120) * fr:.1f}" height="11" '
                           f'rx="5" fill="{TINTA}" fill-opacity="0.12"/>')
    # v5: el sello de color de la convocatoria, estampado en la esquina de la carpeta
    _sello_cierre(L, lam, fx + fw - 150, fy + fh - 128, t1 + 0.5, r=112, giro=-9)
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], t1 + 0.4)


# ================================================================ 6. COLLAGE (editorial maximalista)
# Convocatoria v4 (dic 2026): Ramses eligió el editorial y pidió tres versiones «más maximalistas»
# sin perder lo formal. Esta junta dos o tres fotos en mosaico a sangre con las tarjetas de UI
# encima, marcatexto en la descripción y el subrayado a mano en el titular.

def _fotos(lam, n):
    """Las `fotos` de la lámina (o `foto` repetida si no hay más) y sus `focos`."""
    fs = list(lam.get("fotos") or ([lam["foto"]] if lam.get("foto") else []))
    if not fs:
        raise SystemExit("Lámina vacante: este diseño necesita `fotos` (o `foto`).")
    while len(fs) < n:
        fs.append(fs[-1])
    focos = list(lam.get("focos") or [])
    focos += [lam.get("foco", "xMidYMid")] * (n - len(focos))
    return fs[:n], focos[:n]


def _mosaico(L, lam, cajas, t0=0.0, paso=0.15):
    """Fotos a sangre en las `cajas` [(x, y, w, h)], escalonadas al entrar."""
    fs, focos = _fotos(lam, len(cajas))
    for k, ((x, y, w_, h_), f, fo) in enumerate(zip(cajas, fs, focos)):
        with L.entra(t0 + k * paso, 0.6, "fade"):
            L.foto_bloque(f, x, y, w_, h_, foco=fo or "xMidYMid", inicio=LM._ini(lam, k), t_medio=t0 + k * paso)


def _tarjetas_puestos(L, puestos, xs, y, cw, t, paso_y=104, alto=124, hojas=None, grande=False):
    """Las tarjetas de los puestos (icono, nombre, resumen y «Abierta») escalonadas. Con `hojas`
    (colores), una hoja de color asoma detrás de cada tarjeta; `grande` sube icono y letra (v5:
    Ramses pidió las tarjetas de los puestos más grandes en la portada). Devuelve la y de abajo de
    la última y las cajas de las tarjetas."""
    cajas = []
    ti, pn, pr = (104, 40, 27) if grande else (72, 30, 23)
    for k, p in enumerate(puestos[:2]):
        x = xs[k % 2]
        with L.entra(t, 0.55, "sube", dy=40, opaco=2.5):
            if hojas:
                dx_, dy_, g_ = [(26, -20, 2.6), (-20, 18, -2.4)][k % 2]
                hoja_color(L, x + dx_, y + dy_, cw, alto, hojas[k % len(hojas)], giro=g_)
            L.caja(x, y, cw, alto, rx=32 if grande else 28)
            tile(L, x + 28, y + (alto - ti) / 2, ti, p.get("icono", "maletin"), ["azul", "salvia"][k % 2])
            tx = x + 28 + ti + 28
            L.plano(p["nombre"], tx, y + alto / 2 - pn * 0.12, "sans", 600, pn, TINTA)
            L.plano(p.get("resumen", ""), tx, y + alto / 2 + pr * 1.45, "sans", 400, pr, MUTED)
            if not grande:
                chip_abierta(L, x + cw - 26, y + (alto - 44) / 2)
        cajas.append((x, y, cw, alto))
        t += 0.3
        y += paso_y
    return y, cajas


def co_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    fy0, fy1, g = yl + 44, round(h * lam.get("alto_foto", 0.53)), 12
    bw = round(w * 0.6)
    hh = (fy1 - fy0 - g) / 2
    _mosaico(L, lam, [(0, fy0, bw, fy1 - fy0), (bw + g, fy0, w - bw - g, hh), (bw + g, fy0 + hh + g, w - bw - g, hh)])
    cw, alto, paso = 800, 168, 152
    xs = [w - cw - 24, m - 44]
    y_c = fy1 - 196
    y_fin, cajas = _tarjetas_puestos(L, lam.get("puestos", []), xs, y_c, cw, 0.5, paso_y=paso, alto=alto,
                                     hojas=["azul", "salvia"], grande=True)
    yt = y_fin - paso + alto + 60
    yb, _ = titular(L, ctx, lam["titulo"], yt, px_max=116, px_min=74, max_l=2, ancho_max=w * 0.66)
    subraya_clave(L, ctx, lam["titulo"], yt, 116, 74, 2, ancho_max=w * 0.66)
    t1 = L.ultimo
    yb_b = yb
    if lam.get("texto"):
        yb_b = bajada(L, ctx, lam["texto"], m, yb + 8, w * 0.62, 31, t1 - 0.2)
    if lam.get("nota") and cajas:
        # nota a mano a la derecha del titular; la flecha llega de frente a la tarjeta de abajo
        nx = w - m - 220
        a_t, _ = alto_titular(ctx, lam["titulo"], 116, 74, 2, w * 0.66)
        nota_conecta(L, lam["nota"], nx, yt + a_t * 0.35, cajas[-1], [_fondo(L), BLANCO], t1 + 0.2,
                     evita=[(m, yt, w * 0.62, a_t + 20)], px=27, ancho_max=220, hacia="abajo")
    flecha_desliza(L, w - m - 150, h - m * 1.5, L.fin_anim, 130)
    ctx["life_izq"] = True


def co_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    fy1 = round(h * lam.get("alto_foto", 0.40))
    g = 12
    bw = round(w * 0.58)
    _mosaico(L, lam, [(0, 0, bw, fy1), (bw + g, 0, w - bw - g, fy1)])
    _pastillas_foto(L, m, m * 0.7, [t.get("etiqueta", "") for t in tareas], 0.35,
                    iconos=[t.get("icono") for t in tareas])
    if lam.get("credito"):
        credito_foto(L, lam["credito"], bw - 16, fy1 - 186)
    lam = {**lam, "subraya_titulo": lam.get("subraya_titulo", True)}
    _ficha_sobre_foto(L, lam, ctx, fy1, tareas)


def co_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=88, px_min=58, max_l=2)
    subraya_clave(L, ctx, lam["titulo"], m * 1.0, 88, 58, 2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 6, w - 2 * m, 30, L.ultimo - 0.1)
    fy0 = round(max(yb + 150, h * 0.36))
    g = 12
    bw = round(w * 0.64)
    _mosaico(L, lam, [(0, fy0, bw, h - fy0), (bw + g, fy0, w - bw - g, h - fy0)])
    bw_, bx = 820, m
    by = fy0 - 70
    bh, clic = _navegador_postula(L, lam, bx, by, bw_, hoja=lam.get("hoja", "azul"))
    if lam.get("bio"):
        tw_ = ancho(lam["bio"], "sans", 500, 26) + 130
        tx = w - m - tw_ + 40
        ty = min(h - 170, by + bh + 46)
        with L.entra(clic + 0.2, 0.5, "sube", dy=30, opaco=2.5):
            L.caja(tx, ty, tw_, 96, rx=28, sombra="sombra")
            tile(L, tx + 20, ty + 18, 60, "enlace", "lavanda")
            L.plano(lam["bio"], tx + 100, ty + 57, "sans", 500, 26, TINTA)


def co_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx)
    fy0, fy1, g = yl + 50, round(h * lam.get("alto_foto", 0.52)), 12
    bw = round(w * 0.62)
    hh = (fy1 - fy0 - g) / 2
    _mosaico(L, lam, [(0, fy0, bw, fy1 - fy0), (bw + g, fy0, w - bw - g, hh), (bw + g, fy0 + hh + g, w - bw - g, hh)])
    col = 280 if lam.get("clawd") else 0
    yt = fy1 + 46
    yb, px = titular(L, ctx, lam["titulo"], yt, px_max=96, px_min=64, max_l=2, ancho_max=w - 2 * m - col)
    subraya_clave(L, ctx, lam["titulo"], yt, 96, 64, 2, ancho_max=w - 2 * m - col)
    t1 = L.ultimo
    _sello_cierre(L, lam, bw - 40, fy0 + 150, t1 + 0.4, giro=-12)
    _enlace_y_fecha(L, lam, m, yb + 30, t1, apilar=bool(col))
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], t1 + 0.25)


# ================================================================ 7. SANGRE (fotos a sangre + UI flotante)
# Foto grande a sangre, tarjetas de UI que flotan encima y el titular grande en una tarjeta blanca
# que monta sobre el canto de la foto (como un sitio web con su barra de navegación).

def _barra_nav(L, lam, ctx, t0=0.1):
    """Barra blanca flotante arriba (como la de un sitio) con el logo del grupo y la píldora de
    estado. El logo es el de siempre, del tamaño de siempre (más grande con bloque LiFE)."""
    w, m = ctx["w"], ctx["m"]
    x, y = round(m * 0.55), round(m * 0.5)
    bw, bh = w - 2 * x, 100
    lw = 270 if ctx.get("life") else 220
    with L.fijo():
        L.caja(x, y, bw, bh, rx=bh / 2, sombra="sombra2")
        a = L.logo("claudetec.svg", x + 40, y + (bh - lw * 0.151) / 2, lw)
    if lam.get("estado"):
        estado(L, lam["estado"], x + bw - 24, y + 25, ancla="end", fill="#f2efe8", t0=t0)
    return y + bh


def _cal_hoja(L, x, y, w_, h_, mes, dia, pie, t0, color="arena"):
    """Hoja de calendario: franja pastel con el mes, el día grande en serif y una línea abajo."""
    with L.entra(t0, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(x, y, w_, h_, rx=26)
        L.capas.append(f'<path d="M{x} {y + 70} V{y + 26} Q{x} {y} {x + 26} {y} H{x + w_ - 26} Q{x + w_} {y} '
                       f'{x + w_} {y + 26} V{y + 70} Z" fill="{HOJAS.get(color, color)}"/>')
        L.plano(mes, x + w_ / 2, y + 46, "sans", 600, 26, TINTA, ancla="middle")
        px = min(170, (h_ - 70 - 60) * 0.95)
        L.plano(dia, x + w_ / 2, y + 70 + (h_ - 70 - 50) / 2 + px * 0.36, "serif", 500, round(px), TINTA, ancla="middle",
                tracking=-3)
        if pie:
            L.plano(pie, x + w_ / 2, y + h_ - 30, "sans", 500, 23, MUTED, ancla="middle")


def _notif_bio(L, lam, x_der, y, t0):
    """La otra vía de postulación: notificación blanca con el icono de enlace."""
    tw_ = ancho(lam["bio"], "sans", 500, 26) + 130
    tx = x_der - tw_
    with L.entra(t0, 0.5, "sube", dy=30, opaco=2.5):
        L.caja(tx, y, tw_, 96, rx=28, sombra="sombra")
        tile(L, tx + 20, y + 18, 60, "enlace", "lavanda")
        L.plano(lam["bio"], tx + 100, y + 57, "sans", 500, 26, TINTA)
    return tx


def sa_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    # tarjeta del titular: termina arriba del bloque LiFE; la foto llega hasta la mitad de la tarjeta
    cw_t = round(w * 0.82)
    px, ls = ajustar_rico(lam["titulo"], "serif", cw_t - m - 50, 2, 124, 80)
    a_t = px * 1.08 * (len(ls) - 1) + px * 1.1
    bl = envolver_rico(lam.get("texto", ""), "sans", 31, cw_t - m - 60) if lam.get("texto") else []
    ch = 60 + a_t + (31 * 1.36 * len(bl) + 24 if bl else 0) + 52
    y0 = h - m * 0.85 - 75 - 40 - ch
    fy1 = round(y0 + ch * lam.get("monta", 0.42))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, 0, w, fy1, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    yn = _barra_nav(L, lam, ctx)
    # las tarjetas de los puestos flotan sobre la foto, a la derecha; el cursor llega a la primera
    cw = 820
    xs = [w - cw - 30, w - cw - 110]
    y_c = y0 - 410
    _tarjetas_puestos(L, lam.get("puestos", []), xs, y_c, cw, 0.45, paso_y=186, alto=164, hojas=["azul", "salvia"],
                      grande=True)
    L.cursor(xs[0] + cw - 120, y_c + 96, 60, 1.6, sale=False)
    with L.entra(0.25, 0.6, "sube", dy=60, opaco=2.5):
        L.caja(-40, y0, cw_t + 40, ch, rx=34)
    marca_clave(L, ctx, lam["titulo"], y0 + 60, 124, 80, 2, cw_t - m - 50, "arena", t0=1.0)
    with L.palabras(0.4):
        yb = L.rico(ls, m, y0 + 60 + px * 0.8, "serif", px, TINTA, 1.08, tracking=-1.6)
    if bl:
        with L.entra(L.ultimo - 0.1, 0.5, "sube"):
            L.rico(bl, m, yb + px * 0.3 + 24 + 31 * 0.8, "sans", 31, MUTED, 1.36, tracking=0)
    flecha_desliza(L, m, h - m * 1.45, L.fin_anim, 120)
    ctx["life_izq"] = False


def sa_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    fy1 = round(h * lam.get("alto_foto", 0.62))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, 0, w, fy1, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    # tarjeta del titular arriba a la izquierda, a sangre por la izquierda
    cw_t = round(w * lam.get("ancho_tarjeta", 0.80))
    am = cw_t - m - 50
    px, ls = ajustar_rico(lam["titulo"], "serif", am, 2, 96, 60)
    a_t = px * 1.08 * (len(ls) - 1) + px * 1.1
    pd = 29
    dl = envolver_rico(lam.get("descripcion", ""), "sans", pd, am) if lam.get("descripcion") else []
    y0 = round(m * 0.6)
    ch = 54 + a_t + (20 + pd * 1.38 * len(dl) if dl else 0) + 46
    with L.entra(0.05, 0.6, "sube", dy=-40, opaco=2.5):
        hoja_color(L, -40, y0 + 22, cw_t + 70, ch, lam.get("color", "salvia"), giro=1.6)
    with L.entra(0.1, 0.6, "sube", dy=-40, opaco=2.5):
        L.caja(-40, y0, cw_t + 40, ch, rx=32)
    with L.palabras(0.3):
        yb = L.rico(ls, m, y0 + 54 + px * 0.8, "serif", px, TINTA, 1.08, tracking=-1.4)
    t1 = L.ultimo
    if dl:
        yd = yb + px * 0.3 + 20 + pd * 0.8
        if lam.get("resalta"):
            tr = LC.frase_en(dl, lam["resalta"], m, yd, "sans", pd, 1.38)
            for j, (a_, b_, base) in enumerate(tr):
                with L.entra(t1 + 0.4 + j * 0.12, 0.4, "barre", caja=(a_ - 8, base - pd, b_ - a_ + 20, pd * 1.4)):
                    L.resaltador(a_ - 2, base - pd * 0.86, b_ - a_ + 4, pd * 1.12,
                                 MARCAS_V.get(lam.get("color_resalta", "arena"), MARCAS_V["arena"]))
        with L.entra(t1 - 0.1, 0.5, "sube"):
            L.rico(dl, m, yd, "sans", pd, TINTA, 1.38, tracking=0)
    y_tc = y0 + ch
    if lam.get("credito"):
        credito_foto(L, lam["credito"], 40, fy1 - 22, vertical=True)
    # tareas: tres tarjetas flotantes en cascada que bajan de la foto al fondo
    pie_y = h - m * 0.9 - 52
    cw = 660
    gap = 24
    for px_k in range(30, 23, -1):
        altos = []
        for t in tareas:
            n = len(envolver_rico(t["texto"], "sans", px_k, cw - 44 - 72 - 30 - 30))
            altos.append(30 + 22 + 14 + px_k * 1.34 * n + 30)
        bloque = sum(altos) + gap * (len(altos) - 1)
        if pie_y - 46 - bloque >= y_tc + 70:
            break
    y = pie_y - 46 - bloque
    # rótulo como píldora blanca sobre la foto, encima de la primera tarjeta
    x0 = w - m - cw + 60
    with L.entra(t1 + 0.1, 0.4, "fade"):
        chip_color(L, x0 - 2, y - 66, lam.get("rotulo", "Qué harás"), lam.get("color", "salvia"), 24, alto=48,
                   fuerte=True)
    colores = ["salvia", "azul", "arena"]
    for k, (t, a) in enumerate(zip(tareas, altos)):
        x = x0 - k * 80
        with L.entra(t1 + 0.3 + k * 0.22, 0.5, "sube", dy=40, opaco=2.5):
            L.caja(x, y, cw, a, rx=26)
            if t.get("icono") in ILUSTRADOS:
                ilustrado(L, t["icono"], x + 26, y + (a - 80) / 2, 80)
            else:
                tile(L, x + 30, y + 30, 72, t.get("icono", "check"), colores[k % 3])
            ex = x + 30 + 72 + 30
            if t.get("etiqueta"):
                chip_color(L, ex, y + 22, t["etiqueta"], colores[k % 3], 20, alto=36, fuerte=True)
            lns = envolver_rico(t["texto"], "sans", px_k, cw - 44 - 72 - 30 - 30)
            L.rico(lns, ex, y + 30 + 22 + 14 + px_k * 0.82, "sans", px_k, TINTA, 1.34, tracking=0)
        y += a + gap
    # pie: fecha y enlace como chips rellenos (el texto nunca toca el fondo)
    with L.entra(L.ultimo, 0.45, "fade"):
        xx = m
        if lam.get("fecha"):
            xx += chip_color(L, xx, pie_y - 2, f"Cierra el {lam['fecha']}", "arena", 25, "calendario", alto=56) + 14
        if lam.get("enlace"):
            chip_color(L, xx, pie_y - 2, lam["enlace"], "azul", 25, "globo", alto=56)


def sa_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    marca_clave(L, ctx, lam["titulo"], m * 1.0, 92, 60, 2, color=lam.get("color_marca", "salvia"), t0=0.8)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=92, px_min=60, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 6, w - 2 * m, 30, L.ultimo - 0.1)
    fy0 = round(max(yb + 190, h * 0.40))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, fy0, w, h - fy0, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    # la hoja del calendario con el día de cierre, montada sobre el canto de la foto
    cal_w, cal_h = 250, 300
    cx = w - m - cal_w + 20
    _cal_hoja(L, cx, fy0 - 170, cal_w, cal_h, lam.get("mes", "Diciembre"), str(lam.get("dia", 18)),
              lam.get("pie_dia", "Último día"), 0.45)
    bw = cx - 24 - (m - 20)
    sin_fecha = {k: v for k, v in lam.items() if k != "fecha"}
    bh, clic = _navegador_postula(L, sin_fecha, m - 20, fy0 - 40, bw, t0=0.7, hoja=lam.get("hoja", "lavanda"))
    if lam.get("bio"):
        _notif_bio(L, lam, w - m + 30, min(h - 150, fy0 - 40 + bh + 50), clic + 0.2)


def sa_cierre(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    col = 0                                        # Clawd va a la derecha de la tarjeta, sobre el fondo
    if lam.get("clawd"):
        col = max(300, LM._medidas_clawd(LM._cfg_clawd(lam), w)[1] + 50)
    x0, cw = m - 24, w - 2 * m + 48 - col
    px, ls = ajustar_rico(lam["titulo"], "serif", cw - 112, 2, 100, 64)
    a_t = px * 1.08 * (len(ls) - 1) + px * 1.1
    ch = 58 + a_t + 40 + (100 + 24 + 52 if col else 100) + 52
    y0 = h - m * 0.85 - 75 - 50 - ch
    fy1 = round(y0 + 150)
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, 0, w, fy1, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    _barra_nav(L, {k: v for k, v in lam.items() if k != "estado"}, ctx)
    with L.entra(0.2, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(x0, y0, cw, ch, rx=34)
    if col:
        L.repisas.append((x0 + cw + 30, w - m * 0.2, y0 + ch - 80))
    with L.palabras(0.4):
        yb = L.rico(ls, x0 + 56, y0 + 58 + px * 0.8, "serif", px, TINTA, 1.08, tracking=-1.4)
    t1 = L.ultimo
    _sello_cierre(L, lam, w - m - 100, y0 - 60, t1 + 0.4, giro=10)
    _enlace_y_fecha(L, lam, x0 + 56, yb + px * 0.3 + 40, t1, apilar=bool(col))
    if lam.get("aviso"):
        aviso_pie(L, ctx, lam["aviso"], t1 + 0.3)


# ================================================================ 8. REVISTA (editorial de columnas)
# Página de revista: filete grueso bajo el logo, titular muy grande, columnas con filetes finos,
# cifras en serif (los datos de la convocatoria: dos coordinaciones, cierre el 18) y chips.

def _filete(L, x1, x2, y, sw=1.5, op=0.85, t0=0.2):
    with L.entra(t0, 0.5, "dibuja"):
        L.capas.append(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{TINTA}" '
                       f'stroke-opacity="{op}" stroke-width="{sw}"/>')


def _cabecera_revista(L, ctx, izq, der=None, y=None, abierta=True):
    """Cabecera de página: texto a la izquierda, chip «Abierta» o texto a la derecha y filete."""
    w, m = ctx["w"], ctx["m"]
    y = y or m * 0.95
    with L.entra(0.0, 0.4, "fade"):
        L.plano(izq, m, y, "sans", 500, 24, TINTA)
        if der:
            L.plano(der, w - m - (150 if abierta else 0), y, "sans", 500, 24, MUTED, ancla="end")
        if abierta:
            chip_abierta(L, w - m, y - 31)
    _filete(L, m, w - m, y + 26, 2.5, 1, 0.1)
    return y + 26


def _cifra(L, x, y, num, texto, t0, px=150, ancho_txt=340):
    """Cifra grande en serif y su explicación sans debajo. y es la base de la cifra. Devuelve la base
    de la última línea de la explicación."""
    ls = envolver_rico(texto, "sans", 28, ancho_txt)
    with L.entra(t0, 0.5, "sube", dy=20):
        L.plano(num, x - px * 0.04, y, "serif", 500, px, TINTA, tracking=-4)
        return L.rico(ls, x, y + 52, "sans", 28, TINTA, 1.3, tracking=0)


def _pastillas_columna(L, x, y_fin, etiquetas, iconos, t0, px=24):
    """Etiquetas blancas apiladas (de abajo hacia arriba) sobre una foto."""
    n = len(etiquetas)
    for k, (e, ic) in enumerate(zip(etiquetas, iconos)):
        y = y_fin - (n - k) * 66
        tw = ancho(e, "sans", 500, px) + 52 + (40 if ic else 0)
        with L.entra(t0 + k * 0.12, 0.4, "sube", dy=12):
            L.caja(x, y, tw, 54, fill=BLANCO, rx=27, sombra="sombra2")
            tx = x + 26
            if ic:
                icono_v(L, ic, tx - 8, y + 9, 36, TINTA, 2.4)
                tx += 40
            L.plano(e, tx, y + 36, "sans", 500, px, TINTA)


def re_portada(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yl = logo_arriba(L, ctx)
    if lam.get("estado"):
        estado(L, lam["estado"], w - m, m * 0.62 - 6, ancla="end")
    _filete(L, m, w - m, yl + 34, 2.5, 1, 0.1)
    marca_clave(L, ctx, lam["titulo"], yl + 62, 134, 84, 2, color="arena", t0=0.9)
    yb, px = titular(L, ctx, lam["titulo"], yl + 62, px_max=134, px_min=84, max_l=2)
    t1 = L.ultimo
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 6, w - 2 * m, 33, t1 - 0.2, color=TINTA)
    yg = yb + 54
    _filete(L, m, w - m, yg - 26, 1.5, 0.35, t1)
    pw = round(w * 0.53)
    with L.entra(0.1, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, yg, pw, h - yg, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    # columna de cifras: los datos de la convocatoria, cada cifra con su marcatexto de color
    xc = pw + 50
    cifras = lam.get("cifras") or [["2", "coordinaciones abiertas"], ["18", "de diciembre cierra la convocatoria"]]
    yy = yg + 128
    for k, (num, txt) in enumerate(cifras[:2]):
        nw = ancho(num, "serif", 500, 150) - 4 * len(num)
        with L.entra(t1 + 0.3 + k * 0.3, 0.45, "barre", caja=(xc - 20, yy - 90, nw + 50, 100)):
            L.resaltador(xc - 10, yy - 62, nw + 22, 66, MARCAS_V[["azul", "salvia"][k % 2]])
        yf = _cifra(L, xc, yy, num, txt, t1 + 0.1 + k * 0.3, px=150, ancho_txt=w - m - xc)
        if k == 0:
            _filete(L, xc, w - m, yf + 44, 1.5, 0.35, t1 + 0.3)
        yy = yf + 44 + 150
    # los puestos: dos fichas grandes montadas sobre el canto de abajo de la foto
    puestos = lam.get("puestos", [])[:2]
    cw = pw - 6
    y = h - m * 0.75
    altos = [_alto_ficha_puesto(p, cw) for p in puestos]
    y -= sum(altos) + 22 * (len(altos) - 1)
    for k, (p, a) in enumerate(zip(puestos, altos)):
        _ficha_puesto_grande(L, m - 40 + k * 24, y, cw - 24, p, k, t1 + 0.6 + k * 0.2, hoja=["azul", "salvia"][k % 2])
        y += a + 22
    flecha_desliza(L, xc + 30, h - m * 1.45, L.fin_anim, 110)
    ctx["life_izq"] = False


def _alto_ficha_puesto(p, cw, ti=100, pn=38):
    n = len(envolver_rico(p["nombre"], "sans", pn, cw - ti - 84, 600)[:2])
    return 34 + pn * 1.1 * n + 12 + 27 * 1.3 + 34 if True else 0


def _ficha_puesto_grande(L, x, y, cw, p, k, t0, hoja=None, ti=100, pn=38):
    """Ficha grande de un puesto (portada): icono ilustrado en su cuadro, nombre en una o dos líneas,
    resumen y una hoja de color que asoma detrás."""
    ls = envolver_rico(p["nombre"], "sans", pn, cw - ti - 84, 600)[:2]
    a = _alto_ficha_puesto(p, cw, ti, pn)
    with L.entra(t0, 0.5, "sube", dy=30, opaco=2.5):
        if hoja:
            hoja_color(L, x + 18, y - 14, cw, a, hoja, giro=[2.2, -2.0][k % 2])
        L.caja(x, y, cw, a, rx=30)
        tile(L, x + 28, y + (a - ti) / 2, ti, p.get("icono", "maletin"), ["azul", "salvia"][k % 2])
        tx = x + 28 + ti + 28
        yb = L.rico(ls, tx, y + 34 + pn * 0.82, "sans", pn, TINTA, 1.1, peso=600, tracking=-0.3)
        if p.get("resumen"):
            L.plano(p["resumen"], tx, yb + 12 + 27 * 1.05, "sans", 400, 27, MUTED)
    return a


def re_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    yc = _cabecera_revista(L, ctx, lam.get("cabecera", "Convocatoria ClaudeTec"), lam.get("sub_cabecera", "Coordinación"))
    yb, px = titular(L, ctx, lam["titulo"], yc + 36, px_max=100, px_min=64, max_l=2)
    t1 = L.ultimo
    yg = yb + 50
    pw = round(w * 0.40)
    with L.entra(0.1, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, yg, pw, h - yg, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    _pastillas_columna(L, m * 0.6, h - m * 0.7, [t.get("etiqueta", "") for t in tareas],
                       [t.get("icono") for t in tareas], t1)
    if lam.get("credito"):
        credito_foto(L, lam["credito"], pw - 8, h - 24, vertical=True)
    # v5: la columna de texto va en una hoja blanca (el texto del puesto nunca toca el fondo), con una
    # hoja de color del puesto que asoma detrás; se sale por la derecha y por abajo como una página
    cx0, cy0 = pw + 34, yg - 8
    with L.entra(t1 - 0.15, 0.5, "sube", dy=40, opaco=2.5):
        hoja_color(L, cx0 + 22, cy0 - 20, w - cx0 + 60, h - cy0 + 60, lam.get("color", "salvia"), giro=2.0)
    with L.entra(t1 - 0.05, 0.55, "sube", dy=50, opaco=2.5):
        L.caja(cx0, cy0, w - cx0 + 60, h - cy0 + 60, rx=30)
    xr = cx0 + 40
    cw = w - m * 0.6 - xr
    fin = h - m * 0.75 - 58 - 34
    for pd in range(46, 27, -2):
        dl = envolver_rico(lam.get("descripcion", ""), "serif", pd, cw)
        for px_t in range(31, 22, -1):
            sep = round(px_t * 1.1)
            alto = 48 + pd * 1.24 * len(dl) + 34 + 40 + 40 + alto_tareas(cw, tareas, px_t, sep, 56)
            if cy0 + alto <= fin:
                break
        if cy0 + alto <= fin:
            break
    # lo que sobra abre las tareas y el aire bajo la descripción (sin franja vacía al pie de la hoja)
    sobra = max(0, fin - (cy0 + alto))
    sep += round(min(56, sobra / (len(tareas) + 2)))
    aire = min(60, sobra - (sep - round(px_t * 1.1)) * (len(tareas) - 1)) * 0.5 if sobra else 0
    with L.entra(t1, 0.4, "dibuja"):
        L.capas.append(f'<line x1="{xr}" y1="{cy0 + 30}" x2="{xr + 70}" y2="{cy0 + 30}" stroke="{TEJA}" stroke-width="4"/>')
    yd = cy0 + 48 + pd * 0.82 + max(0, aire)
    if lam.get("resalta"):
        tr = LC.frase_en(dl, lam["resalta"], xr, yd, "serif", pd, 1.24)
        for j, (a_, b_, base) in enumerate(tr):
            with L.entra(t1 + 0.8 + j * 0.12, 0.4, "barre", caja=(a_ - 8, base - pd, b_ - a_ + 20, pd * 1.4)):
                L.resaltador(a_ - 2, base - pd * 0.84, b_ - a_ + 4, pd * 1.08,
                             MARCAS_V.get(lam.get("color_resalta", "arena"), MARCAS_V["arena"]))
    with L.palabras(t1 + 0.1, por=0.04, dur=0.3):
        L.rico(dl, xr, yd, "serif", pd, TINTA, 1.24, tracking=-0.4)
    yy = yd + pd * 1.24 * (len(dl) - 1) + 34 + max(0, aire)
    _filete(L, xr, w - m * 0.6, yy, 1.5, 0.3, t1 + 0.6)
    with L.entra(t1 + 0.7, 0.4, "fade"):
        chip_color(L, xr, yy + 18, lam.get("rotulo", "Qué harás"), lam.get("color", "salvia"), 22, alto=42, fuerte=True)
    filas_tareas(L, xr, yy + 80, cw, tareas, t1 + 0.8, px_t, sep, 56)
    if lam.get("fecha"):
        with L.entra(L.ultimo, 0.4, "fade"):
            chip_color(L, xr, h - m * 0.75 - 58, f"Cierra el {lam['fecha']}", "arena", 24, "calendario", alto=56)


def re_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yc = _cabecera_revista(L, ctx, lam.get("cabecera", "Convocatoria ClaudeTec"), lam.get("sub_cabecera", "Postulación"))
    yb, px = titular(L, ctx, lam["titulo"], yc + 36, px_max=96, px_min=60, max_l=2)
    t1 = L.ultimo
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 30, t1 - 0.2)
    yg = yb + 60
    # izquierda: el día de cierre como cifra de revista
    dia = str(lam.get("dia", 18))
    dw = ancho(dia, "serif", 500, 300) - 10 * len(dia)
    with L.entra(t1 + 0.4, 0.5, "barre", caja=(m - 30, yg + 60, dw + 60, 220)):
        L.resaltador(m - 14, yg + 120, dw + 20, 140, MARCAS_V["arena"])
    with L.entra(t1, 0.5, "sube", dy=20):
        L.plano(dia, m - 8, yg + 250, "serif", 500, 300, TINTA, tracking=-10)
        L.plano(lam.get("mes_txt", "de diciembre"), m, yg + 318, "serif", 400, 46, TINTA, tracking=-0.8)
        L.plano(lam.get("pie_dia", "Último día para postularte"), m, yg + 362, "sans", 400, 25, MUTED)
    # derecha: el navegador con el formulario, se sale por la derecha
    bx = m + 400
    bw = w - bx + 60
    sin_fecha = {k: v for k, v in lam.items() if k != "fecha"}
    puestos = lam.get("puestos", [])
    bh = 72 + 40 + 50 + 36 + len(puestos) * 86 + 30 + 64 + 44
    with L.entra(t1 + 0.05, 0.5, "sube", dy=30, opaco=2.5):
        hoja_color(L, bx - 26, yg - 22, bw, bh + 16, lam.get("hoja", "azul"), giro=-2.4)
    with L.entra(t1 + 0.2, 0.6, "sube", dy=50, opaco=2.5):
        y0 = ventana_web(L, bx, yg, bw, bh, lam.get("enlace", "claudetec.com"))
        L.plano(lam.get("pagina", "Convocatoria"), bx + 44, y0 + 76, "serif", 500, 40, TINTA, tracking=-0.6)
        L.plano(lam.get("elige", "Elige la coordinación"), bx + 44, y0 + 122, "sans", 500, 23, MUTED)
    yy = y0 + 160
    vis = w - bx - 30
    for k, p in enumerate(puestos):
        with L.entra(t1 + 0.6 + k * 0.15, 0.4, "sube", dy=10):
            opcion(L, bx + 44, yy, p if isinstance(p, str) else p["nombre"], activa=(k == 0), w_=vis - 88, px=25,
                   icono_=_icono_puesto(p, k), color="azul")
        yy += 86
    yy += 14
    llega = t1 + 1.6
    clic = llega + 0.12
    with L.entra(t1 + 1.1, 0.4, "fade"):
        bx0, btw = boton(L, bx + 44, yy, lam.get("boton", "Postularme"), 27, presion=L.pulso(clic))
    L.cursor(bx0 + btw - 22, yy + 38, 62, llega, sale=False)
    # abajo: tira de foto a sangre con la otra vía montada sobre su canto
    fy0 = round(max(yg + bh + 70, yg + 400, h * 0.70))
    with L.entra(0.1, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], 0, fy0, w, h - fy0, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    _filete(L, m, w - m, fy0 - 30, 1.5, 0.3, t1)
    if lam.get("bio"):
        _notif_bio(L, lam, w - m + 20, fy0 - 48, clic + 0.2)


# ================================================================ 9. WEB y FICHA (para mezclar con el expediente)
# Convocatoria v4: a Ramses le gustaron la portada y el cierre del expediente y pidió láminas
# interiores con otros diseños que conversen con las carpetas: la página de claudetec.com en una
# ventana de navegador con el cursor (`web`) y la ficha pastel tipo artifact con chips, casillas y
# botón (`ficha`). Se mezclan con `foto` (que acepta `pestana` y `otra`) y con `sangre`.

def _ventana_grande(L, ctx, y, url, t0, x=None, hoja=None):
    """Navegador grande que se sale por la derecha y por abajo; con `hoja` (un color), una hoja de
    color asoma detrás por la izquierda. Devuelve (x, y0 del contenido, vis)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    x = m - 10 if x is None else x
    if hoja:
        with L.entra(t0 - 0.15, 0.5, "sube", dy=40, opaco=2.5):
            hoja_color(L, x - 26, y + 30, w - x + 60, h - y + 60, hoja, giro=-2.2)
    with L.entra(t0, 0.6, "sube", dy=50, opaco=2.5):
        y0 = ventana_web(L, x, y, w - x + 60, h - y + 60, url)
    return x, y0, w - x - m + 20


def _opcion_puesto(L, x, y, w_, h_, p, k, activa, t0):
    """Tarjeta de opción de una coordinación: icono, nombre, resumen y el círculo de selección."""
    with L.entra(t0, 0.45, "sube", dy=16, opaco=2):
        L.caja(x, y, w_, h_, fill=MARCAS_V["azul"] if activa else BLANCO, rx=24, sombra=None,
               stroke=TINTA if activa else LINEA, sw=2.4 if activa else 1.5)
        tile(L, x + 28, y + 28, 72, p.get("icono", "maletin"), ["azul", "salvia"][k % 2])
        cx, cy = x + w_ - 44, y + 52
        L.capas.append(f'<circle cx="{cx}" cy="{cy}" r="15" fill="none" stroke="{TINTA}" stroke-width="2.4"/>')
        if activa:
            L.capas.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="{TINTA}"/>')
        ls = envolver_rico(p["nombre"], "sans", 29, w_ - 56, 600)
        L.rico(ls, x + 28, y + 28 + 72 + 30 + 29 * 0.8, "sans", 29, TINTA, 1.2, peso=600, tracking=0)
        yb = y + 28 + 72 + 30 + 29 * 0.8 + 29 * 1.2 * (len(ls) - 1)
        if p.get("resumen"):
            rs = envolver_rico(p["resumen"], "sans", 23, w_ - 56)
            L.rico(rs, x + 28, yb + 38, "sans", 23, MUTED, 1.3, tracking=0)


def _alto_opcion(p, w_):
    n = len(envolver_rico(p["nombre"], "sans", 29, w_ - 56, 600))
    r = len(envolver_rico(p.get("resumen", ""), "sans", 23, w_ - 56)) if p.get("resumen") else 0
    return 28 + 72 + 30 + 29 * 0.8 + 29 * 1.2 * (n - 1) + (38 + 23 * 1.3 * (r - 1) if r else 0) + 34


def web_postula(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=84, px_min=56, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 30, L.ultimo - 0.1)
    t1 = L.ultimo
    x, y0, vis = _ventana_grande(L, ctx, yb + 56, lam.get("enlace", "claudetec.com"), t1 - 0.3,
                                 hoja=lam.get("hoja", "lavanda"))
    xi, iw = x + 44, vis - 88
    puestos = [p if isinstance(p, dict) else {"nombre": p} for p in lam.get("puestos", [])][:2]
    ow = (iw - 20) / 2
    oh = max(_alto_opcion(p, ow) for p in puestos) if puestos else 0
    fh = 230 if lam.get("foto") else 0
    contenido = fh + 156 + oh + 40 + 64 + (150 if lam.get("bio") else 0)
    g = clamp((h - m * 0.6 - y0 - contenido) / 4, 0, 60)
    yy = y0
    if lam.get("foto"):
        # la cabecera de la página: foto a lo ancho de la ventana
        fh += g
        with L.entra(t1 - 0.1, 0.6, "fade"):
            L.foto_bloque(lam["foto"], x, y0, w - x + 60, fh, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
        yy += fh
    yy += g
    with L.entra(t1 + 0.1, 0.4, "fade"):
        L.plano(lam.get("pagina", "Convocatoria de directores"), xi, yy + 76, "serif", 500, 48, TINTA, tracking=-0.8)
        L.plano(lam.get("elige", "Elige la coordinación"), xi, yy + 122, "sans", 500, 25, MUTED)
    yy += 156
    oh += g
    for k, p in enumerate(puestos):
        _opcion_puesto(L, xi + k * (ow + 20), yy, ow, oh, p, k, k == 0, t1 + 0.3 + k * 0.15)
    yy += oh + 40
    tb = t1 + 0.8
    llega, clic = tb + 0.5, tb + 0.62
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, xi, yy, lam.get("boton", "Postularme"), 27, presion=L.pulso(clic))
        if lam.get("fecha"):
            chip_color(L, xi + btw + 20, yy + 4, f"Cierra el {lam['fecha']}", "arena", 24, "calendario", alto=56)
    L.cursor(bx0 + btw - 22, yy + 38, 62, llega, sale=False)
    if lam.get("bio"):
        _notif_bio(L, lam, w - m + 30, min(h - 150, yy + 110 + g), clic + 0.2)


def web_puesto(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    tareas = _tareas(lam)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=78, px_min=54, max_l=2)
    t1 = L.ultimo
    x, y0, vis = _ventana_grande(L, ctx, yb + 50, lam.get("enlace", "claudetec.com"), t1 - 0.3,
                                 hoja=lam.get("hoja", lam.get("color", "salvia")))
    xi, iw = x + 44, vis - 88
    fh = lam.get("alto_foto_px", 290)
    with L.entra(t1 - 0.1, 0.6, "fade"):
        L.foto_bloque(_fotos(lam, 1)[0][0], x, y0, w - x + 60, fh, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    if lam.get("credito"):
        credito_foto(L, lam["credito"], w - 20, y0 + 46)
    _pastillas_foto(L, xi, y0 + fh - 78, [t.get("etiqueta", "") for t in tareas], t1 + 0.1,
                    iconos=[t.get("icono") for t in tareas])
    yy = y0 + fh + 40
    with L.entra(t1 + 0.2, 0.4, "fade"):
        cabecera_puesto(L, xi, yy, iw, lam.get("puesto", ""), lam.get("sub"), lam.get("icono", "maletin"),
                        lam.get("color", "salvia"), lam.get("chip", "Abierta"))
    yy += 76 + 30
    fin = h - m * 0.75 - 64 - 30
    for pd in range(40, 25, -1):
        dl = envolver_rico(lam.get("descripcion", ""), "serif", pd, iw)
        for px_t in range(31, 22, -1):
            sep = round(px_t * 0.95)
            alto = pd * 1.3 * len(dl) + 24 + 30 + 40 + alto_tareas(iw, tareas, px_t, sep, 56)
            if yy + alto <= fin:
                break
        if yy + alto <= fin:
            break
    yd = yy + pd * 0.8
    if lam.get("resalta"):
        tr = LC.frase_en(dl, lam["resalta"], xi, yd, "serif", pd, 1.3)
        for j, (a_, b_, base) in enumerate(tr):
            with L.entra(t1 + 0.9 + j * 0.12, 0.4, "barre", caja=(a_ - 8, base - pd, b_ - a_ + 20, pd * 1.4)):
                L.resaltador(a_ - 2, base - pd * 0.84, b_ - a_ + 4, pd * 1.08,
                             MARCAS_V.get(lam.get("color_resalta", "arena"), MARCAS_V["arena"]))
    with L.palabras(t1 + 0.3, por=0.04, dur=0.3):
        L.rico(dl, xi, yd, "serif", pd, TINTA, 1.3, tracking=-0.3)
    yy = yd + pd * 1.3 * (len(dl) - 1) + 30
    with L.entra(t1 + 0.5, 0.4, "dibuja"):
        L.linea(xi, yy, xi + iw, yy, "#ece8df", 1.5)
    with L.entra(t1 + 0.55, 0.4, "fade"):
        chip_color(L, xi, yy + 16, lam.get("rotulo", "Qué harás"), lam.get("color", "salvia"), 21, alto=40, fuerte=True)
    yy = filas_tareas(L, xi, yy + 72, iw, tareas, t1 + 0.6, px_t, sep, 56) + 30
    tb = t1 + 1.2
    llega, clic = tb + 0.5, tb + 0.62
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, xi, yy, lam.get("boton", "Postularme"), 26, presion=L.pulso(clic))
        if lam.get("fecha"):
            chip_color(L, xi + btw + 20, yy + 4, f"Cierra el {lam['fecha']}", "arena", 24, "calendario", alto=56)
    L.cursor(bx0 + btw - 22, yy + 38, 60, llega, sale=False)


def _casilla(L, cx, cy, r, t0, color=TINTA):
    """Casilla redonda que se palomea (en la lámina fija sale palomeada)."""
    L.capas.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="none" stroke="{color}" stroke-width="2.2"/>')
    with L.entra(t0, 0.3, "escala", centro=(cx, cy)):
        L.capas.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{color}"/>')
    with L.entra(t0 + 0.1, 0.3, "dibuja"):
        L.camino(f"M{cx - r * 0.42:.1f} {cy + r * 0.02:.1f} L{cx - r * 0.1:.1f} {cy + r * 0.34:.1f} "
                 f"L{cx + r * 0.46:.1f} {cy - r * 0.32:.1f}", BLANCO, 2.8)


def ficha_puesto(L, lam, ctx):
    """Ficha pastel tipo artifact: chips arriba, el puesto en serif, la descripción con marcatexto
    blanco, las tareas como renglones blancos con casilla que se palomea y el botón con el cursor.
    Detrás asoma la ficha de la otra vacante, como en el expediente."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    tareas = _tareas(lam)
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=78, px_min=54, max_l=2)
    t1 = L.ultimo
    pastel = TILES.get(lam.get("color", "salvia"), lam.get("color"))
    y = yb + 112
    if lam.get("otra"):
        ox, oy = m + 160, y - 74
        op = TILES.get(lam.get("otra_color", "arena"), lam.get("otra_color"))
        with L.entra(t1 - 0.4, 0.5, "sube", dx=80, dy=0, opaco=2.5):
            L.capas.append(f'<g transform="rotate(2.6 {ox + 400:.1f} {oy + 300:.1f})">')
            L.caja(ox, oy, w - ox + 60, 600, fill=_mezcla(op, fondo, 0.25), rx=34, sombra="sombra2")
            tile(L, ox + 30, oy + 16, 44, lam.get("otra_icono", "maletin"), BLANCO, rx=12)
            L.plano(lam["otra"], ox + 92, oy + 47, "sans", 600, 24, _mezcla(TINTA, op, 0.75))
            L.capas.append("</g>")
    x = m - 10
    cw = w - x + 60
    vis = w - x - m + 20
    xi, iw = x + 48, vis - 96
    # tamaños: lo que no cabe achica la letra; lo que sobra abre las tareas
    for px_t in range(30, 23, -1):
        dl = envolver_rico(lam.get("descripcion", ""), "sans", px_t + 2, iw)
        filas = [envolver_rico(t["texto"], "sans", px_t, iw - 22 - 56 - 24 - 84) for t in tareas]
        alto_f = [max(88, px_t * 1.34 * len(f) + 44) for f in filas]
        contenido = 48 + 96 + 34 + 70 + (px_t + 2) * 1.38 * len(dl) + 36 + sum(alto_f) + 16 * len(tareas) + 30 + 64
        if y + contenido <= h - m * 0.7:
            break
    extra = clamp((h - m * 0.7 - y - contenido) / (len(tareas) + 3), 0, 26)
    banda = 48 + 96 + 34
    with L.entra(t1 - 0.2, 0.6, "sube", dy=50, opaco=2.5):
        # v5: tarjeta blanca tipo artifact con la banda de arriba en el color del puesto (el color va en
        # acentos, no en un bloque pastel completo) y una hoja de color que asoma abajo a la izquierda
        hoja_color(L, x - 22, y + banda + 40, cw, h - y, lam.get("color_hoja", "arena"), giro=-2.0)
        L.caja(x, y, cw, h - y + 60, fill=BLANCO, rx=36)
        L.capas.append(f'<path d="M{x} {y + banda} V{y + 36} Q{x} {y} {x + 36} {y} H{x + cw} V{y + banda} Z" '
                       f'fill="{HOJAS.get(lam.get("color", "salvia"), pastel)}"/>')
        tile(L, xi, y + 48, 96, lam.get("icono", "maletin"), BLANCO, rx=26)
    # chips a la derecha del icono
    with L.entra(t1 + 0.1, 0.4, "fade"):
        cxx = xi + 96 + 24
        cy = y + 48 + 22
        pw = ancho(lam.get("sub", "Coordinación"), "sans", 500, 23) + 48
        L.caja(cxx, cy, pw, 50, fill=BLANCO, rx=25, sombra=None)
        L.plano(lam.get("sub", "Coordinación"), cxx + 24, cy + 33, "sans", 500, 23, TINTA)
        cxx += pw + 12
        cxx += chip_abierta(L, cxx, cy + 3, lam.get("chip", "Abierta"), ancla="start") + 12
        if lam.get("fecha") and cxx + 260 < xi + iw:
            L.pildora(f"Cierra el {lam['fecha']}", cxx, cy, 22, icono="calendario", alto=50, fill=BLANCO, stroke=BLANCO)
    yy = y + 48 + 96 + 34 + extra
    with L.palabras(t1 + 0.2, por=0.06):
        L.plano(lam.get("puesto", ""), xi, yy + 56, "serif", 500, 64 if len(lam.get("puesto", "")) < 20 else 54, TINTA,
                tracking=-1.2)
    yy += 70 + extra
    pd = px_t + 2
    col_p0 = lam.get("color", "salvia")
    yd = yy + pd * 0.8
    if lam.get("resalta"):
        tr = LC.frase_en(dl, lam["resalta"], xi, yd, "sans", pd, 1.38)
        for j, (a_, b_, base) in enumerate(tr):
            with L.entra(t1 + 0.7 + j * 0.12, 0.4, "barre", caja=(a_ - 8, base - pd, b_ - a_ + 20, pd * 1.4)):
                L.resaltador(a_ - 2, base - pd * 0.86, b_ - a_ + 4, pd * 1.12,
                             MARCAS_V.get(lam.get("color_resalta", col_p0), MARCAS_V["arena"]))
    with L.entra(t1 + 0.4, 0.4, "fade"):
        L.rico(dl, xi, yd, "sans", pd, TINTA, 1.38, tracking=0)
    yy += pd * 1.38 * len(dl) + 36 + extra
    colores = ["salvia", "azul", "arena", "lavanda", "rosa"]
    col_p = lam.get("color", "salvia")
    otros = [c for c in colores if c != col_p]
    for k, (t, f, a) in enumerate(zip(tareas, filas, alto_f)):
        tk = t1 + 0.6 + k * 0.25
        with L.entra(tk, 0.45, "sube", dy=14, opaco=2):
            L.caja(xi, yy, iw, a, fill="#f6f3ec", rx=22, sombra=None)
            if t.get("icono") in ILUSTRADOS:
                ilustrado(L, t["icono"], xi + 18, yy + (a - 62) / 2, 62)
            else:
                tile(L, xi + 22, yy + (a - 56) / 2, 56, t.get("icono", "check"), otros[k % len(otros)])
            L.rico(f, xi + 22 + 56 + 24, yy + (a - px_t * 1.34 * (len(f) - 1)) / 2 + px_t * 0.34, "sans", px_t,
                   TINTA, 1.34, tracking=0)
        _casilla(L, xi + iw - 40, yy + a / 2, 16, tk + 0.6, VIVOS.get(col_p, TINTA))
        yy += a + 16 + extra
    yy += 14
    tb = t1 + 1.6
    llega, clic = tb + 0.45, tb + 0.57
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, xi, yy, lam.get("boton", "Postularme"), 26, presion=L.pulso(clic))
        if lam.get("enlace"):
            icono(L, "globo", xi + btw + 26, yy + 18, 28, TINTA, 2.4)
            L.plano(lam["enlace"], xi + btw + 64, yy + 41, "sans", 500, 25, TINTA)
    L.cursor(bx0 + btw - 24, yy + 38, 60, llega, sale=False)


def ficha_postula(L, lam, ctx):
    """Postulación como ficha pastel tipo artifact: las dos coordinaciones como opciones grandes,
    dónde y cuándo en chips, y el botón con el cursor."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb, _ = titular(L, ctx, lam["titulo"], m * 1.0, px_max=80, px_min=56, max_l=2)
    if lam.get("texto"):
        yb = bajada(L, ctx, lam["texto"], m, yb + 4, w - 2 * m, 29, L.ultimo - 0.1)
    t1 = L.ultimo
    pastel = TILES.get(lam.get("color", "arena"), lam.get("color"))
    x = m - 10
    y = yb + 70
    vis = w - x - m + 20
    xi, iw = x + 48, vis - 96
    banda = 44 + 72 + 40
    with L.entra(t1 - 0.2, 0.6, "sube", dy=50, opaco=2.5):
        hoja_color(L, x - 22, y + banda + 40, w - x + 60, h - y, lam.get("color_hoja", "lavanda"), giro=-2.0)
        L.caja(x, y, w - x + 60, h - y + 60, fill=BLANCO, rx=36)
        L.capas.append(f'<path d="M{x} {y + banda} V{y + 36} Q{x} {y} {x + 36} {y} H{w + 60} V{y + banda} Z" '
                       f'fill="{HOJAS.get(lam.get("color", "arena"), pastel)}"/>')
        tile(L, xi, y + 44, 72, "maletin", BLANCO, rx=20)
        L.plano(lam.get("encabezado", "Tu postulación"), xi + 96, y + 44 + 50, "serif", 500, 46, TINTA, tracking=-0.8)
    puestos = [p if isinstance(p, dict) else {"nombre": p} for p in lam.get("puestos", [])][:2]
    ow = (iw - 20) / 2
    oh = max(_alto_opcion(p, ow) for p in puestos) if puestos else 0
    resto = h - m * 0.7 - (y + 44 + 72) - (30 + 26 + oh + 44 + 26 + 92 + 44 + 64)
    g = clamp(resto / 4, 20, 60)
    yy = y + 44 + 72 + 30 + g
    with L.entra(t1 + 0.1, 0.4, "fade"):
        etiqueta(L, lam.get("elige", "Elige la coordinación"), xi, yy, TINTA, 24)
    yy += 26
    for k, p in enumerate(puestos):
        _opcion_puesto(L, xi + k * (ow + 20), yy, ow, oh, p, k, k == 0, t1 + 0.3 + k * 0.15)
    yy += oh + 44 + g
    with L.entra(t1 + 0.6, 0.4, "fade"):
        etiqueta(L, lam.get("donde", "Dónde y cuándo"), xi, yy, TINTA, 24)
    yy += 26
    xx = xi
    for k, (ic, txt, col) in enumerate([("globo", lam.get("enlace", ""), "azul"),
                                        ("calendario", f"Cierra el {lam.get('fecha', '')}", "salvia")]):
        tw = ancho(txt, "sans", 600, 26) + 120
        with L.entra(t1 + 0.7 + k * 0.15, 0.4, "sube", dy=12, opaco=2):
            L.caja(xx, yy, tw, 92, fill=HOJAS.get(col, col), rx=22, sombra=None)
            ilustrado(L, ic, xx + 16, yy + 16, 60)
            L.plano(txt, xx + 96, yy + 56, "sans", 600, 26, TINTA)
        xx += tw + 16
    yy += 92 + 44 + g
    tb = t1 + 1.1
    llega, clic = tb + 0.45, tb + 0.57
    with L.entra(tb, 0.4, "fade"):
        bx0, btw = boton(L, xi, yy, lam.get("boton", "Postularme"), 26, presion=L.pulso(clic))
        if lam.get("bio"):
            icono(L, "enlace", xi + btw + 26, yy + 18, 28, TINTA, 2.4)
            L.plano(lam["bio"], xi + btw + 64, yy + 41, "sans", 500, 25, TINTA)
    L.cursor(bx0 + btw - 24, yy + 38, 60, llega, sale=False)


# ================================================================ despacho

DISENOS = {
    "foto": {"portada": foto_portada, "puesto": foto_puesto, "postula": foto_postula, "cierre": foto_cierre},
    "antes_despues": {"portada": ad_portada, "puesto": ad_puesto, "postula": ad_postula, "cierre": ad_cierre},
    "anotado": {"portada": an_portada, "puesto": an_puesto, "postula": an_postula, "cierre": an_cierre},
    "expediente": {"portada": ex_portada, "puesto": ex_puesto, "postula": ex_postula, "cierre": ex_cierre},
    "chat": {"portada": chat_portada, "puesto": chat_puesto, "postula": chat_postula, "cierre": chat_cierre},
    "collage": {"portada": co_portada, "puesto": co_puesto, "postula": co_postula, "cierre": co_cierre},
    "sangre": {"portada": sa_portada, "puesto": sa_puesto, "postula": sa_postula, "cierre": sa_cierre},
    "revista": {"portada": re_portada, "puesto": re_puesto, "postula": re_postula, "cierre": ex_cierre},
    "web": {"puesto": web_puesto, "postula": web_postula},
    "ficha": {"puesto": ficha_puesto, "postula": ficha_postula},
}


def l_vacante(L, lam, ctx):
    d, p = lam.get("diseno", "foto"), lam.get("parte", "puesto")
    if d not in DISENOS:
        raise SystemExit(f"Lámina vacante: diseño «{d}» desconocido ({', '.join(DISENOS)}).")
    if p not in DISENOS[d]:
        raise SystemExit(f"Lámina vacante: parte «{p}» desconocida ({', '.join(DISENOS[d])}).")
    DISENOS[d][p](L, lam, ctx)


TIPOS_VACANTE = {"vacante": l_vacante}
