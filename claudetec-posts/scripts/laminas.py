#!/usr/bin/env python3
"""Láminas y carruseles 4:5 de ClaudeTec, con la gramática de las guías de Claude.

    python3 scripts/laminas.py encargo.json carpeta_salida/

Un encargo puede ser una lámina suelta ({"tipo": "convocatoria", ...}) o un
carrusel ({"carrusel": true, "fondo": "greige", "laminas": [ ... ]}). En un
carrusel todas las láminas comparten fondo, y el trazo naranja (si se pide)
corre de una lámina a la siguiente como una sola línea.

Lo que viene de las publicaciones de Claude (ver references/patrones-claude.md):
fondo plano de un color en todo el carrusel, titular serif regular con la palabra
clave en serif negrita, una idea por lámina, texto que alterna arriba y abajo,
tarjetas blancas o UI que se salen por un borde con sombra suave, flechas a mano,
puntos de nivel en vez de cifras, la cifra grande va en el texto del post.

Lo que viene de otras cuentas (ver references/otras-cuentas.md): pestaña de
estado en convocatorias, pregunta de elegibilidad primero, ejemplo tachado con
"Mejor así", tarjeta de prompt en mono, datos como resultado tangible
("31 de 40"), serie con nombre.
"""
import base64, json, math, os, re, sys
from html import escape
from PIL import ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from componer import (RAIZ, F, CREMA, TINTA, MUTED, LINEA, SALVIA, NARANJA, FORMATOS,
                      Lienzo, margen)

# ---------------------------------------------------------------- tokens

FONDOS = {                      # medidos en los carruseles de Claude (tanda2.md)
    "greige": "#e3dad0",        # Notion skills
    "arcilla": "#ebc9b9",       # Elegir modelo
    "lavanda": "#cdcada",
    "salvia": "#bcd3cb",
    "marfil": "#f8f6f1",
    "azul": "#c5d3de",
    "crema": CREMA,
}
CARPETAS = {"marfil": "#f8f6f1", "salvia": "#bcd3cb", "lavanda": "#cbc8da",
            "arcilla": "#e8b9a4", "azul": "#c5d3de", "greige": "#e3dad0"}
BLANCO = "#ffffff"
GRIS_UI = "#8a877f"
ESTADO = "#5f7a63"              # punto de "abierta" en convocatorias

SERIF, SANS, MONO = "Claudetec Serif", "Claudetec Sans", "Claudetec Mono"
ARCH = {
    ("serif", 400): "newsreader-latin-400-normal.ttf", ("serif", 500): "newsreader-latin-500-normal.ttf",
    ("serif", 600): "newsreader-latin-600-normal.ttf", ("serif-it", 400): "newsreader-latin-400-italic.ttf",
    ("sans", 400): "dm-sans-latin-400-normal.ttf", ("sans", 500): "dm-sans-latin-500-normal.ttf",
    ("sans", 600): "dm-sans-latin-600-normal.ttf", ("sans-it", 400): "dm-sans-latin-400-italic.ttf",
    ("mono", 400): "dm-mono-latin-400-normal.ttf", ("mono", 500): "dm-mono-latin-500-normal.ttf",
}
_cache = {}


def fnt(fam, peso, px):
    k = (fam, peso, px)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(os.path.join(F, ARCH[(fam, peso)]), px)
    return _cache[k]


def ancho(texto, fam, peso, px):
    return fnt(fam, peso, px).getlength(texto)


# ---------------------------------------------------------------- texto rico

def fichas(texto):
    """'Usa **Claude Code** hoy' -> [('Usa', False), ('Claude', True), ('Code', True), ('hoy', False)]"""
    out = []
    for i, trozo in enumerate(texto.split("**")):
        negrita = i % 2 == 1
        partes = trozo.split()
        if partes and out and trozo[:1] not in (" ", "\n") and re.match(r"^[.,:;!?)»]+", partes[0]):
            # puntuación pegada a la palabra en negrita anterior: va con ella, sin espacio
            p0, n0 = out[-1]
            out[-1] = (p0 + partes[0], n0)
            partes = partes[1:]
        for p in partes:
            out.append((p, negrita))
    return out


def envolver_rico(texto, fam, px, ancho_max, peso=400, peso_neg=600):
    lineas = []
    for parrafo in texto.split("\n"):
        actual, w = [], 0
        for palabra, neg in fichas(parrafo):
            pw = ancho(palabra, fam, peso_neg if neg else peso, px)
            sp = ancho(" ", fam, peso, px) if actual else 0
            if actual and w + sp + pw > ancho_max:
                lineas.append(actual); actual, w = [], 0; sp = 0
            actual.append((palabra, neg)); w += sp + pw
        lineas.append(actual)
    return lineas


def ancho_linea(linea, fam, px, peso=400, peso_neg=600):
    if not linea:
        return 0
    sp = ancho(" ", fam, peso, px)
    return sum(ancho(p, fam, peso_neg if n else peso, px) for p, n in linea) + sp * (len(linea) - 1)


def balancear(texto, fam, px, ancho_max, peso=400):
    """Mismo número de líneas pero más parejas: evita la palabra sola en la última línea."""
    ls = envolver_rico(texto, fam, px, ancho_max, peso)
    if len(ls) < 2 or "\n" in texto:
        return ls
    a = ancho_max
    while a > ancho_max * 0.6:
        prueba = envolver_rico(texto, fam, px, a * 0.97, peso)
        if len(prueba) != len(ls):
            break
        a *= 0.97
        ls = prueba
    return ls


def ajustar_rico(texto, fam, ancho_max, max_lineas, px_max, px_min, peso=400):
    for px in range(px_max, px_min - 1, -2):
        ls = envolver_rico(texto, fam, px, ancho_max, peso)
        if len(ls) <= max_lineas:
            return px, balancear(texto, fam, px, ancho_max, peso)
    return px_min, envolver_rico(texto, fam, px_min, ancho_max, peso)


NOMBRES = {"serif": SERIF, "serif-it": SERIF, "sans": SANS, "sans-it": SANS, "mono": MONO}


class Lam(Lienzo):
    """Lienzo con texto rico, sombras, desenfoque, iconos y trazos a mano."""

    def __init__(self, w, h, fondo):
        super().__init__(w, h, fondo)
        self.defs = ['<filter id="sombra" x="-20%" y="-20%" width="140%" height="160%">'
                     '<feDropShadow dx="0" dy="10" stdDeviation="16" flood-color="#141413" flood-opacity="0.13"/></filter>',
                     '<filter id="sombra2" x="-20%" y="-20%" width="140%" height="160%">'
                     '<feDropShadow dx="0" dy="4" stdDeviation="7" flood-color="#141413" flood-opacity="0.10"/></filter>',
                     '<filter id="borroso" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="22"/></filter>']

    def rico(self, lineas, x, y, fam, px, color, interlinea=1.12, ancla="start", peso=400, peso_neg=600, tracking=-0.5):
        """Pinta líneas de (palabra, negrita). y es la base de la primera línea. Devuelve la base de la última."""
        nombre = NOMBRES[fam]
        estilo = "italic" if fam.endswith("-it") else "normal"
        sal = px * interlinea
        for i, ln in enumerate(lineas):
            wl = ancho_linea(ln, fam, px, peso, peso_neg)
            x0 = x - wl / 2 if ancla == "middle" else (x - wl if ancla == "end" else x)
            yy = y + i * sal
            partes, prev = [], None
            for j, (p, n) in enumerate(ln):
                t = escape(p) + (" " if j < len(ln) - 1 else "")
                partes.append(f'<tspan font-weight="{peso_neg if n else peso}">{t}</tspan>')
            self.capas.append(f'<text x="{x0:.1f}" y="{yy:.1f}" font-family="{nombre}" font-style="{estilo}" '
                              f'font-size="{px}" fill="{color}" letter-spacing="{tracking}" xml:space="preserve">'
                              + "".join(partes) + "</text>")
        return y + (len(lineas) - 1) * sal

    def plano(self, txt, x, y, fam, peso, px, color, ancla="start", tracking=0, opacidad=1):
        nombre = NOMBRES[fam]
        estilo = "italic" if fam.endswith("-it") else "normal"
        op = f' fill-opacity="{opacidad}"' if opacidad < 1 else ""
        self.capas.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{nombre}" font-weight="{peso}" '
                          f'font-style="{estilo}" font-size="{px}" fill="{color}"{op} text-anchor="{ancla}" '
                          f'letter-spacing="{tracking}">{escape(txt)}</text>')

    def caja(self, x, y, w, h, fill=BLANCO, rx=24, sombra="sombra", stroke=None, sw=2, opacidad=1):
        s = f' filter="url(#{sombra})"' if sombra else ""
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        op = f' fill-opacity="{opacidad}"' if opacidad < 1 else ""
        self.capas.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                          f'fill="{fill}"{op}{st}{s}/>')

    def camino(self, d, stroke=TINTA, sw=4, fill="none", extra=""):
        self.capas.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                          f'stroke-linecap="round" stroke-linejoin="round"{extra}/>')

    def foto_bloque(self, ruta, x, y, w, h, rx=0, desenfoque=False, sombra=False, foco="xMidYMid"):
        ruta = ruta if os.path.isabs(ruta) else os.path.join(RAIZ, ruta)
        b64 = base64.b64encode(open(ruta, "rb").read()).decode()
        tipo = "png" if ruta.lower().endswith(".png") else "jpeg"
        cid = f"k{len(self.capas)}"
        if sombra:
            self.caja(x, y, w, h, fill="#000", rx=rx, sombra="sombra")
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>')
        filtro = ' filter="url(#borroso)"' if desenfoque else ""
        pad = 60 if desenfoque else 0
        self.capas.append(f'<g clip-path="url(#{cid})"><image x="{x - pad}" y="{y - pad}" width="{w + 2 * pad}" '
                          f'height="{h + 2 * pad}" preserveAspectRatio="{foco} slice"{filtro} '
                          f'href="data:image/{tipo};base64,{b64}"/></g>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}"><defs>' + "".join(self.defs) + "</defs>"
                + "".join(self.capas) + "</svg>")

    # ------------------------------------------------------------ iconos de línea
    def icono(self, nombre, x, y, s=30, color=TINTA, sw=2.6):
        """Iconos de trazo fino, cuadro de s x s con esquina en (x, y)."""
        k = s / 30
        P = lambda d: self.camino(d, color, sw, extra=f' transform="translate({x:.1f},{y:.1f}) scale({k:.3f})"')
        if nombre == "calendario":
            P("M4 7 h22 a2 2 0 0 1 2 2 v17 a2 2 0 0 1 -2 2 h-22 a2 2 0 0 1 -2 -2 v-17 a2 2 0 0 1 2 -2 z M2 13 h26 M9 3 v7 M21 3 v7")
        elif nombre == "lugar":
            P("M15 28 C15 28 5 18.5 5 11.5 a10 10 0 0 1 20 0 C25 18.5 15 28 15 28 z M15 15 a3.5 3.5 0 1 0 0.01 0")
        elif nombre == "reloj":
            P("M15 2.5 a12.5 12.5 0 1 0 0.01 0 z M15 8 v7.5 l5 3")
        elif nombre == "globo":
            P("M15 2.5 a12.5 12.5 0 1 0 0.01 0 z M2.5 15 h25 M15 2.5 c-6 7 -6 18 0 25 M15 2.5 c6 7 6 18 0 25")
        elif nombre == "usuarios":
            P("M11 14 a5 5 0 1 0 0.01 0 z M2.5 27 c0 -5 4 -8.5 8.5 -8.5 s8.5 3.5 8.5 8.5 M20 4.5 a5 5 0 0 1 0 9.5 M23 18.8 c3 1 5 4 5 8")
        elif nombre == "check":
            P("M5 16 l6.5 6.5 l13.5 -14")
        elif nombre == "x":
            P("M7 7 l16 16 M23 7 l-16 16")
        elif nombre == "flecha-arriba":
            P("M15 24 v-18 M8 13 l7 -7 l7 7")
        elif nombre == "cursor":
            self.capas.append(f'<path transform="translate({x:.1f},{y:.1f}) scale({k:.3f})" '
                              f'd="M3 2 L3 26 L9.5 20 L14 29 L18 27 L13.6 18.2 L22 18.2 Z" fill="{TINTA}" '
                              f'stroke="{BLANCO}" stroke-width="1.8" stroke-linejoin="round"/>')

    def flecha_mano(self, x, y, largo=150, color=TINTA, sw=4.5):
        """Flecha a la derecha con un temblor leve de trazo a mano (portada: 'desliza')."""
        self.camino(f"M{x} {y + 3} C{x + largo * .3} {y - 4} {x + largo * .65} {y + 5} {x + largo} {y}", color, sw)
        self.camino(f"M{x + largo - 22} {y - 19} L{x + largo + 2} {y} L{x + largo - 20} {y + 20}", color, sw)

    def flecha_curva(self, x1, y1, x2, y2, color=TINTA, sw=4, giro=1):
        """Flecha curva a mano que señala algo (de x1,y1 a x2,y2)."""
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        cx, cy = mx - dy * 0.35 * giro, my + dx * 0.35 * giro
        self.camino(f"M{x1} {y1} Q{cx:.1f} {cy:.1f} {x2} {y2}", color, sw)
        ang = math.atan2(y2 - cy, x2 - cx)
        for a in (ang + 2.6, ang - 2.6):
            self.camino(f"M{x2} {y2} L{x2 + 24 * math.cos(a):.1f} {y2 + 24 * math.sin(a):.1f}", color, sw)

    def pildora(self, txt, x, y, px=26, icono=None, fill=None, stroke=TINTA, color=TINTA, fam="sans", peso=500, alto=None):
        """Píldora con contorno (fecha, lugar, hora). Devuelve el ancho."""
        alto = alto or round(px * 2.0)
        pad = round(px * 0.75)
        ico = round(px * 1.05) if icono else 0
        tw = ancho(txt, fam, peso, px)
        w = pad * 2 + tw + (ico + px * 0.45 if icono else 0)
        self.caja(x, y, w, alto, fill=fill or "none", rx=alto / 2, sombra=None, stroke=stroke, sw=2)
        tx = x + pad
        if icono:
            self.icono(icono, tx, y + (alto - ico) / 2, ico, color, 2.4)
            tx += ico + px * 0.45
        self.plano(txt, tx, y + alto / 2 + px * 0.36, fam, peso, px, color)
        return w

    def puntos(self, x, y, nivel, total=4, r=13, sep=8, color=TINTA):
        for i in range(total):
            cx = x + r + i * (2 * r + sep)
            fill = color if i < nivel else "none"
            self.capas.append(f'<circle cx="{cx}" cy="{y}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="2.4"/>')
        return total * (2 * r + sep) - sep

    def resaltador(self, x, y, w, h, color="#f2c7b4"):
        """Marcatexto: banda con extremos irregulares detrás de unas palabras."""
        self.capas.append(f'<path d="M{x - 6} {y + 4} L{x + w + 8} {y} L{x + w + 4} {y + h} L{x - 4} {y + h + 3} Z" '
                          f'fill="{color}"/>')


# ---------------------------------------------------------------- trazo que cruza el carrusel

def trazo_global(n, w, h, semilla=0):
    """Una línea naranja con rizos que recorre todas las láminas (como en la guía de Claude Duet).
    Coordenadas globales: la lámina i la ve desplazada -i*w."""
    import random
    rnd = random.Random(semilla)
    y = h * 0.86
    d = f"M{-40} {y:.0f}"
    for i in range(n):
        x0 = i * w
        lx = x0 + w * rnd.uniform(0.32, 0.55)
        ly = h * rnd.uniform(0.86, 0.91)
        # tramo suave hasta el rizo
        d += f" C{x0 + w * 0.12:.0f} {y + 50:.0f} {lx - 220:.0f} {ly + 30:.0f} {lx:.0f} {ly:.0f}"
        # rizo: los puntos de control se cruzan
        d += f" C{lx + 210:.0f} {ly - 210:.0f} {lx - 110:.0f} {ly - 210:.0f} {lx + 100:.0f} {ly:.0f}"
        y = h * rnd.uniform(0.84, 0.90)
        d += f" C{lx + 260:.0f} {ly + 80:.0f} {x0 + w * 0.92:.0f} {y + 40:.0f} {x0 + w + 40:.0f} {y:.0f}"
    return d


# ---------------------------------------------------------------- piezas reutilizables

def tarjeta_notif(L, x, y, w, titulo, texto, hora=None, opacidad=1.0):
    """Notificación de app: glifo, título sans negrita y una línea gris."""
    h = 118
    L.caja(x, y, w, h, fill=BLANCO, rx=26, opacidad=opacidad)
    L.caja(x + 24, y + 28, 62, 62, fill="#f3efe7", rx=16, sombra=None)
    L.logo("claude-glyph.svg", x + 33, y + 37, 44)
    L.plano(titulo, x + 108, y + 52, "sans", 600, 25, TINTA)
    if hora:
        L.plano(hora, x + w - 26, y + 52, "sans", 400, 21, GRIS_UI, ancla="end")
    lns = envolver_rico(texto, "sans", 22, w - 140)[:1]
    L.plano(" ".join(p for p, _ in lns[0]), x + 108, y + 86, "sans", 400, 22, MUTED)
    return h


def tarjeta_prompt_blanca(L, x, y, w, texto):
    """Caja de prompt blanca con botón naranja de enviar (portada Notion skills)."""
    lns = envolver_rico(texto, "sans", 30, w - 140)
    h = 64 + 40 * len(lns) + 30
    L.caja(x, y, w, h, rx=22)
    L.rico(lns, x + 36, y + 64, "sans", 30, TINTA, 1.33, tracking=0)
    L.caja(x + w - 76, y + h - 76, 48, 48, fill=NARANJA, rx=12, sombra=None)
    L.icono("flecha-arriba", x + w - 67, y + h - 67, 30, BLANCO, 3)
    return h


def _lineas_mono(texto, w, px):
    lns = []
    for parr in texto.split("\n"):
        actual = ""
        for p in parr.split():
            prueba = (actual + " " + p).strip()
            if ancho(prueba, "mono", 400, px) <= w - 84 or not actual:
                actual = prueba
            else:
                lns.append(actual); actual = p
        lns.append(actual)
    return lns


def alto_prompt_mono(w, texto, px=30):
    return 100 + px * 1.55 * len(_lineas_mono(texto, w, px)) + 34


def tarjeta_prompt_mono(L, x, y, w, texto, etiqueta="Prompt"):
    """Prompt en monoespaciada sobre tinta, con la etiqueta en naranja (de otras cuentas)."""
    px = 30
    lns = _lineas_mono(texto, w, px)
    h = 100 + px * 1.55 * len(lns) + 34
    L.caja(x, y, w, h, fill=TINTA, rx=22)
    L.plano(etiqueta, x + 42, y + 62, "mono", 500, 22, NARANJA)
    for i, ln in enumerate(lns):
        L.plano(ln, x + 42, y + 116 + i * px * 1.55, "mono", 400, px, CREMA)
    return h


def lista_ui(L, x, y, w, encabezado, filas, sub=None, alto_min=0):
    """Panel tipo app con filas e interruptores; se pinta y se deja salir por el borde."""
    h = max(150 + 118 * len(filas) + 40, alto_min)
    L.caja(x, y, w, h, rx=26)
    L.plano(encabezado, x + 44, y + 70, "sans", 600, 29, TINTA)
    if sub:
        L.plano(sub, x + 44, y + 108, "sans", 400, 22, GRIS_UI)
    yy = y + 150
    for f in filas:
        tit, desc = (f[0], f[1]) if isinstance(f, list) else (f, "")
        L.linea(x + 44, yy, x + w - 44, yy, "#ece9e2", 1.5)
        L.plano(tit, x + 44, yy + 50, "mono", 500, 24, TINTA)
        if desc:
            L.plano(desc, x + 44, yy + 86, "sans", 400, 21, GRIS_UI)
        tx = x + w - 120
        L.caja(tx, yy + 38, 64, 36, fill=TINTA, rx=18, sombra=None)
        L.capas.append(f'<circle cx="{tx + 46}" cy="{yy + 56}" r="13" fill="{BLANCO}"/>')
        yy += 118
    return h


# ---------------------------------------------------------------- tipos de lámina
# Cada función recibe (L, lam, ctx) y pinta sobre L. ctx trae w, h, m, índice, total y colores.

def _titulo(L, ctx, texto, y, ancla="middle", max_lineas=3, px_max=86, px_min=54, color=TINTA, ancho_max=None):
    w, m = ctx["w"], ctx["m"]
    am = ancho_max or (w - 2 * m)
    px, ls = ajustar_rico(texto, "serif", am, max_lineas, px_max, px_min)
    x = w / 2 if ancla == "middle" else m
    yb = L.rico(ls, x, y + px * 0.8, "serif", px, color, 1.08, ancla=ancla, tracking=-1.2)
    return yb + px * 0.3, px


def l_portada(L, lam, ctx):
    """Titular serif centrado con la palabra clave en negrita; debajo, la demostración
    (tarjeta de prompt con pasos, o notificaciones flotando); flecha a mano para deslizar."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    claro = not ctx["sobre_foto"]
    color = TINTA if claro else BLANCO
    y = h * 0.11
    if ctx.get("life"):
        # con bloque LiFE, el logo del grupo va arriba y es el más grande (regla de marca)
        L.logo("claudetec.svg" if claro else "claudetec--claro.svg", m, m * 0.75, 270)
        y = h * 0.15
    if lam.get("serie"):
        sw_ = ancho(lam["serie"], "sans", 500, 22) + 34
        L.pildora(lam["serie"], (w - m - sw_) if ctx.get("life") else m, m * 0.7, 22, stroke=color, color=color)
        y = max(y, h * 0.14)
    if lam.get("prompt") and not lam.get("pasos"):
        y = h * 0.27
    y, px = _titulo(L, ctx, lam["titulo"], y, color=color, px_max=92)
    if lam.get("bajada"):
        ls = envolver_rico(lam["bajada"], "sans", 30, w - 3 * m)
        y = L.rico(ls, w / 2, y + 40, "sans", 30, color if not claro else MUTED, 1.3, ancla="middle", tracking=0) + 20
    y += 50
    cw = w - 2 * m - 80
    if lam.get("prompt"):
        hh = tarjeta_prompt_blanca(L, (w - cw) / 2, y, cw, lam["prompt"])
        y += hh
        if lam.get("respuesta"):
            rl = envolver_rico(lam["respuesta"], "sans", 28, cw - 160)
            rh = 66 + 38 * len(rl)
            y += 40
            L.caja((w - cw) / 2 + 70, y, cw - 70, rh, rx=22, sombra="sombra2", opacidad=0.94)
            L.logo("claude-glyph.svg", (w - cw) / 2 + 106, y + 28, 38)
            L.rico(rl, (w - cw) / 2 + 166, y + 58, "sans", 28, TINTA, 1.36, tracking=0)
            y += rh
        pasos = lam.get("pasos", [])
        if pasos:
            L.linea(w / 2, y + 22, w / 2, y + 62, TINTA, 2.5)
            y += 84
            for p in pasos:
                L.caja((w - cw) / 2, y, cw, 84, rx=18, sombra="sombra2", opacidad=0.92)
                L.icono("check", (w - cw) / 2 + 30, y + 26, 32, MUTED, 2.6)
                L.plano(p, (w - cw) / 2 + 84, y + 52, "sans", 400, 25, MUTED)
                y += 100
    elif lam.get("carpetas"):
        # montón de carpetas con pestañas, cada una un poco girada (portada de 'Elegir modelo')
        cw2, ch2 = w * 0.62, h * 0.30
        base_y = max(y + 60, h * 0.42)
        n = len(lam["carpetas"])
        for k, (nom, col) in enumerate(reversed(lam["carpetas"])):
            ang = [-6, 4, -3, 0][k % 4] if k < n - 1 else 0
            dy = (n - 1 - k) * 58
            L.capas.append(f'<g transform="rotate({ang} {w / 2} {base_y + ch2 / 2})">')
            _carpeta(L, (w - cw2) / 2, base_y + dy - (n - 1) * 46 + 40, cw2, ch2, CARPETAS.get(col, col), nom)
            L.capas.append("</g>")
        L.icono("cursor", w / 2 + cw2 * 0.28, base_y + ch2 * 0.75, 64)
    elif lam.get("notificaciones"):
        for i, (tit, txt) in enumerate(lam["notificaciones"]):
            x = [w * 0.42, -60, w * 0.50][i % 3]
            tarjeta_notif(L, x, y + i * 150, 600, tit, txt, opacidad=0.9)
    if lam.get("flecha", True):
        L.flecha_mano(w / 2 - 75, h - m * 1.25, 150, color)
    if lam.get("logo", True) and not ctx.get("life"):
        L.logo("claudetec.svg" if claro else "claudetec--claro.svg", m, h - m * 1.25 - 14, 190)


def l_paso(L, lam, ctx):
    """Una idea por lámina. El titular alterna arriba y abajo según el número de lámina;
    el objeto (UI, prompt, notificación o foto) ocupa el otro lado y se sale por el borde."""
    w, h, m, i = ctx["w"], ctx["h"], ctx["m"], ctx["i"]
    arriba = lam.get("texto_arriba", i % 2 == 1)
    if lam.get("foto"):                       # media lámina de foto (guía de Claude Duet)
        corte = round(h * 0.54)
        L.foto_bloque(lam["foto"], 0, 0, w, corte)
        if lam.get("pildora"):
            tw = ancho(lam["pildora"], "sans", 600, 26) + 56
            L.caja((w - tw) / 2, corte * 0.47, tw, 56, rx=28, sombra="sombra2")
            L.plano(lam["pildora"], w / 2, corte * 0.47 + 37, "sans", 600, 26, TINTA, ancla="middle")
        if lam.get("pie_foto"):
            L.plano(lam["pie_foto"], w / 2, corte - 40, "serif-it", 400, 34, BLANCO, ancla="middle")
        L.rect(0, corte, w, h - corte, CREMA)
        px_t, ls_t = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 2, 64, 46)
        bloque = px_t * 1.08 * len(ls_t) + (60 + 118 if lam.get("notificacion") else 0)
        y_t = corte + max(70, (h - corte - bloque) / 2 - 10)
        yb, _ = _titulo(L, ctx, lam["titulo"], y_t, max_lineas=2, px_max=64, px_min=46)
        if lam.get("notificacion"):
            tit, txt = lam["notificacion"]
            tarjeta_notif(L, m, yb + 60, w - 2 * m, tit, txt, hora=lam.get("hora"))
        return
    if arriba:
        yb, px = _titulo(L, ctx, lam["titulo"], m * 1.3, max_lineas=3, px_max=68, px_min=48)
        if lam.get("texto"):
            ls = envolver_rico(lam["texto"], "sans", 29, w - 2.6 * m)
            yb = L.rico(ls, w / 2, yb + 34, "sans", 29, MUTED, 1.35, ancla="middle", tracking=0) + 10
        y0 = yb + 70
        _objeto(L, lam, ctx, y0, sale="abajo")
    else:
        # objeto arriba, se sale por el borde superior o derecho; texto abajo
        px, ls = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 3, 68, 48)
        alto_txt = px * 1.08 * len(ls)
        tl = envolver_rico(lam.get("texto", ""), "sans", 29, w - 2.6 * m) if lam.get("texto") else []
        alto_txt += (29 * 1.35 * len(tl) + 34) if tl else 0
        y_txt = h - m * 1.3 - alto_txt
        _objeto(L, lam, ctx, None, sale="arriba", limite=y_txt - 70)
        yb = L.rico(ls, w / 2, y_txt + px * 0.8, "serif", px, TINTA, 1.08, ancla="middle", tracking=-1.2)
        if tl:
            L.rico(tl, w / 2, yb + px * 0.3 + 34 + 29, "sans", 29, MUTED, 1.35, ancla="middle", tracking=0)


def _objeto(L, lam, ctx, y0, sale="abajo", limite=None):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    if lam.get("ui"):
        ui = lam["ui"]
        alto = 150 + 118 * len(ui["filas"]) + 40
        x = m * 1.4
        y = y0 if sale == "abajo" else limite - alto
        if sale == "arriba" and y > -40:
            y = min(y, -30)  # siempre corta por arriba: se nota que sigue
            x = m * 1.4
        lista_ui(L, x, y, w - x + 60, ui["encabezado"], ui["filas"], ui.get("sub"),
                 alto_min=(h + 80 - y) if sale == "abajo" else 0)
        if lam.get("flecha"):
            L.flecha_curva(x - 40, (y + alto * 0.55) if sale == "abajo" else limite - 20,
                           x + 26, (y + 150 + 50) if sale == "abajo" else y + alto - 90, giro=-1)
    elif lam.get("prompt"):
        cw = w - 2 * m
        if sale == "abajo":
            hh = tarjeta_prompt_mono(L, m, y0, cw, lam["prompt"], lam.get("rotulo", "Prompt"))
        else:
            hh = alto_prompt_mono(cw, lam["prompt"])
            extra = (110 + 40 * len(envolver_rico(lam["respuesta"], "sans", 30, cw - 150))) if lam.get("respuesta") else 0
            y = max(m * 1.4, (m * 1.4 + limite - hh - extra) * 0.35)
            tarjeta_prompt_mono(L, m, y, cw, lam["prompt"], lam.get("rotulo", "Prompt"))
            if lam.get("respuesta"):
                yr = y + hh + 40
                rl = envolver_rico(lam["respuesta"], "sans", 30, cw - 150)
                rh = 70 + 40 * len(rl)
                L.caja(m + 60, yr, cw - 60, rh, rx=22)
                L.logo("claude-glyph.svg", m + 100, yr + 30, 40)
                L.rico(rl, m + 160, yr + 62, "sans", 30, TINTA, 1.33, tracking=0)
                y, hh = yr, rh
            if lam.get("flecha", True) and limite - (y + hh) > 160:
                L.flecha_curva(w * 0.62, y + hh + 30, w * 0.52, limite + 10, giro=1)
    elif lam.get("notificaciones"):
        n = len(lam["notificaciones"])
        ini, fin = (y0, h - m * 0.9) if sale == "abajo" else (m * 1.2, limite)
        paso_v = max(140, min(230, (fin - ini - 118) / max(1, n - 1))) if n > 1 else 0
        y = ini + max(0, (fin - ini - 118 - paso_v * (n - 1)) / 2)
        for k, (tit, txt) in enumerate(lam["notificaciones"]):
            x = [m * 0.6, w * 0.30, -50][k % 3]
            tarjeta_notif(L, x, y + k * paso_v, 760, tit, txt, hora=None)
    elif lam.get("captura"):
        # foto o captura que se sale por la esquina inferior derecha con esquinas redondas
        x = m * 1.6
        y = y0 if sale == "abajo" else m
        L.foto_bloque(lam["captura"], x, y, w, h, rx=28, sombra=True)


def l_pasos(L, lam, ctx):
    """'Empieza en 3 pasos': tarjeta de enlace que se sale por la derecha, cursor encima,
    lista numerada debajo, todo a la izquierda (última lámina de Notion skills). El espacio
    que sobra se reparte entre bloques en vez de quedar abajo."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    pxl = 40
    items = [envolver_rico(p, "sans", pxl, w - 2 * m - 70) for p in lam["pasos"]]
    alto_lista = sum(pxl * 1.35 * len(i) + 30 for i in items)
    px_t, ls_t = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 2, 88, 58)
    alto_t = px_t * 1.08 * len(ls_t)
    fin = h - m * 1.9
    libre = fin - m * 1.4 - alto_t - 170 - alto_lista
    gap = max(90, min(190, libre / 3))
    y = m * 1.4 + gap * 0.5
    yb = L.rico(ls_t, m, y + px_t * 0.8, "serif", px_t, TINTA, 1.08, tracking=-1.2)
    y = yb + px_t * 0.3 + gap
    L.caja(m, y, w, 170, rx=32)
    L.icono("globo", m + 52, y + 57, 56, TINTA, 2.6)
    L.plano(lam["enlace"], m + 140, y + 102, "sans", 500, 46, TINTA)
    cx = m + 140 + ancho(lam["enlace"], "sans", 500, 46) + 40
    L.icono("cursor", min(cx, w - 90), y + 90, 76)
    y += 170 + gap + pxl
    for k, ls in enumerate(items, 1):
        L.plano(f"{k}.", m, y, "sans", 500, pxl, TINTA)
        y = L.rico(ls, m + 64, y, "sans", pxl, TINTA, 1.35, tracking=0) + pxl * 1.35 + 30
    if ctx.get("life"):
        L.logo("claudetec.svg", m, m * 0.6, 270)
    elif lam.get("logo", True):
        L.logo("claudetec.svg", m, h - m - 30, 230)


def _carpeta(L, x, y, w, h, color, pestana):
    """Carpeta de archivo con pestaña y trazo de tinta (Elegir modelo)."""
    tw = max(200, ancho(pestana, "sans", 500, 24) + 120)
    d = (f"M{x} {y + 46} L{x + 28} {y + 46} L{x + 28} {y + 10} Q{x + 28} {y} {x + 38} {y} "
         f"L{x + 28 + tw} {y} Q{x + 38 + tw} {y} {x + 38 + tw} {y + 10} L{x + 38 + tw} {y + 46} "
         f"L{x + w} {y + 46} L{x + w} {y + h} L{x} {y + h} Z")
    L.camino(d, TINTA, 3, fill=color)
    L.plano(pestana, x + 56, y + 33, "sans", 500, 24, TINTA)
    for k in range(3):
        L.rect(x + tw - 20 + k * 12, y + 12, 6, 24, TINTA)
    return y + 46


def l_nivel(L, lam, ctx):
    """Una opción por lámina dentro de una carpeta: para qué sirve, puntos de nivel y 'Ideal para'.
    La carpeta se ajusta a lo que lleva y queda centrada, como en 'Elegir modelo'."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    x, cw = m * 0.8, w - 1.6 * m
    tl = envolver_rico(lam["texto"], "sans", 36, cw - 112)
    items = [envolver_rico(it, "sans", 34, cw - 160) for it in lam["lista"]]
    alto = 46 + 100 + 190 + 36 * 1.32 * len(tl) + 120 + 64 + sum(34 * 1.3 * len(i) + 14 for i in items) + 70
    y = max(m * 0.8, (h - alto) / 2)
    yi = _carpeta(L, x, y, cw, alto, CARPETAS.get(lam.get("color", "marfil"), lam.get("color")), lam["pestana"])
    p = x + 56
    L.plano(lam["para"], p, yi + 90, "sans", 500, 32, TINTA)
    L.puntos(x + cw - 56 - (4 * 36 - 8), yi + 80, lam.get("nivel", 2), r=14)
    L.plano(lam["nombre"], p, yi + 260, "serif", 400, 140, TINTA, tracking=-2.5)
    yy = L.rico(tl, p, yi + 350, "sans", 36, TINTA, 1.32, tracking=0)
    yy += 120
    L.plano(lam.get("etiqueta_lista", "Ideal para"), p, yy, "sans", 600, 34, TINTA)
    yy += 64
    for ls in items:
        L.capas.append(f'<circle cx="{p + 12}" cy="{yy - 11}" r="7" fill="{TINTA}"/>')
        yy = L.rico(ls, p + 42, yy, "sans", 34, TINTA, 1.3, tracking=0) + 34 * 1.3 + 14


def l_tabla(L, lam, ctx):
    """Tabla resumen. Con 'carpeta' va dentro de una carpeta; la columna o fila 'resaltar'
    se tiñe de salvia a todo lo alto, como la columna de Claude en las tablas de modelos."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    filas = lam["filas"]
    n_col = len(filas[0])
    if lam.get("carpeta"):
        x, y = m * 0.8, h * 0.10
        cw, ch = w - 1.6 * m, h * 0.80
        y = _carpeta(L, x, y, cw, ch, CARPETAS.get(lam.get("color", "marfil")), lam["carpeta"])
        x0, x1 = x + 40, x + cw - 40
        yb, _ = _titulo(L, {**ctx, "m": 0}, lam["titulo"], y + 40, max_lineas=2, px_max=62, px_min=44,
                        ancho_max=cw - 100)
    else:
        x0, x1 = m, w - m
        yb, _ = _titulo(L, ctx, lam["titulo"], h * 0.09, ancla="start", max_lineas=3, px_max=70, px_min=48)
    y = yb + 60
    anchos = lam.get("anchos") or [1 / n_col] * n_col
    xs = [x0]
    for a in anchos:
        xs.append(xs[-1] + a * (x1 - x0))
    alto_fila = lam.get("alto_fila") or (150 if len(filas) <= 5 else 120)
    if not lam.get("carpeta") and "alto_fila" not in lam:
        alto_fila = max(alto_fila, min(230, (h - m * 2.2 - y) / len(filas)))
    alto_tabla = alto_fila * len(filas)
    rc = lam.get("resaltar_columna")
    if rc is not None:
        L.rect(xs[rc], y, xs[rc + 1] - xs[rc], alto_tabla, SALVIA)
    rf = lam.get("resaltar_fila")
    if rf is not None:
        L.rect(x0, y + rf * alto_fila, x1 - x0, alto_fila, SALVIA)
    for r, fila in enumerate(filas):
        yy = y + r * alto_fila
        if r > 0:
            L.linea(x0, yy, x1, yy, TINTA if lam.get("carpeta") else LINEA, 2)
        for c, celda in enumerate(fila):
            cab = r == 0
            fam, peso, px = ("sans", 600, 27) if cab else (("serif", 500, 44) if c == 0 else ("sans", 400, 31))
            ls = envolver_rico(str(celda), fam, px, xs[c + 1] - xs[c] - 36, peso)[:3]
            lh = px * 1.25
            ty = yy + alto_fila / 2 - lh * (len(ls) - 1) / 2 + px * 0.35
            L.rico(ls, xs[c] + 18, ty, fam, px, TINTA if not cab else MUTED, 1.25, peso=peso, tracking=0)
    for c in range(1, n_col):
        L.linea(xs[c], y + (0 if lam.get("carpeta") else 0), xs[c], y + alto_tabla,
                TINTA if lam.get("carpeta") else LINEA, 2)
    if lam.get("fuente"):
        L.plano(lam["fuente"], x0, min(h - m * 0.9, y + alto_tabla + 60), "sans", 400, 22, MUTED)


def l_resultado(L, lam, ctx):
    """Datos como resultado tangible: el titular dice la conclusión y cada opción muestra
    'N de M' en serif y M puntos con N rellenos. La opción propia va en salvia con contorno."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb, _ = _titulo(L, ctx, lam["titulo"], h * 0.085, ancla="start", max_lineas=3, px_max=70, px_min=50)
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 28, w - 2 * m)
        yb = L.rico(ls, m, yb + 40, "sans", 28, MUTED, 1.35, tracking=0) + 10
    y = yb + 60
    ops = lam["opciones"]
    tope = max(o["de"] for o in ops)
    por_fila = 10 if tope <= 20 else 20
    sep = 14 if por_fila == 10 else 12
    r = ((w - 2 * m - 80) / por_fila - sep) / 2
    def alto_op(op):
        return 140 + math.ceil(op["de"] / por_fila) * (2 * r + sep) + (40 if op.get("nota") else 0) + 30
    total = sum(alto_op(o) for o in ops) + 34 * (len(ops) - 1)
    hueco = h - m * 1.6 - y
    y += max(0, (hueco - total) * 0.5)
    for op in ops:
        ch = alto_op(op)
        propia = op.get("propia")
        L.caja(m, y, w - 2 * m, ch, fill=SALVIA if propia else BLANCO, rx=24,
               sombra=None if propia else "sombra2", stroke=TINTA if propia else None, sw=2.5)
        n, tot = op["valor"], op["de"]
        wn = ancho(f"{n} de {tot}", "serif", 400, 72)
        ln_nom = envolver_rico(op["nombre"], "sans", 30, w - 2 * m - 80 - wn - 40, 600)[:2]
        L.rico(ln_nom, m + 40, y + 64 - (15 if len(ln_nom) > 1 else 0), "sans", 30, TINTA, 1.2, peso=600, tracking=0)
        L.plano(f"{n} de {tot}", w - m - 40, y + 78, "serif", 400, 72, TINTA, ancla="end", tracking=-1)
        x0 = m + 40
        filas = math.ceil(tot / por_fila)
        yy = y + 130
        for k in range(tot):
            cx = x0 + r + (k % por_fila) * (2 * r + sep)
            cy = yy + (k // por_fila) * (2 * r + sep)
            fill = TINTA if k < n else "none"
            L.capas.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{TINTA}" stroke-width="2"/>')
        if op.get("nota"):
            L.plano(op["nota"], m + 40, yy + filas * (2 * r + sep) + 26, "sans", 400, 23, MUTED)
        y += ch + 34
    if lam.get("fuente"):
        L.plano(lam["fuente"], m, h - m * 0.9, "sans", 400, 22, MUTED)


def l_practica(L, lam, ctx):
    """Buena práctica: el ejemplo malo tachado y gris; debajo, 'Mejor así' en tarjeta de prompt.
    Los bloques se reparten en el alto para no dejar media lámina vacía."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb, _ = _titulo(L, ctx, lam["titulo"], h * 0.09, ancla="start", max_lineas=2, px_max=74, px_min=52)
    ls = envolver_rico(lam["mal"], "sans", 34, w - 2 * m - 110)
    ch = 70 + 46 * len(ls)
    hh = alto_prompt_mono(w - 2 * m, lam["bien"])
    pq = envolver_rico(lam["por_que"], "serif", 42, w - 2 * m) if lam.get("por_que") else []
    contenido = 30 + 30 + ch + 30 + 30 + hh + (42 * 1.22 * len(pq) + 20 if pq else 0)
    libre = h - m * 1.6 - (yb + 40) - contenido
    gap = max(60, min(240, libre / (3 if pq else 2)))
    y = yb + gap
    L.plano(lam.get("etiqueta_mal", "Así no"), m, y, "sans", 600, 28, MUTED)
    y += 30
    L.caja(m, y, w - 2 * m, ch, fill=BLANCO, rx=22, sombra=None, opacidad=0.55)
    yy = y + 35 + 34
    for ln in ls:
        L.rico([ln], m + 42, yy, "sans", 34, GRIS_UI, tracking=0)
        wl = ancho_linea(ln, "sans", 34)
        L.linea(m + 40, yy - 11, m + 44 + wl, yy - 11, NARANJA, 2.8)
        yy += 46
    L.icono("x", w - m - 70, y + (ch - 34) / 2, 34, NARANJA, 3)
    y += ch + gap
    L.plano(lam.get("etiqueta_bien", "Mejor así"), m, y, "sans", 600, 28, TINTA)
    y += 30
    tarjeta_prompt_mono(L, m, y, w - 2 * m, lam["bien"], lam.get("rotulo", "Prompt"))
    if pq:
        L.rico(pq, m, y + hh + gap + 20, "serif", 42, TINTA, 1.22, tracking=-0.4)


def l_convocatoria(L, lam, ctx):
    """Convocatoria: pestaña de estado, pregunta de elegibilidad, titular serif, píldoras
    con fecha y lugar, y una foto que se sale por la esquina inferior derecha."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    y = m
    # pestaña de estado
    est = lam.get("estado")
    if ctx.get("life"):
        L.logo("claudetec.svg", m, y + 8, 270)
    if est:
        tw = ancho(est, "sans", 500, 24) + 74
        xe = (w - m - tw) if ctx.get("life") else m
        L.caja(xe, y, tw, 52, fill=BLANCO, rx=26, sombra=None)
        L.capas.append(f'<circle cx="{xe + 30}" cy="{y + 26}" r="8" fill="{ESTADO}"/>')
        L.plano(est, xe + 50, y + 34, "sans", 500, 24, TINTA)
    y += 140
    if lam.get("pregunta"):
        ls = envolver_rico(lam["pregunta"], "serif-it", 40, w - 2 * m)
        y = L.rico(ls, m, y, "serif-it", 40, MUTED, 1.2, tracking=-0.3) + 40
    yb, px = _titulo(L, ctx, lam["titulo"], y - 20, ancla="start", max_lineas=3, px_max=98, px_min=62)
    y = yb + 26
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 30, w * 0.78 - m)
        y = L.rico(ls, m, y + 30, "sans", 30, TINTA, 1.35, tracking=0) + 20
    y += 34
    x = m
    for ic, txt in lam.get("datos", []):
        pw = ancho(txt, "sans", 500, 24) + 2 * 18 + 25 + 11
        if x + pw > w - m:
            x = m; y += 66
        x += L.pildora(txt, x, y, 24, icono=ic) + 14
    y += 66
    if lam.get("foto"):
        fy = max(y + 50, h * 0.56)
        L.foto_bloque(lam["foto"], w * 0.40, fy, w * 0.66, h - fy + 40, rx=30, sombra=True,
                      foco=lam.get("foco", "xMidYMax"))
    if lam.get("logo", True) and not ctx.get("life"):
        L.logo("claudetec.svg", m, h - m - 30, 210)
    if lam.get("pie"):
        L.plano(lam["pie"], m, h - m - (110 if ctx.get("life") else 66), "sans", 500, 24, TINTA)


def l_evento(L, lam, ctx):
    """Evento: titular serif grande a la izquierda, subtítulo serif, píldora de fecha con
    calendario; agenda en mono con líneas guía; captura o foto que sangra por una esquina."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    con_foto = bool(lam.get("foto"))
    yb, px = _titulo(L, ctx, lam["titulo"], m * 1.6, ancla="start", max_lineas=3, px_max=104, px_min=64,
                     ancho_max=w - 2 * m - 120)
    y = yb + 10
    if lam.get("subtitulo"):
        ls = envolver_rico(lam["subtitulo"], "serif", 40, w - 2 * m - 80)
        y = L.rico(ls, m, y + 48, "serif", 40, MUTED, 1.2, tracking=-0.4) + 20
    y += 40
    x = m
    for ic, txt in lam.get("datos", []):
        pw = ancho(txt, "sans", 500, 25) + 2 * 19 + 26 + 11
        if x + pw > w - m:
            x = m; y += 68
        x += L.pildora(txt, x, y, 25, icono=ic) + 14
    agenda = lam.get("agenda", [])
    if agenda:
        pxa = 27 if con_foto else 31
        fin = h * 0.58 if con_foto else h - m * 1.4
        paso = min(100 if con_foto else 140, max(58, (fin - y - 150) / len(agenda)))
        y += 110 if con_foto else 150
        for lugar, cuando in agenda:
            L.plano(lugar, m, y, "mono", 400, pxa, TINTA)
            a = ancho(lugar, "mono", 400, pxa)
            b = ancho(cuando, "mono", 400, pxa)
            L.linea(m + a + 20, y - 9, w - m - b - 20, y - 9, "#bdb6aa", 2)
            L.plano(cuando, w - m, y, "mono", 400, pxa, TINTA, ancla="end")
            y += paso
    if con_foto:
        fy = max(y + 30, h * 0.60)
        fx = (m + 200 + 60) if ctx.get("life") else m * 1.8   # deja libre la esquina del bloque LiFE
        L.foto_bloque(lam["foto"], fx, fy, w, h, rx=30, sombra=True, foco=lam.get("foco", "xMidYMax"))
    if lam.get("logo", True):
        L.logo("claudetec.svg", m, m * 0.75, 270 if ctx.get("life") else 190)


def l_texto(L, lam, ctx):
    """Solo información: un párrafo serif grande a la izquierda, con marcatexto detrás de
    2 a 4 palabras (lo que se lleva el lector). Sin foto ni tarjeta. El tamaño se elige para
    que el párrafo ocupe cerca del 60 % del alto: un texto chico en medio de la lámina se ve
    vacío, no limpio."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    texto = lam["texto"]
    marca = lam.get("marcar")
    px, ls = 50, balancear(texto, "serif", 50, w - 2 * m)
    for cand in range(100, 49, -2):
        prueba = balancear(texto, "serif", cand, w - 2 * m)
        if cand * 1.16 * len(prueba) <= h * 0.56:
            px, ls = cand, prueba
            break
    lh = px * 1.16
    total = lh * len(ls)
    y0 = (h - total) / 2 + px * 0.8 - (30 if lam.get("pie") else 0)
    if marca:
        limpia = lambda xs: [re.sub(r"[.,:;]", "", p).lower() for p in xs]
        objetivo = limpia(marca.split())
        # posiciones globales de cada palabra (línea, índice)
        pos = [(i, j) for i, ln in enumerate(ls) for j in range(len(ln))]
        palabras = limpia([p for ln in ls for p, _ in ln])
        for k in range(len(palabras) - len(objetivo) + 1):
            if palabras[k:k + len(objetivo)] == objetivo:
                tramo = pos[k:k + len(objetivo)]
                for i in sorted(set(t[0] for t in tramo)):
                    js = [t[1] for t in tramo if t[0] == i]
                    ln = ls[i]
                    j0, j1 = js[0], js[-1] + 1
                    xa = m + ancho_linea(ln[:j0], "serif", px) + (ancho(" ", "serif", 400, px) if j0 else 0)
                    wa = ancho_linea(ln[j0:j1], "serif", px)
                    L.resaltador(xa, y0 + i * lh - px * 0.62, wa, px * 0.62)
                break
    L.rico(ls, m, y0, "serif", px, TINTA, 1.16, tracking=-0.8)
    if lam.get("pie"):
        L.plano(lam["pie"], m, h - m, "sans", 500, 26, MUTED)
    if lam.get("logo") or ctx.get("life"):
        L.logo("claudetec.svg", m, m * 0.8, 270 if ctx.get("life") else 200)


def l_cierre(L, lam, ctx):
    """Cierre: logo arriba, frase serif grande al centro, enlace en tarjeta y el aviso del grupo.
    La frase se agranda hasta ocupar el centro para no dejar una franja vacía."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    claro = not ctx["sobre_foto"]
    color = TINTA if claro else BLANCO
    L.logo("claudetec.svg" if claro else "claudetec--claro.svg", w / 2, m * 1.5, 360, ancla="middle")
    px, ls = 56, balancear(lam["frase"], "serif", 56, w - 2.2 * m)
    for cand in range(124, 55, -2):
        prueba = balancear(lam["frase"], "serif", cand, w - 2.2 * m)
        if len(prueba) <= 4 and cand * 1.08 * len(prueba) <= h * 0.44:
            px, ls = cand, prueba
            break
    bloque = px * 1.08 * len(ls) + (150 if lam.get("enlace") else 0)
    y = (h - bloque) / 2 + px * 0.8
    yb = L.rico(ls, w / 2, y, "serif", px, color, 1.08, ancla="middle", tracking=-1.2)
    if lam.get("enlace"):
        tw = ancho(lam["enlace"], "sans", 500, 34) + 150
        x = (w - tw) / 2
        y = yb + 90
        L.caja(x, y, tw, 100, rx=50)
        L.icono("globo", x + 40, y + 31, 38)
        L.plano(lam["enlace"], x + 100, y + 63, "sans", 500, 34, TINTA)
    if lam.get("aviso"):
        if ctx.get("life"):
            # el bloque LiFE ocupa la esquina derecha: el aviso se va a la izquierda
            ls = envolver_rico(lam["aviso"], "sans", 21, w - 2 * m - 340)
            L.rico(ls, m, h - m * 0.85 - 21 * 1.3 * (len(ls) - 1), "sans", 21, color if not claro else MUTED, 1.3,
                   tracking=0)
        else:
            ls = envolver_rico(lam["aviso"], "sans", 22, w - 2.4 * m)
            L.rico(ls, w / 2, h - m - 22 * 1.3 * (len(ls) - 1), "sans", 22, color if not claro else MUTED, 1.3,
                   ancla="middle", tracking=0)


TIPOS = {"portada": l_portada, "paso": l_paso, "pasos": l_pasos, "nivel": l_nivel, "tabla": l_tabla,
         "resultado": l_resultado, "practica": l_practica, "convocatoria": l_convocatoria,
         "evento": l_evento, "texto": l_texto, "cierre": l_cierre}


# ---------------------------------------------------------------- bloque LiFE

def bloque_life(L, ruta, ctx, lam):
    """Bloque LiFE (Tec) en la esquina inferior derecha, más chico que el logo del grupo.
    Sobre foto va encima de una placa blanca sólida para que se vea completo y con sus colores.
    El archivo no viene en este repo: se pasa la ruta al PNG (versión negra; sobre fondo
    desenfocado se busca la blanca junto a ella)."""
    from PIL import Image
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    ruta = ruta if os.path.isabs(ruta) else os.path.join(RAIZ, ruta)
    if ctx["sobre_foto"]:
        alt = ruta.replace("negro", "blanco")
        if os.path.exists(alt):
            ruta = alt
    iw, ih = Image.open(ruta).size
    ancho_l = 200   # siempre menor que el logo del grupo (270 cuando hay LiFE)
    alto_l = ancho_l * ih / iw
    x, y = w - m - ancho_l, h - m * 0.85 - alto_l
    if lam["tipo"] in ("convocatoria", "evento") and lam.get("foto"):
        # la foto ocupa la esquina derecha: el bloque se pasa a la izquierda, sobre fondo liso,
        # para no tapar a nadie ni necesitar placa
        x = m
    b64 = base64.b64encode(open(ruta, "rb").read()).decode()
    L.capas.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{ancho_l}" height="{alto_l:.1f}" '
                   f'href="data:image/png;base64,{b64}"/>')


# ---------------------------------------------------------------- armado

def laminas_de(encargo):
    if encargo.get("carrusel"):
        return encargo["laminas"]
    return [encargo]


def componer_laminas(encargo, carpeta, nombre="pieza"):
    import resvg_py
    os.makedirs(carpeta, exist_ok=True)
    w, h = FORMATOS[encargo.get("formato", "post")]
    lams = laminas_de(encargo)
    n = len(lams)
    color = FONDOS.get(encargo.get("fondo", "greige"), encargo.get("fondo", "#e3dad0"))
    trazo = trazo_global(n, w, h, encargo.get("semilla", 3)) if encargo.get("trazo") else None
    salidas = []
    for i, lam in enumerate(lams):
        fondo_lam = FONDOS.get(lam.get("fondo"), lam.get("fondo")) or color
        L = Lam(w, h, fondo_lam)
        foto_fondo = lam.get("foto_fondo") or (encargo.get("foto_fondo") if lam["tipo"] in ("portada", "cierre") else None)
        if foto_fondo:
            L.foto_bloque(foto_fondo, 0, 0, w, h, desenfoque=True)
            L.rect(0, 0, w, h, "#141413")
            L.capas[-1] = L.capas[-1].replace("/>", ' fill-opacity="0.30"/>')
        # El trazo solo pasa por láminas con aire abajo (portada, media foto, texto suelto);
        # en las demás cruzaría listas, tablas o el titular. Una lámina puede forzarlo.
        por_defecto = lam["tipo"] in ("portada", "texto") or (lam["tipo"] == "paso" and lam.get("foto"))
        if trazo and lam.get("trazo", por_defecto):
            L.capas.append(f'<g transform="translate({-i * w},0)">')
            L.camino(trazo, NARANJA, 6)
            L.capas.append("</g>")
        # en un carrusel, el bloque va en la primera lámina y en el cierre
        life = lam.get("life") or (encargo.get("life") if (n == 1 or i == 0 or lam["tipo"] == "cierre") else None)
        ctx = {"w": w, "h": h, "m": margen(w), "i": i, "n": n, "sobre_foto": bool(foto_fondo), "life": life}
        TIPOS[lam["tipo"]](L, lam, ctx)
        if life:
            bloque_life(L, life, ctx, lam)
        if encargo.get("contador") and n > 1 and not life:
            L.plano(f"{i + 1}/{n}", w - ctx["m"], h - ctx["m"] * 0.55, "sans", 500, 22,
                    BLANCO if foto_fondo else MUTED, ancla="end")
        svg = L.svg()
        base = os.path.join(carpeta, f"{nombre}-{i + 1}" if n > 1 else nombre)
        open(base + ".svg", "w", encoding="utf-8").write(svg)
        png = bytes(resvg_py.svg_to_bytes(svg_string=svg, font_dirs=[F]))
        open(base + ".png", "wb").write(png)
        salidas.append(base + ".png")
    return salidas


if __name__ == "__main__":
    enc = json.load(open(sys.argv[1], encoding="utf-8"))
    nombre = os.path.splitext(os.path.basename(sys.argv[1]))[0]
    for s in componer_laminas(enc, sys.argv[2], nombre):
        print(s)
