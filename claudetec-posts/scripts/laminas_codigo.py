"""Lámina `codigo`: enseñar un prompt o un fragmento de código con diez diseños distintos.

No se corre solo: `laminas.py` lo carga la primera vez que un encargo pide el tipo `codigo`.
Sale de lo que Ramses pidió (dic 2026): la lámina de una sola tarjeta (terminal o prompt) con
una flecha y un titular se veía vacía. Aquí cada diseño cuenta una escena completa con el
lenguaje de Claude (investigacion/tanda2.md y serios.md): ventana de UI de base y tarjetas
flotantes encima con sombra, «atenuada + foco», anotaciones con flecha a mano que señalan una
parte concreta, cursor, conversación prompt → respuesta, tarjetas apiladas en diagonal, foto
real recortada y la etiqueta fija «Tip:».

    {"tipo": "codigo", "diseno": "conversacion", "titulo": "...", ...}

Diseños (campos en references/encargos.md):
    conversacion     ventana de chat con la conversación completa y notas a mano en el margen
    editor           editor de código con la línea resaltada y el comentario de Claude al lado
    terminal         terminal de Claude Code: pedido, herramientas, diff y una nota flotante
    contraste        así no / mejor así, cada uno con su respuesta, y la razón
    foco             ventana de claude.ai atenuada con la caja del prompt levantada en foco
    diagonal         prompt, respuesta y resultado como tarjetas apiladas en diagonal
    anotado          el prompt partido en partes con marcatexto, llaves y etiquetas
    foto             foto real de escritorio con la tarjeta del prompt encima
    antes_despues    apuntes revueltos, el prompt y la guía que sale
    plantilla        plantilla de prompt con huecos marcados y cómo queda llena
"""
import math, re

import laminas as LM
from flechas import conecta
from laminas import (ancho, envolver_rico, ajustar_rico, ancho_linea, _titulo, _recorta_lineas, _mezcla,
                     BLANCO, GRIS_UI, FONDOS, alto_prompt_mono)
from componer import CREMA, TINTA, MUTED, LINEA, NARANJA
from movimiento import EASE, SUAVE, prog, clamp

VENTANA = "#faf9f5"        # fondo de claude.ai
BURBUJA = "#f0eee6"        # mensaje del usuario en claude.ai
BARRA = "#f1eee7"          # barra de pestañas del editor
TERM = "#1f1e1d"           # terminal de Claude Code
TERM_BARRA = "#2c2b29"
TERM_TXT = "#ebe9e1"
TERM_TENUE = "#8f8c83"
TERM_BORDE = "#5b5a55"
VERDE_OK = "#8db88a"
MAS_FONDO, MAS_TXT = "#2c3a2d", "#a9cfa5"
MENOS_FONDO, MENOS_TXT = "#3d2b29", "#dba39a"
RESALTE = "#f3e2c9"        # línea resaltada en el editor
MARCAS = {"salvia": "#cfe0d3", "azul": "#cfdcea", "lavanda": "#dcd6ec", "arena": "#efdfbf", "rosa": "#f1d3cc"}
SINTAXIS = {"clave": "#7b4f91", "cadena": "#4d7a55", "comentario": "#9a978e", "numero": "#a35d3d"}
CLAVES = {"def", "return", "for", "in", "if", "else", "elif", "import", "from", "while", "with", "as",
          "class", "print", "None", "True", "False", "assert", "and", "or", "not"}


# ---------------------------------------------------------------- piezas comunes

def _n_car(lns):
    return sum(len(p) for ln in lns for p, _ in ln) + sum(max(0, len(ln) - 1) for ln in lns) + max(0, len(lns) - 1)


def escribe(L, lns, x, y, fam, px, color, lh=1.33, ini=None, peso=400, cursor=TINTA, ancla="start"):
    """Pinta líneas ricas; con `ini` y movimiento se escriben con cursor de barra. Devuelve la base
    de la última línea del texto completo."""
    n = _n_car(lns)
    vis, enc = n, False
    if ini is not None:
        vis, enc, _ = L.tecleo(n, ini)
    parc = lns if vis >= n else _recorta_lineas(lns, vis)
    if vis > 0:
        L.rico(parc, x, y, fam, px, color, lh, tracking=0, peso=peso, ancla=ancla)
    if enc:
        ult = parc[-1] if parc else []
        cx = x + ancho_linea(ult, fam, px, peso) + 3
        cy = y + (len(parc) - 1 if parc else 0) * px * lh
        L.rect(round(cx, 1), round(cy - px * 0.85, 1), 3, round(px * 1.05, 1), cursor)
    return y + (len(lns) - 1) * px * lh


def ventana(L, x, y, w, h, fill=VENTANA, titulo=None, oscura=False, rx=28, sombra="sombra", barra=True):
    """Ventana de app: caja con sombra, tres puntos y el nombre centrado en la barra."""
    L.caja(x, y, w, h, fill=fill, rx=rx, sombra=sombra)
    if not barra:
        return
    c = "#4a4945" if oscura else "#d9d5cc"
    for k in range(3):
        L.capas.append(f'<circle cx="{x + 36 + k * 26:.1f}" cy="{y + 34:.1f}" r="8" fill="{c}"/>')
    if titulo:
        vis = min(x + w, L.w) - max(x, 0)
        L.plano(titulo, max(x, 0) + vis / 2, y + 42, "mono" if oscura else "sans", 400 if oscura else 500, 21,
                TERM_TENUE if oscura else GRIS_UI, ancla="middle")


def nota(L, texto, x, y, desde, hasta, t0, giro=1, px=25, ancho_max=230, color=TINTA, ancla="start"):
    """Anotación a mano: etiqueta sans corta y una flecha curva que señala una parte concreta."""
    lns = envolver_rico(texto, "sans", px, ancho_max, 500)
    with L.entra(t0, 0.55, "dibuja"):
        L.flecha_curva(desde[0], desde[1], hasta[0], hasta[1], color, 3.4, giro)
    with L.entra(t0 + 0.3, 0.4, "sube", dy=8):
        L.rico(lns, x, y, "sans", px, color, 1.22, tracking=0, peso=500, ancla=ancla)
    return y + (len(lns) - 1) * px * 1.22


def llave(L, x, y1, y2, color=TINTA, sw=3.2, lado=1):
    """Llave a mano que abarca de y1 a y2 y apunta a la derecha (lado=1) o a la izquierda (-1)."""
    ym = (y1 + y2) / 2
    a, b = x + 16 * lado, x + 30 * lado
    L.camino(f"M{x} {y1} Q{a} {y1} {a} {y1 + 16} L{a + 1.5 * lado} {ym - 12} Q{a} {ym} {b} {ym} "
             f"Q{a} {ym} {a - 1 * lado} {ym + 12} L{a} {y2 - 16} Q{a} {y2} {x} {y2}", color, sw)


def subraya(L, x1, x2, y, color=TINTA, sw=4, semilla=0):
    """Subrayado a mano con un temblor leve."""
    r = [3, -2, 2, -3, 1][semilla % 5]
    L.camino(f"M{x1:.1f} {y + 2:.1f} C{x1 + (x2 - x1) * .3:.1f} {y - 3 + r:.1f} {x1 + (x2 - x1) * .7:.1f} "
             f"{y + 4 - r:.1f} {x2:.1f} {y - 1:.1f}", color, sw)


def ondulado(L, x1, x2, y, color=NARANJA, sw=2.6):
    """Subrayado ondulado de corrector (aviso de un error en el código)."""
    d, x, k = f"M{x1:.1f} {y:.1f}", x1, 0
    while x < x2:
        x += 9
        d += f" L{min(x, x2):.1f} {y + (4 if k % 2 == 0 else -1):.1f}"
        k += 1
    L.camino(d, color, sw)


def tip(L, x, y, w, texto, px=27, color=MUTED, etiqueta="Tip:"):
    """Ficha de las láminas de Claude: filete fino y «Tip:» en negrita con el resto atenuado.
    y es la línea del filete. Devuelve la base de la última línea."""
    L.capas.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + w:.1f}" y2="{y:.1f}" stroke="{TINTA}" '
                   f'stroke-opacity="0.25" stroke-width="1.5"/>')
    te = ancho(etiqueta + " ", "sans", 600, px)
    palabras = texto.split()
    lineas, act, ancho_act, lim = [], [], 0, w - te
    for p in palabras:
        pw = ancho(p, "sans", 400, px) + (ancho(" ", "sans", 400, px) if act else 0)
        if act and ancho_act + pw > lim:
            lineas.append(" ".join(act)); act, ancho_act, lim = [], 0, w
            pw = ancho(p, "sans", 400, px)
        act.append(p); ancho_act += pw
    lineas.append(" ".join(act))
    yb = y + px * 1.75
    L.plano(etiqueta, x, yb, "sans", 600, px, TINTA)
    for k, ln in enumerate(lineas):
        L.plano(ln, x + (te if k == 0 else 0), yb + k * px * 1.38, "sans", 400, px, color)
    return yb + (len(lineas) - 1) * px * 1.38


def alto_tip(w, texto, px=27, etiqueta="Tip:"):
    te = ancho(etiqueta + " ", "sans", 600, px)
    n = len(envolver_rico(texto, "sans", px, w - te * 0.6))
    return px * 1.75 + (n - 1) * px * 1.38 + px * 0.4


def boton_enviar(L, x, y, s=52, presion=0.0, color=NARANJA):
    L.caja(x, y, s, s, fill=color, rx=s * 0.25, sombra=None)
    k = s / 48
    L.icono("flecha-arriba", x + 9 * k, y + 9 * k, 30 * k, BLANCO, 3)
    if presion > 0:
        L.caja(x, y, s, s, fill=TINTA, rx=s * 0.25, sombra=None, opacidad=round(0.22 * presion, 3))


def caja_prompt(L, x, y, w, texto, px=30, ini=None, presion=0.0, pie="Claude", placeholder=None, rx=26,
                sombra="sombra", borde=True):
    """Caja de entrada de claude.ai: texto, «+» abajo a la izquierda, nombre del modelo y botón de
    enviar. Con `ini` el texto se escribe. Devuelve el alto."""
    lns = envolver_rico(texto, "sans", px, w - 84)
    h = 44 + px * 0.8 + px * 1.36 * (len(lns) - 1) + 40 + 64 + 26
    L.caja(x, y, w, h, fill=BLANCO, rx=rx, sombra=sombra, stroke=LINEA if borde else None, sw=1.5)
    yb = y + 44 + px * 0.8
    if placeholder and (not texto or (ini is not None and L.t is not None and L.t < ini)):
        L.plano(placeholder, x + 42, yb, "sans", 400, px, "#b3b0a7")
    escribe(L, lns, x + 42, yb, "sans", px, TINTA, 1.36, ini)
    yf = y + h - 26 - 52
    L.capas.append(f'<circle cx="{x + 42 + 26:.1f}" cy="{yf + 26:.1f}" r="24" fill="none" stroke="{LINEA}" stroke-width="2"/>')
    L.camino(f"M{x + 68:.1f} {yf + 15:.1f} V{yf + 37:.1f} M{x + 57:.1f} {yf + 26:.1f} H{x + 79:.1f}", MUTED, 2.6)
    if pie:
        L.plano(pie, x + w - 42 - 52 - 22, yf + 34, "sans", 500, 23, MUTED, ancla="end")
    boton_enviar(L, x + w - 42 - 52, yf, 52, presion)
    return h, (x + w - 42 - 26, yf + 26)


def mensaje_tu(L, x, y, w, texto, px=27, ini=None, inicial="A", fill=BURBUJA):
    """Mensaje del usuario en claude.ai: burbuja beige con la inicial en un círculo oscuro."""
    lns = envolver_rico(texto, "sans", px, w - 120)
    h = 34 + px * 0.8 + px * 1.36 * (len(lns) - 1) + 30
    L.caja(x, y, w, h, fill=fill, rx=22, sombra=None)
    L.capas.append(f'<circle cx="{x + 44:.1f}" cy="{y + 46:.1f}" r="21" fill="{TINTA}"/>')
    L.plano(inicial, x + 44, y + 54, "sans", 600, 21, CREMA, ancla="middle")
    escribe(L, lns, x + 84, y + 34 + px * 0.8, "sans", px, TINTA, 1.36, ini)
    return h, lns


def mensaje_claude(L, x, y, w, texto, px=30, glifo=True, color=TINTA):
    """Respuesta de Claude: texto serif (como en claude.ai) con el asterisco a la izquierda."""
    lns = envolver_rico(texto, "serif", px, w - 56)
    if glifo:
        L.logo("claude-glyph.svg", x, y + 4, 34)
    L.rico(lns, x + 56, y + px * 0.85, "serif", px, color, 1.34, tracking=-0.2)
    return px * 0.85 + px * 1.34 * (len(lns) - 1) + px * 0.35, lns


def frase_en(lns, frase, x, y, fam, px, lh, peso=400):
    """Tramos (x1, x2, base) donde está `frase` dentro de las líneas ya partidas."""
    obj = [p.strip(",.:;¿?¡!") .lower() for p in frase.replace("**", "").split()]
    planas = [(i, j, p) for i, ln in enumerate(lns) for j, (p, _) in enumerate(ln)]
    lim = [p.strip(",.:;¿?¡!").lower() for _, _, p in planas]
    for s in range(len(planas) - len(obj) + 1):
        if lim[s:s + len(obj)] == obj:
            tramos = {}
            for i, j, _ in planas[s:s + len(obj)]:
                ln = lns[i]
                x1 = x + ancho_linea(ln[:j], fam, px, peso) + (ancho(" ", fam, peso, px) if j else 0)
                x2 = x + ancho_linea(ln[:j + 1], fam, px, peso)
                a = tramos.get(i, (x1, x2))
                tramos[i] = (min(a[0], x1), max(a[1], x2))
            return [(a, b, y + i * px * lh) for i, (a, b) in sorted(tramos.items())]
    return []


def _titulo_izq(L, ctx, lam, y, px_max=72, px_min=50, max_l=3, ancho_max=None, ini=0.15):
    """Titular serif a la izquierda (palabra por palabra) y bajada sans gris. Devuelve la y libre."""
    with L.palabras(ini):
        yb, px = _titulo(L, ctx, lam["titulo"], y, ancla="start", max_lineas=max_l, px_max=px_max,
                         px_min=px_min, ancho_max=ancho_max)
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 29, ancho_max or (ctx["w"] - 2 * ctx["m"]))
        with L.entra(L.ultimo - 0.15, 0.5, "sube"):
            yb = L.rico(ls, ctx["m"], yb + 30 + 29 * 0.8, "sans", 29, MUTED, 1.36, tracking=0) + 29 * 0.4
    return yb


def _alto_titulo(ctx, lam, px_max=72, px_min=50, max_l=3, ancho_max=None):
    am = ancho_max or (ctx["w"] - 2 * ctx["m"])
    px, ls = ajustar_rico(lam["titulo"], "serif", am, max_l, px_max, px_min)
    a = px * 1.08 * len(ls) + px * 0.3 - px * 0.08
    if lam.get("texto"):
        a += 30 + 29 * 1.36 * (len(envolver_rico(lam["texto"], "sans", 29, am)) - 1) + 29 * 1.2
    return a


def _titulo_abajo(L, ctx, lam, px_max=68, px_min=48, abajo=None):
    """Titular al pie (alterna con el objeto arriba). Se pinta aunque entre primero."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    alto = _alto_titulo(ctx, lam, px_max, px_min)
    y = (abajo or (h - m * 1.1)) - alto
    _titulo_izq(L, ctx, lam, y, px_max, px_min)
    return y


# ---------------------------------------------------------------- 1. conversación

def d_conversacion(L, lam, ctx):
    """Ventana de chat con la conversación completa y notas a mano en el margen izquierdo que
    señalan la parte del prompt que hace el trabajo. Abajo, la caja para responder."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=70, px_min=50)
    t1 = L.ultimo
    x0 = 318
    y0 = yb + 56
    with L.entra(t1 - 0.4, 0.6, "sube", dy=60, opaco=2.5):
        ventana(L, x0, y0, w - x0 + 80, h - y0 + 80, titulo=lam.get("chat", "Repaso"))
    cx, cw = x0 + 40, w - x0 - 40 - 34
    # tamaño: el más grande con el que la conversación y la caja de abajo caben
    caja_h = 44 + 28 * 0.8 + 40 + 64 + 26
    for pt in range(30, 23, -1):
        ps = pt + 3
        alto = 0
        for msg in lam["mensajes"]:
            if msg.get("de") == "claude":
                alto += ps * 0.85 + ps * 1.34 * (len(envolver_rico(msg["texto"], "serif", ps, cw - 56)) - 1) + ps * 0.35
            else:
                alto += 34 + pt * 0.8 + pt * 1.36 * (len(envolver_rico(msg["texto"], "sans", pt, cw - 120)) - 1) + 30
        gap = (h - 40 - caja_h - (y0 + 92) - alto) / len(lam["mensajes"])
        if gap >= 36:
            break
    gap = min(gap, 70)
    y = y0 + 92
    t = t1 + 0.2
    marcas = []
    for k, msg in enumerate(lam["mensajes"]):
        if msg.get("de") == "claude":
            lns = envolver_rico(msg["texto"], "serif", ps, cw - 56)
            with L.entra(t, 0.3, "fade"):
                L.logo("claude-glyph.svg", cx, y + 2, 34)
            with L.palabras(t + 0.05, por=0.018, dur=0.25):
                L.rico(lns, cx + 56, y + ps * 0.85, "serif", ps, TINTA, 1.34, tracking=-0.2)
            alto = ps * 0.85 + ps * 1.34 * (len(lns) - 1) + ps * 0.35
            marcas.append((y, alto, lns, cx + 56, y + ps * 0.85, "serif", ps, 1.34))
            t = L.ultimo - 0.1
        else:
            lns = envolver_rico(msg["texto"], "sans", pt, cw - 120)
            with L.entra(t, 0.35, "sube", dy=14, opaco=2):
                alto, _ = mensaje_tu(L, cx, y, cw, msg["texto"], pt, ini=t + 0.1, inicial=lam.get("inicial", "A"))
            marcas.append((y, alto, lns, cx + 84, y + 34 + pt * 0.8, "sans", pt, 1.36))
            t = L.ultimo - 0.45
        y += alto + gap
    with L.entra(t, 0.45, "sube", dy=20, opaco=2):
        caja_prompt(L, cx, h - 40 - caja_h, cw, "", 28, pie="Claude", placeholder=lam.get("entrada", "Responde a Claude"))
    # subrayados a mano en las frases que importan y notas en el margen
    libre = 0
    for j, nt in enumerate(lam.get("notas", [])):
        k = nt.get("mensaje", 0)
        my, ma, lns, tx, ty, fam, px, lh = marcas[k]
        tr = frase_en(lns, nt["frase"], tx, ty, fam, px, lh) if nt.get("frase") else []
        tn = t + 0.1 + j * 0.25
        if tr:
            with L.entra(tn, 0.45, "dibuja"):
                for a, b, yy in tr:
                    subraya(L, a - 2, b + 4, yy + px * 0.24, NARANJA if j == 0 else TINTA, 3.4, j)
            yo = tr[0][2] - px * 0.3
        else:
            yo = my + ma / 2
        el = envolver_rico(nt["texto"], "sans", 25, 200, 500)
        ly = max(yo - 4, libre + 25)
        libre = ly + 25 * 1.22 * (len(el) - 1) + 62
        lw = max(ancho_linea(e, "sans", 25, 500) for e in el)
        nota(L, nt["texto"], m, ly, (m + lw + 12, ly + 25 * 1.22 * (len(el) - 1) + 16),
             (cx - 14, yo + 4), tn + 0.2, giro=-1, ancho_max=200)


# ---------------------------------------------------------------- 2. editor

def _tokens(linea):
    """Colorea una línea de código (Python o JS) a lo simple: claves, cadenas, comentarios, números."""
    out = []
    for m_ in re.finditer(r'(#.*$|//.*$|"""[^"]*"""|"[^"]*"|\'[^\']*\'|\b\d+(?:\.\d+)?\b|\b\w+\b|\s+|.)', linea):
        s = m_.group(0)
        if s.startswith("#") or s.startswith("//"):
            c = SINTAXIS["comentario"]
        elif s[0] in "\"'":
            c = SINTAXIS["cadena"]
        elif s in CLAVES:
            c = SINTAXIS["clave"]
        elif re.fullmatch(r"\d+(?:\.\d+)?", s):
            c = SINTAXIS["numero"]
        else:
            c = TINTA
        out.append((s, c))
    return out


def linea_codigo(L, x, y, linea, px, vis=None, claro=True):
    """Una línea de código mono coloreada; `vis` corta a ese número de caracteres."""
    cw = ancho("M", "mono", 400, px)
    xx, quedan = x, len(linea) if vis is None else vis
    for s, c in _tokens(linea):
        if quedan <= 0:
            break
        parte = s[:quedan]
        quedan -= len(s)
        if parte.strip():
            col = c if claro else {TINTA: TERM_TXT}.get(c, c)
            L.capas.append(f'<text x="{xx:.1f}" y="{y:.1f}" font-family="{LM.NOMBRES["mono"]}" font-size="{px}" '
                           f'fill="{col}" xml:space="preserve">{LM.escape(parte)}</text>')
        xx += cw * len(parte)
    return x + cw * len(linea)


def d_editor(L, lam, ctx):
    """Editor de código claro con el archivo, números de línea, la línea con el problema resaltada
    y subrayada, el comentario de Claude en una tarjeta flotante y una flecha a mano. Titular abajo."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    lineas = lam["codigo"]
    px, lh = 28, 50
    ex, ey = m * 0.7, m * 0.9
    eh = 120 + lh * len(lineas) + 70
    alto_t = _alto_titulo(ctx, lam, 66, 48)
    n_pal = len(lam["titulo"].split())
    t1 = 0.15 + n_pal * 0.09 + 0.4
    with L.entra(0.1, 0.6, "sube", dy=-40, opaco=2.5):
        ventana(L, ex, ey, w - ex + 60, eh, fill="#fcfbf8", barra=False)
        L.capas.append(f'<path d="M{ex} {ey + 28} a28 28 0 0 1 28 -28 H{w + 60} V{ey + 70} H{ex} Z" fill="{BARRA}"/>')
        # pestañas: la del archivo, blanca; otra apagada
        L.caja(ex + 20, ey + 12, 300, 58, fill="#fcfbf8", rx=12, sombra=None)
        L.capas.append(f'<circle cx="{ex + 46}" cy="{ey + 41}" r="7" fill="{SINTAXIS["clave"]}"/>')
        L.plano(lam.get("archivo", "main.py"), ex + 66, ey + 49, "mono", 400, 23, TINTA)
        if lam.get("archivo2"):
            L.plano(lam["archivo2"], ex + 350, ey + 49, "mono", 400, 23, GRIS_UI)
        L.plano(lam.get("ruta", "proyecto  ›  src"), ex + 36, ey + 108, "sans", 400, 21, GRIS_UI)
    y = ey + 120 + lh * 0.8
    mala = lam.get("resaltar", 0)
    t = t1 - 0.2
    for k, ln in enumerate(lineas, 1):
        yy = y + (k - 1) * lh
        if k == mala:
            with L.entra(t + 0.45 + len(lineas) * 0.07, 0.4, "barre", caja=(ex, yy - lh * 0.72, w - ex, lh)):
                L.rect(ex, round(yy - lh * 0.72, 1), w - ex, lh, RESALTE)
        with L.entra(t + k * 0.07, 0.3, "fade"):
            L.plano(str(k), ex + 62, yy, "mono", 400, 22, "#b5b2a9", ancla="end")
            fin_x = linea_codigo(L, ex + 96, yy, ln, px)
        if k == mala and lam.get("subrayar"):
            i0 = ln.find(lam["subrayar"])
            if i0 >= 0:
                cwm = ancho("M", "mono", 400, px)
                with L.entra(t + 0.8 + len(lineas) * 0.07, 0.4, "dibuja"):
                    ondulado(L, ex + 96 + i0 * cwm, ex + 96 + (i0 + len(lam["subrayar"])) * cwm, yy + 9)
    y_mala = y + (mala - 1) * lh if mala else y
    # comentario de Claude: tarjeta blanca flotante que se monta sobre el editor
    c = lam["comentario"]
    cw = 610
    cx = w - m * 0.6 - cw
    lns = envolver_rico(c, "sans", 27, cw - 76)
    ch = 98 + 27 * 1.38 * len(lns) + 86
    cy = min(ey + eh - 70, h - alto_t - m * 1.1 - 50 - ch)
    tc = t + 1.0 + len(lineas) * 0.07
    with L.entra(tc, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(cx, cy, cw, ch, rx=24)
        L.logo("claude-glyph.svg", cx + 38, cy + 34, 34)
        L.plano("Claude", cx + 86, cy + 60, "sans", 600, 25, TINTA)
        L.plano(lam.get("sobre", f"línea {mala}"), cx + 86 + ancho("Claude", "sans", 600, 25) + 14, cy + 60,
                "sans", 400, 23, GRIS_UI)
        L.rico(lns, cx + 38, cy + 98 + 27 * 0.8, "sans", 27, TINTA, 1.38, tracking=0)
        yb = cy + ch - 70
        for j, b in enumerate(lam.get("botones", ["Explícame más", "Lo intento yo"])):
            bw = ancho(b, "sans", 500, 22) + 44
            bx = cx + 38 + j * (bw + 14) if j == 0 else bx + pw + 14
            L.caja(bx, yb, bw, 46, fill=BLANCO if j else "#f3f0e8", rx=23, sombra=None, stroke=LINEA, sw=1.5)
            L.plano(b, bx + 22, yb + 31, "sans", 500, 22, TINTA)
            pw = bw
    with L.entra(tc + 0.45, 0.6, "dibuja"):
        if mala:
            cwm_ = ancho("M", "mono", 400, px)
            cajas = [(ex + 96, y + j * lh - px * 0.85, cwm_ * len(s_), px * 1.15) for j, s_ in enumerate(lineas)]
            conecta(L, (cx, cy, cw, ch), cajas[mala - 1], ["#fcfbf8", RESALTE], color=TINTA, lienzo=(w, h),
                    evita=[c_ for j, c_ in enumerate(cajas) if j != mala - 1 and lineas[j].strip()],
                    desde="arriba", hacia="derecha")
    L.cursor(cx + 120, cy + ch - 34, 58, tc + 0.9)
    _titulo_abajo(L, ctx, lam, 66, 48)


# ---------------------------------------------------------------- 3. terminal

CC_FONDO = "#1d1d1c"          # ventana de Claude Code (dic 2026: Clawd arriba, prompt entre filetes, modo abajo)
CC_BARRA = "#262625"
CC_FILETE = "#6b6a66"
CC_CLAWD = "#d97757"
CC_MODOS = {"auto": ("#e0a83a", "auto mode on"), "plan": ("#5fa8a0", "plan mode on"),
            "ediciones": ("#b59ae0", "accept edits on")}
SEMAFORO = ("#ff5f57", "#febc2e", "#28c840")
CLAWD_CC = ["..########..", "..#o####o#..", "############", "############", "..########..", "..#.#..#.#..",
            "..#.#..#.#.."]


def clawd_terminal(L, x, y, celda, color=CC_CLAWD, ojo=CC_FONDO, alto=1.18):
    """Clawd en pixel art como en el encabezado de Claude Code (12 x 7 celdas)."""
    for r, fila in enumerate(CLAWD_CC):
        for c, ch in enumerate(fila):
            if ch == ".":
                continue
            L.rect(round(x + c * celda, 1), round(y + r * celda * alto, 1), celda + 0.6, celda * alto + 0.6,
                   ojo if ch == "o" else color)


def _chevron(L, x, y, px, color):
    """❯ dibujado (DM Mono no lo trae)."""
    k = px / 24
    L.camino(f"M{x:.1f} {y - 15 * k:.1f} L{x + 7 * k:.1f} {y - 8 * k:.1f} L{x:.1f} {y - 1 * k:.1f}", color, 2.6 * k)


def _icono_modo(L, modo, x, y, px, color):
    """▶▶ de auto, ⏸ de plan o ⏵⏵ de aceptar ediciones, dibujados como formas."""
    k = px / 24
    if modo == "plan":
        for dx in (0, 8):
            L.rect(round(x + dx * k, 1), round(y - 16 * k, 1), round(4 * k, 1), round(15 * k, 1), color)
        return x + 20 * k
    for dx in (0, 11):
        L.capas.append(f'<path d="M{x + dx * k:.1f} {y - 16 * k:.1f} L{x + (dx + 10) * k:.1f} {y - 8.5 * k:.1f} '
                       f'L{x + dx * k:.1f} {y - 1 * k:.1f} Z" fill="{color}"/>')
    return x + 27 * k


def _punto(L, x, y, px, color):
    """⏺ de Claude Code (herramienta o respuesta)."""
    L.capas.append(f'<circle cx="{x:.1f}" cy="{y - px * 0.36:.1f}" r="{px * 0.27:.1f}" fill="{color}"/>')


def _codo(L, x, y, px, color):
    """⎿ dibujado."""
    L.camino(f"M{x:.1f} {y - px * 0.85:.1f} L{x:.1f} {y - px * 0.3:.1f} L{x + px * 0.5:.1f} {y - px * 0.3:.1f}", color, 2)


def d_terminal(L, lam, ctx):
    """Terminal de Claude Code como se ve hoy (dic 2026): ventana macOS con semáforo y título
    «carpeta — claude — 72×20», encabezado con Clawd en pixel art, «Claude Code» y la carpeta,
    la conversación (pedido, herramientas con su punto, salida, diff, resultado) y abajo el
    prompt ❯ entre dos filetes con la línea de modo (auto, plan o aceptar ediciones). El
    pedido se escribe en la caja del prompt, se envía y sube a la conversación."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=68, px_min=48)
    t1 = L.ultimo
    px, lh = 23, 37
    cwm = ancho("M", "mono", 400, px)
    carpeta = lam.get("carpeta", "~/proyecto")
    nombre = carpeta.rstrip("/").split("/")[-1].lstrip("~") or "proyecto"
    tx = m * 0.55
    tw = w - 2 * tx
    ty = yb + 52
    nota_txt = lam.get("nota")
    nh = 0
    if nota_txt:
        nlns = envolver_rico(nota_txt, "sans", 26, 520 - 70 - ancho("Tip: ", "sans", 600, 26))
        nh = 34 + 26 * 1.75 + 26 * 1.38 * (len(nlns) - 1) + 20
    th = h - m * 0.6 - ty
    xi = tx + 30
    ancho_txt = tw - 60
    with L.entra(t1 - 0.4, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(tx, ty, tw, th, fill=CC_FONDO, rx=26)
        L.capas.append(f'<path d="M{tx:.1f} {ty + 52:.1f} V{ty + 26:.1f} a26 26 0 0 1 26 -26 H{tx + tw - 26:.1f} '
                       f'a26 26 0 0 1 26 26 V{ty + 52:.1f} Z" fill="{CC_BARRA}"/>')
        for k_, c in enumerate(SEMAFORO):
            L.capas.append(f'<circle cx="{tx + 28 + k_ * 24:.1f}" cy="{ty + 26:.1f}" r="7.5" fill="{c}"/>')
        L.plano(f"{nombre} — claude — 72×20", tx + tw / 2, ty + 33, "mono", 400, 19, TERM_TENUE, ancla="middle")
    # encabezado
    y = ty + 82
    cel = 7
    with L.entra(t1 - 0.1, 0.4, "fade"):
        clawd_terminal(L, xi, y, cel)
        x2 = xi + 12 * cel + 34
        L.plano("Claude Code", x2, y + 20, "mono", 500, px, TERM_TXT)
        L.plano(lam.get("subtitulo", carpeta), x2, y + 20 + 30, "mono", 400, px, TERM_TENUE)
        if lam.get("rama"):
            L.plano(lam["rama"], x2, y + 20 + 60, "mono", 400, px, TERM_TENUE)
    y += 7 * cel + 58
    # pie: prompt entre filetes y línea de modo
    y_modo = ty + th - 30
    y_f2 = y_modo - 38
    y_prompt = y_f2 - 24
    y_f1 = y_prompt - 44
    ped = lam["pedido"]
    plns = LM._lineas_mono(ped, ancho_txt - 40, px)
    n = sum(len(s_) for s_ in plns) + len(plns) - 1
    tp = t1 + 0.25
    vis, enc, fin = L.tecleo(n, tp)
    enviado = L.t is None or L.t >= fin + 0.35
    with L.entra(t1, 0.4, "fade"):
        for yy in (y_f1, y_f2):
            L.capas.append(f'<line x1="{xi - 14:.1f}" y1="{yy:.1f}" x2="{tx + tw:.1f}" y2="{yy:.1f}" '
                           f'stroke="{CC_FILETE}" stroke-width="2"/>')
        _chevron(L, xi, y_prompt, px, TERM_TXT)
        color_m, texto_m = CC_MODOS.get(lam.get("modo", "auto"), CC_MODOS["auto"])
        xm = _icono_modo(L, lam.get("modo", "auto"), xi, y_modo, px, color_m)
        L.plano(texto_m, xm + 10, y_modo, "mono", 400, px, color_m)
        L.plano("(shift+tab to cycle)", xm + 10 + cwm * (len(texto_m) + 1), y_modo, "mono", 400, px, TERM_TENUE)
    xp = xi + 26
    if not enviado:
        # escribiendo en la caja (solo la última línea visible, como la terminal)
        txt = " ".join(plns)[:vis]
        cola = txt[-int((ancho_txt - 40) / cwm):]
        L.plano(cola, xp, y_prompt, "mono", 400, px, TERM_TXT)
        L.rect(round(xp + len(cola) * cwm + 1, 1), y_prompt - 21, round(cwm, 1), 27, TERM_TXT)
    else:
        ph = lam.get("siguiente", "describe la siguiente tarea")
        L.rect(round(xp, 1), y_prompt - 21, round(cwm, 1), 27, TERM_TXT)
        L.plano(ph[1:], xp + cwm, y_prompt, "mono", 400, px, TERM_TENUE)
        L.plano(ph[0], xp, y_prompt, "mono", 400, px, CC_FONDO)
    # conversación
    t = (fin + 0.4) if L.t is not None else t1
    if enviado:
        with L.entra(fin + 0.35, 0.3, "fade"):
            bh_ = len(plns) * lh + 14
            L.rect(xi - 14, y - px - 4, tw - 30 - 16 + 14, bh_, "#2b2b29")
            _chevron(L, xi, y, px, TERM_TENUE)
            for k_, s_ in enumerate(plns):
                L.plano(s_, xp, y + k_ * lh, "mono", 400, px, TERM_TXT)
        y += len(plns) * lh + 30
    marcas = {}
    filas = lam["lineas"]
    limite = y_f1 - 20
    for k_, f in enumerate(filas):
        if y > limite:
            break
        tipo, txt = f.get("tipo", "texto"), f["texto"]
        if enviado:
            with L.entra(t + k_ * 0.16, 0.3, "fade"):
                if tipo == "herramienta":
                    _punto(L, xi + 6, y, px, VERDE_OK)
                    nom, _, resto = txt.partition("(")
                    L.plano(nom, xi + 26, y, "mono", 500, px, TERM_TXT)
                    if resto:
                        L.plano("(" + resto, xi + 26 + cwm * len(nom), y, "mono", 400, px, TERM_TENUE)
                elif tipo == "salida":
                    _codo(L, xi + 30, y, px, TERM_TENUE)
                    L.plano(txt, xi + 30 + cwm * 1.6, y, "mono", 400, px, TERM_TENUE)
                elif tipo in ("mas", "menos"):
                    fondo, color, signo = (MAS_FONDO, MAS_TXT, "+") if tipo == "mas" else (MENOS_FONDO, MENOS_TXT, "-")
                    L.rect(xi + 26, y - lh * 0.7, tw - 30 - 26 - 30, lh, fondo)
                    L.plano(signo, xi + 38, y, "mono", 400, px, color)
                    L.plano(txt.replace(" ", "\u00a0"), xi + 38 + cwm * 2, y, "mono", 400, px, color)
                elif tipo == "ok":
                    _codo(L, xi + 30, y, px, TERM_TENUE)
                    L.plano(txt, xi + 30 + cwm * 1.6, y, "mono", 400, px, VERDE_OK)
                else:
                    _punto(L, xi + 6, y, px, TERM_TXT)
                    L.plano(txt, xi + 26, y, "mono", 400, px, TERM_TXT)
        marcas[k_] = (y, f)
        y += lh
    # nota blanca flotante con «Tip:»
    if nota_txt:
        nw = 520
        nx = tx + tw - nw + 16
        ny = max(y + 40, y_f1 - nh - 30)
        tn = t + len(filas) * 0.16 + 0.2
        with L.entra(tn, 0.5, "sube", dy=30, opaco=2.5):
            L.caja(nx, ny, nw, nh, rx=24)
            te = ancho("Tip: ", "sans", 600, 26)
            L.plano("Tip:", nx + 35, ny + 34 + 26 * 0.95, "sans", 600, 26, TINTA)
            l1 = envolver_rico(nota_txt, "sans", 26, nw - 70 - te)[:1]
            primera = " ".join(p_ for p_, _ in l1[0])
            L.plano(primera, nx + 35 + te, ny + 34 + 26 * 0.95, "sans", 400, 26, MUTED)
            resto = nota_txt[len(primera):].strip()
            if resto:
                L.rico(envolver_rico(resto, "sans", 26, nw - 70), nx + 35, ny + 34 + 26 * 0.95 + 26 * 1.38, "sans", 26,
                       MUTED, 1.38, tracking=0)
        apunta = lam.get("apunta")
        if apunta is not None and apunta in marcas:
            # caja de cada fila según su texto real; la señalada es el objetivo y las demás se evitan
            def _caja_fila(yy, ff):
                izq, extra = {"salida": (30, 1.6), "ok": (30, 1.6), "mas": (38, 2), "menos": (38, 2)}.get(
                    ff.get("tipo", "texto"), (26, 0))
                return (xi + izq, yy - px * 0.8, cwm * (len(ff["texto"]) + extra), px * 1.1)
            with L.entra(tn + 0.4, 0.55, "dibuja"):
                conecta(L, (nx, ny, nw, nh), _caja_fila(*marcas[apunta]), [CC_FONDO], color=BLANCO,
                        evita=[_caja_fila(*v) for k_, v in marcas.items() if k_ != apunta], lienzo=(w, h),
                        desde="arriba", hacia="derecha")


# ---------------------------------------------------------------- 4. contraste

def _col_chat(L, x, y, w, prompt, resp, apagada, t0, alto_p=None, alto_r=None, px=25):
    px = int(px)
    """Una columna de «así no / mejor así»: el prompt del usuario y la respuesta de Claude."""
    fill = _mezcla(BLANCO, L.fondo_hex, 0.45) if apagada else BLANCO
    col = GRIS_UI if apagada else TINTA
    pl = envolver_rico(prompt, "sans", px, w - 70)
    ap = alto_p or (36 + px * 0.8 + px * 1.36 * (len(pl) - 1) + 34)
    sombra = None if apagada else "sombra"
    with L.entra(t0, 0.5, "sube", dy=24, opaco=2.5):
        L.caja(x, y, w, ap, fill=fill, rx=24, sombra=sombra)
        L.caja(x + 22, y + 22, 34, 34, fill=TINTA if not apagada else "#bdb9b0", rx=17, sombra=None)
        L.plano("A", x + 39, y + 46, "sans", 600, 18, CREMA, ancla="middle")
    yb = y + 36 + px * 0.8
    lns_p = pl
    escribe(L, pl, x + 70, yb, "sans", px, col, 1.36, None if apagada else t0 + 0.3)
    t1 = L.ultimo if not apagada else t0 + 0.5
    y2 = y + ap + 26
    rl = envolver_rico(resp, "serif", px + 2, w - 78)
    ar = alto_r or (40 + (px + 2) * 0.85 + (px + 2) * 1.34 * (len(rl) - 1) + 34)
    with L.entra(t1, 0.45, "sube", dy=18, opaco=2.5):
        L.caja(x, y2, w, ar, fill=fill, rx=24, sombra=sombra)
        L.logo("claude-glyph.svg", x + 24, y2 + 30, 30)
    with L.palabras(t1 + 0.15, por=0.035, dur=0.3):
        L.rico(rl, x + 66, y2 + 40 + (px + 2) * 0.85, "serif", px + 2, col, 1.34, tracking=-0.2)
    return y2 + ar, (pl, x + 70, yb, ap), L.ultimo


def d_contraste(L, lam, ctx):
    """Así no / mejor así lado a lado, cada uno con la respuesta que provoca. El malo va
    atenuado y tachado; el bueno blanco y levantado. Abajo la razón con «Por qué:»."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    L.fondo_hex = ctx.get("fondo_hex", "#e3dad0")
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=68, px_min=50)
    t1 = L.ultimo
    gap_c = 26
    cw = (w - 2 * m - gap_c) / 2
    mal, bien = lam["mal"], lam["bien"]
    pq = lam.get("por_que", "")
    alto_pq = alto_tip(w - 2 * m, pq, 30, "Por qué:") if pq else 0
    def altos(d):
        pl = envolver_rico(d["prompt"], "sans", px, cw - 70)
        rl = envolver_rico(d["respuesta"], "serif", px + 2, cw - 78)
        return (36 + px * 0.8 + px * 1.36 * (len(pl) - 1) + 34, 40 + (px + 2) * 0.85 + (px + 2) * 1.34 * (len(rl) - 1) + 34)
    for px in range(40, 23, -1):
        a1, a2 = altos(mal), altos(bien)
        ap, ar = max(a1[0], a2[0]), max(a1[1], a2[1])
        bloque = 50 + ap + 26 + ar + 60 + alto_pq
        if h - m * 1.0 - yb - bloque >= 110:
            break
    libre = h - m * 1.0 - yb - bloque
    g = max(40, min(150, libre / 3))
    y = yb + g
    with L.entra(t1 - 0.3, 0.4, "fade"):
        L.icono("x", m, y - 26, 30, NARANJA, 3)
        L.plano(lam.get("etiqueta_mal", "Así no"), m + 42, y, "sans", 600, 27, MUTED)
    tb = t1 + 0.9
    with L.entra(tb - 0.1, 0.4, "fade"):
        L.icono("check", m + cw + gap_c, y - 26, 30, TINTA, 3)
        L.plano(lam.get("etiqueta_bien", "Mejor así"), m + cw + gap_c + 42, y, "sans", 600, 27, TINTA)
    y += 28
    fin1, (pl, xp, ypb, _), _ = _col_chat(L, m, y, cw, mal["prompt"], mal["respuesta"], True, t1 - 0.2, ap, ar, px)
    # tachadura naranja sobre el prompt malo
    for j, ln in enumerate(pl):
        wl = ancho_linea(ln, "sans", px)
        with L.entra(t1 + 0.35 + j * 0.15, 0.3, "dibuja"):
            L.linea(xp - 2, round(ypb + j * px * 1.36 - 8, 1), round(xp + wl + 2, 1), round(ypb + j * px * 1.36 - 8, 1), NARANJA, 2.6)
    with L.mueve(0, 0):
        fin2, _, tf = _col_chat(L, m + cw + gap_c, y - 10, cw, bien["prompt"], bien["respuesta"], False, tb, ap, ar, px)
    if pq:
        with L.entra(tf, 0.5, "sube"):
            tip(L, m, max(fin1, fin2) + g, w - 2 * m, pq, 30, TINTA, "Por qué:")


# ---------------------------------------------------------------- 5. foco

def d_foco(L, lam, ctx):
    """La pantalla de inicio de claude.ai atenuada de base (barra lateral, saludo, sugerencias)
    y la caja del prompt blanca, levantada y más grande, en foco; el prompt se escribe y el cursor
    hace clic en enviar. Una nota a mano y la ficha «Tip:» abajo."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = ctx.get("fondo_hex", "#e3dad0")
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=70, px_min=50)
    t1 = L.ultimo
    tp = lam.get("tip")
    alto_t = alto_tip(w - 2 * m, tp, 28) if tp else 0
    vx, vy = m * 0.5, yb + 50
    vh = h - m * 0.9 - alto_t - 46 - vy
    base = _mezcla(VENTANA, fondo, 0.42)
    gris = _mezcla(TINTA, base, 0.86)
    with L.entra(t1 - 0.45, 0.6, "sube", dy=50, opaco=2.5):
        ventana(L, vx, vy, w - vx + 80, vh, fill=base, sombra="sombra2")
        # barra lateral con renglones grises
        L.rect(vx + 24, vy + 70, 200, 44, gris, rx=12)
        for k in range(7):
            ww = [150, 120, 170, 96, 140, 110, 160][k]
            L.rect(vx + 30, vy + 150 + k * 54, ww, 16, gris, rx=8)
        L.linea(vx + 250, vy + 60, vx + 250, vy + vh - 20, gris, 2)
        # saludo serif atenuado con el asterisco
        cx = vx + 250 + (w - vx - 250) / 2
        sal = lam.get("saludo", "Buenas noches, Ana")
        sw_ = ancho(sal, "serif", 400, 46)
        L.capas.append(f'<g opacity="0.45">')
        L.logo("claude-glyph.svg", cx - sw_ / 2 - 30, vy + 112, 44)
        L.capas.append("</g>")
        L.plano(sal, cx - sw_ / 2 + 30, vy + 150, "serif", 400, 46, _mezcla(TINTA, base, 0.55))
    # caja del prompt en foco: más ancha que su hueco, levantada
    cw = w - 2 * m + 20
    x_c = m - 10
    y_c = vy + 210
    lns = envolver_rico(lam["prompt"], "sans", 31, cw - 84)
    alto_c = 44 + 31 * 0.8 + 31 * 1.36 * (len(lns) - 1) + 40 + 64 + 26
    n_car = len(" ".join(lam["prompt"].split()))
    tc = t1 - 0.1
    llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
    clic = llega + 0.12
    with L.entra(tc, 0.55, "escala", centro=(w / 2, y_c + alto_c / 2), opaco=2.5):
        hc, boton = caja_prompt(L, x_c, y_c, cw, lam["prompt"], 31, ini=tc + 0.35, presion=L.pulso(clic),
                                pie=lam.get("modelo", "Claude"), placeholder="¿Cómo te ayudo hoy?")
    L.cursor(boton[0] - 6, boton[1] - 4, 60, llega, sale=True)
    # sugerencias atenuadas bajo la caja
    yy = y_c + hc + 34
    xx = x_c + 20
    fr = lam.get("frase")
    tr = frase_en(lns, fr, x_c + 42, y_c + 44 + 31 * 0.8, "sans", 31, 1.36) if (fr and lam.get("nota")) else []
    tope = (tr[-1][0] - 40) if tr else w + 40
    for s_ in lam.get("sugerencias", ["Aprender", "Escribir", "Código", "Investigar"]):
        bw = ancho(s_, "sans", 500, 24) + 52
        if xx + bw > tope:
            break
        with L.entra(clic + 0.2, 0.4, "fade"):
            L.caja(xx, yy, bw, 52, fill="none", rx=26, sombra=None, stroke=gris, sw=2)
            L.plano(s_, xx + 26, yy + 34, "sans", 500, 24, _mezcla(TINTA, base, 0.5))
        xx += bw + 14
    if lam.get("nota"):
        if tr:
            with L.entra(clic + 0.35, 0.45, "dibuja"):
                for a, b, yy2 in tr:
                    subraya(L, a, b, yy2 + 9, NARANJA, 3.6)
            ox, oy = (tr[-1][0] + tr[-1][1]) / 2, tr[-1][2] + 22
        else:
            ox, oy = w / 2, y_c + alto_c
        ny = yy + 52 + 70
        nx = max(m + 20, tr[-1][0] - 20) if tr else m + 40
        nl = envolver_rico(lam["nota"], "sans", 25, w - m - nx - 10, 500)
        with L.entra(clic + 0.9, 0.4, "sube", dy=8):
            L.rico(nl, nx, ny + 26, "sans", 25, TINTA, 1.22, tracking=0, peso=500)
        c_nota = (nx, ny + 26 - 25, max(ancho_linea(l_, "sans", 25) for l_ in nl), 25 * 1.22 * len(nl))
        c_obj = (tr[-1][0], tr[-1][2] - 26, tr[-1][1] - tr[-1][0], 38) if tr else (x_c, y_c, cw, hc)
        # los renglones del prompt que quedan debajo de la frase no se pisan
        otros = [(x_c + 42, y_c + 44 + 31 * 0.8 + j * 31 * 1.36 - 26, ancho_linea(l_, "sans", 31), 34)
                 for j, l_ in enumerate(lns) if tr and y_c + 44 + 31 * 0.8 + j * 31 * 1.36 > tr[-1][2] + 5]
        with L.entra(clic + 0.6, 0.55, "dibuja"):
            conecta(L, (c_nota[0], c_nota[1] - 8, c_nota[2], c_nota[3] + 8), c_obj, [BLANCO, base], color=TINTA,
                    evita=otros, lienzo=(w, h), desde="arriba", hacia="abajo")
    if tp:
        with L.entra(L.fin_anim, 0.5, "sube"):
            tip(L, m, h - m * 0.9 - alto_t, w - 2 * m, tp, 28)


# ---------------------------------------------------------------- 6. diagonal

def d_diagonal(L, lam, ctx):
    """Prompt, respuesta y resultado como tarjetas blancas apiladas en diagonal (historieta en una
    sola imagen): cada una con su pestaña (chip mono y etiqueta), unidas por flechas a mano."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = ctx.get("fondo_hex", "#e3dad0")
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=70, px_min=50, ancho_max=w - 2 * m)
    t1 = L.ultimo
    cards = lam["tarjetas"][:3]
    n = len(cards)
    CW = 700
    dx = (w - 2 * m + 40 - CW) / max(1, n - 1)
    rot = [-1.6, 1.2, -0.6]
    altos = []
    cont = []
    for c in cards:
        tipo = c.get("tipo", "respuesta")
        if tipo == "prompt":
            lns = envolver_rico(c["texto"], "sans", 31, CW - 90)
            a = 96 + 31 * 0.8 + 31 * 1.36 * (len(lns) - 1) + 40 + 52 + 26
        elif tipo == "resultado":
            lns = envolver_rico(c["texto"], "serif", 46, CW - 100)
            a = 96 + 46 * 0.85 + 46 * 1.18 * (len(lns) - 1) + 56 + 60 + 44
        else:
            lns = envolver_rico(c["texto"], "serif", 32, CW - 120)
            a = 96 + 32 * 0.85 + 32 * 1.34 * (len(lns) - 1) + 50
        altos.append(a); cont.append(lns)
    total = sum(altos)
    libre = h - m * 0.8 - yb - total
    sol = -max(-60, min(10, (libre - 120) / max(1, n - 1)))   # >0: se encima; <0: separación
    total = sum(altos) - sol * (n - 1)
    gap0 = max(50, (h - m * 0.8 - yb - total) * 0.4)
    y = yb + gap0
    t = t1 - 0.3
    pos = []
    for k, (c, a, lns) in enumerate(zip(cards, altos, cont)):
        x = m - 20 + k * dx
        tipo = c.get("tipo", "respuesta")
        cxr, cyr = x + CW / 2, y + a / 2
        with L.entra(t, 0.6, "sube", dx=160, dy=-10, opaco=2.5):
            L.capas.append(f'<g transform="rotate({rot[k % 3]} {cxr:.1f} {cyr:.1f})">')
            L.caja(x, y, CW, a, rx=30)
            # pestaña: chip mono, etiqueta y los tres puntos
            ult = k == n - 1
            L.caja(x + 40, y + 30, 70, 44, fill=NARANJA if ult else "none", rx=22, sombra=None,
                   stroke=None if ult else TINTA, sw=2)
            L.plano(f"{k + 1:02d}", x + 75, y + 60, "mono", 500, 24, BLANCO if ult else TINTA, ancla="middle")
            L.plano(c.get("etiqueta", ""), x + 128, y + 61, "sans", 500, 25, MUTED)
            for j in range(3):
                L.capas.append(f'<circle cx="{x + CW - 70 + j * 16:.1f}" cy="{y + 52:.1f}" r="4" fill="{LINEA}"/>')
            yt = y + 96
            if tipo == "prompt":
                L.rico(lns, x + 44, yt + 31 * 0.8, "sans", 31, TINTA, 1.36, tracking=0)
                yf = y + a - 26 - 52
                boton_enviar(L, x + CW - 44 - 52, yf, 52)
                L.capas.append(f'<circle cx="{x + 70:.1f}" cy="{yf + 26:.1f}" r="22" fill="none" stroke="{LINEA}" stroke-width="2"/>')
            elif tipo == "resultado":
                L.rico(lns, x + 50, yt + 46 * 0.85, "serif", 46, TINTA, 1.18, tracking=-0.6)
                yy = yt + 46 * 0.85 + 46 * 1.18 * (len(lns) - 1) + 56
                bw = ancho(c.get("boton", "Voltear"), "sans", 500, 24) + 50
                L.caja(x + 50, yy, bw, 56, fill=TINTA, rx=28, sombra=None)
                L.plano(c.get("boton", "Voltear"), x + 75, yy + 37, "sans", 500, 24, CREMA)
                if c.get("pie"):
                    L.plano(c["pie"], x + CW - 50, yy + 37, "sans", 400, 23, GRIS_UI, ancla="end")
                for j in range(int(c.get("total", 3))):
                    L.capas.append(f'<circle cx="{x + 50 + bw + 40 + j * 22:.1f}" cy="{yy + 28:.1f}" r="6" '
                                   f'fill="{TINTA if j == 0 else LINEA}"/>')
            else:
                L.logo("claude-glyph.svg", x + 44, yt + 2, 32)
                L.rico(lns, x + 92, yt + 32 * 0.85, "serif", 32, TINTA, 1.34, tracking=-0.2)
            L.capas.append("</g>")
        pos.append((x, y, a))
        t += 0.55
        y += a - sol
    # flechas a mano de una tarjeta a la siguiente, por el costado izquierdo
    for k in range(n - 1):
        x, y0, a = pos[k]
        x2, y2, _ = pos[k + 1]
        with L.entra(t1 + 0.2 + (k + 1) * 0.55, 0.45, "dibuja"):
            # sale del canto de abajo (corregido por el giro de la tarjeta) y entra por el costado de la siguiente
            baja = -math.sin(math.radians(rot[k % 3])) * CW * 0.42
            conecta(L, (x + 10, y0, max(60, x2 - x - 40), a + baja), (x2, y2 + 60, CW, pos[k + 1][2] - 120), [fondo],
                    color=TINTA, lienzo=(w, h), desde="abajo", hacia="izquierda")


# ---------------------------------------------------------------- 7. anotado

def d_anotado(L, lam, ctx):
    """El prompt en una caja de claude.ai, partido en sus partes: cada parte con su marcatexto
    pastel y, a la derecha, una llave a mano con la etiqueta (Contexto, Tarea, Formato, Límite)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=70, px_min=50)
    t1 = L.ultimo
    partes = lam["partes"]
    cw = 690
    lh = 1.42
    sep = 30
    tp = lam.get("tip")
    alto_t = alto_tip(w - 2 * m, tp, 28) if tp else 0
    for px in range(40, 29, -1):
        bloques = [envolver_rico(p["texto"], "sans", px, cw - 90) for p in partes]
        alto_txt = sum(px * lh * len(b) for b in bloques) + sep * (len(bloques) - 1)
        ch = 56 + alto_txt + 30 + 64 + 30
        if h - m * 0.9 - yb - ch - alto_t >= 160:
            break
    libre = h - m * 0.9 - yb - ch - alto_t
    g = max(40, min(100, libre / 2.2))
    y = yb + g
    x = m
    with L.entra(t1 - 0.4, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(x, y, cw, ch, rx=28, stroke=LINEA, sw=1.5)
        yf = y + ch - 30 - 52
        L.capas.append(f'<circle cx="{x + 68:.1f}" cy="{yf + 26:.1f}" r="24" fill="none" stroke="{LINEA}" stroke-width="2"/>')
        L.camino(f"M{x + 68:.1f} {yf + 15:.1f} V{yf + 37:.1f} M{x + 57:.1f} {yf + 26:.1f} H{x + 79:.1f}", MUTED, 2.6)
        boton_enviar(L, x + cw - 44 - 52, yf, 52)
    yy = y + 56 + px * 0.8
    t = t1
    colores = ["salvia", "azul", "lavanda", "arena", "rosa"]
    for k, (p, b) in enumerate(zip(partes, bloques)):
        col = MARCAS.get(p.get("color", colores[k % 5]), p.get("color"))
        tk = t + k * 0.5
        y_ini = yy - px * 0.82
        for j, ln in enumerate(b):
            wl = ancho_linea(ln, "sans", px)
            yl = yy + j * px * lh
            with L.entra(tk + 0.25 + j * 0.12, 0.35, "barre", caja=(x + 40, yl - px * 0.95, wl + 16, px * 1.3)):
                L.resaltador(x + 40, yl - px * 0.9, wl + 6, px * 1.18, col)
        with L.entra(tk, 0.4, "fade"):
            L.rico(b, x + 45, yy, "sans", px, TINTA, lh, tracking=0)
        y_fin = yy + (len(b) - 1) * px * lh + px * 0.3
        bx = x + cw + 18
        with L.entra(tk + 0.35, 0.4, "dibuja"):
            llave(L, bx, y_ini, y_fin, TINTA, 3)
        with L.entra(tk + 0.55, 0.35, "sube", dy=8):
            L.capas.append(f'<circle cx="{bx + 50:.1f}" cy="{(y_ini + y_fin) / 2 - 1:.1f}" r="8" fill="{_mezcla(col, TINTA, 0.25)}"/>')
            L.plano(p["etiqueta"], bx + 66, (y_ini + y_fin) / 2 + 9, "sans", 600, 27, TINTA)
        yy += px * lh * len(b) + sep
    if tp:
        with L.entra(L.fin_anim, 0.5, "sube"):
            tip(L, m, y + ch + g, w - 2 * m, tp, 28)


# ---------------------------------------------------------------- 8. foto

def d_foto(L, lam, ctx):
    """Foto real de escritorio a sangre arriba; encima de su canto, la caja del prompt que se
    escribe y, corrida, la respuesta de Claude. Titular y bajada abajo."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    corte = round(h * lam.get("alto_foto", 0.5))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(lam["foto"], 0, 0, w, corte, foco=lam.get("foco", "xMidYMid"), inicio=LM._ini(lam))
    cw = w - 2 * m
    lns = envolver_rico(lam["prompt"], "sans", 29, cw - 84)
    alto_c = 44 + 29 * 0.8 + 29 * 1.36 * (len(lns) - 1) + 40 + 64 + 26
    y_c = corte - alto_c * 0.55
    tc = 0.45
    n_car = len(" ".join(lam["prompt"].split()))
    llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
    clic = llega + 0.12
    with L.entra(tc, 0.55, "sube", dy=40, opaco=2.5):
        hc, boton = caja_prompt(L, m, y_c, cw, lam["prompt"], 29, ini=tc + 0.35, presion=L.pulso(clic),
                                pie=lam.get("modelo", "Claude"))
    L.cursor(boton[0] - 6, boton[1] - 4, 58, llega, sale=True)
    y = y_c + hc + 26
    if lam.get("respuesta"):
        rx = m + 70
        rl = envolver_rico(lam["respuesta"], "serif", 28, w - m - rx - 110)
        rh = 40 + 28 * 0.85 + 28 * 1.34 * (len(rl) - 1) + 36
        with L.entra(clic + 0.15, 0.45, "escala", centro=(w / 2, y + rh / 2)):
            L.caja(rx, y, w - m - rx, rh, rx=24, sombra="sombra2", opacidad=0.96)
            L.logo("claude-glyph.svg", rx + 30, y + 32, 32)
        with L.palabras(clic + 0.3, por=0.035, dur=0.3):
            L.rico(rl, rx + 80, y + 40 + 28 * 0.85, "serif", 28, TINTA, 1.34, tracking=-0.2)
        y += rh
    resto = h - m * 0.95 - y
    alto = _alto_titulo(ctx, lam, 62, 46)
    yt = y + max(40, (resto - alto) * 0.55)
    with L.palabras(0.15):
        yb, _ = _titulo(L, ctx, lam["titulo"], yt, ancla="start", max_lineas=3, px_max=62, px_min=46)
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 28, w - 2 * m)
        with L.entra(0.9, 0.5, "sube"):
            L.rico(ls, m, yb + 28 + 28 * 0.8, "sans", 28, MUTED, 1.36, tracking=0)


# ---------------------------------------------------------------- 9. antes y después

def d_antes_despues(L, lam, ctx):
    """Antes: apuntes revueltos en una hoja atenuada y girada. En medio, el prompt. Después: la
    guía de estudio limpia, blanca y levantada, que se sale por la derecha y por abajo."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = ctx.get("fondo_hex", "#e3dad0")
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=68, px_min=50)
    t1 = L.ultimo
    antes, despues = lam["antes"], lam["despues"]
    # hoja de antes
    aw, ah = 430, 430
    ax, ay = m - 6, yb + 70
    hoja = _mezcla("#fbf8f1", fondo, 0.25)
    with L.entra(t1 - 0.35, 0.5, "fade"):
        L.plano(lam.get("etiqueta_antes", "Antes"), m, ay - 22, "sans", 600, 26, MUTED)
    with L.entra(t1 - 0.3, 0.55, "sube", dy=30, opaco=2.5):
        L.capas.append(f'<g transform="rotate(-2.5 {ax + aw / 2} {ay + ah / 2})">')
        L.caja(ax, ay, aw, ah, fill=hoja, rx=10, sombra="sombra2")
        for j in range(9):
            L.linea(ax + 24, ay + 74 + j * 40, ax + aw - 24, ay + 74 + j * 40, "#e3ddcf", 1.5)
        yy = ay + 64
        for j, ln in enumerate(antes["lineas"][:8]):
            dxj = [0, 26, 8, 40, 0, 18, 30, 4][j]
            L.plano(ln, ax + 30 + dxj, yy, "serif-it", 400, 27, "#77746c")
            if j in antes.get("tachar", []):
                L.linea(ax + 26 + dxj, yy - 9, ax + 34 + dxj + ancho(ln, "serif-it", 400, 27), yy - 7, "#77746c", 2)
            yy += 40
        L.capas.append(f'<ellipse cx="{ax + aw - 90}" cy="{ay + ah - 70}" rx="58" ry="30" fill="none" stroke="#9a968c" stroke-width="2.2" transform="rotate(-8 {ax + aw - 90} {ay + ah - 70})"/>')
        L.plano("??", ax + aw - 104, ay + ah - 60, "serif-it", 400, 28, "#77746c")
        L.capas.append("</g>")
    # prompt bajo la hoja
    pw_ = aw + 40 - 40 - 28
    py_ = ay + ah + 70
    lns = envolver_rico(lam["prompt"], "sans", 26, pw_ - 104)
    with L.entra(t1 + 0.2, 0.5, "sube", dy=20, opaco=2.5):
        L.plano(lam.get("etiqueta_prompt", "Le pides"), m, py_ - 22, "sans", 600, 26, MUTED)
        ph = 36 + 26 * 0.8 + 26 * 1.36 * (len(lns) - 1) + 34
        L.caja(m, py_, pw_, ph, rx=24, stroke=LINEA, sw=1.5)
        L.caja(m + 22, py_ + 22, 34, 34, fill=TINTA, rx=17, sombra=None)
        L.plano("A", m + 39, py_ + 46, "sans", 600, 18, CREMA, ancla="middle")
    escribe(L, lns, m + 72, py_ + 36 + 26 * 0.8, "sans", 26, TINTA, 1.36, t1 + 0.45)
    tg = L.ultimo
    with L.entra(t1 + 0.05, 0.45, "dibuja"):
        et = ancho(lam.get("etiqueta_prompt", "Le pides"), "sans", 600, 26)
        conecta(L, (ax + 20, ay, aw - 60, ah + 6), (m, py_, pw_, ph), [fondo], color=TINTA, lienzo=(w, h),
                evita=[(m, py_ - 46, et, 32)], desde="abajo", hacia="arriba", largo_min=40)
    # guía de después
    gx = m + aw + 40 - 40
    gy = yb + 150
    gw = w - gx + 60
    gh = h - gy + 60
    with L.entra(tg - 0.1, 0.45, "fade"):
        L.plano(lam.get("etiqueta_despues", "Después"), gx + 10, gy - 22, "sans", 600, 26, TINTA)
    with L.entra(tg, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(gx, gy, gw, gh, rx=28)
    vis_w = w - gx - 40
    yy = gy + 62 + 44 * 0.8
    with L.entra(tg + 0.3, 0.4, "fade"):
        L.rico(envolver_rico(despues["titulo"], "serif", 44, vis_w - 40, 500), gx + 40, yy, "serif", 44, TINTA, 1.1,
               tracking=-0.8, peso=500)
    yy += 44 * 0.6 + 36
    tt = tg + 0.45
    for k, sec in enumerate(despues.get("secciones", [])):
        with L.entra(tt + k * 0.18, 0.4, "sube", dy=10):
            L.plano(sec["titulo"], gx + 40, yy, "sans", 600, 25, TINTA)
            sl = envolver_rico(sec["texto"], "sans", 24, vis_w - 60)
            L.rico(sl, gx + 40, yy + 38, "sans", 24, MUTED, 1.36, tracking=0)
        yy += 38 + 24 * 1.36 * len(sl) + 22
    if despues.get("preguntas"):
        yy += 6
        with L.entra(tt + 0.6, 0.35, "dibuja"):
            L.capas.append(f'<line x1="{gx + 40}" y1="{yy - 30:.1f}" x2="{gx + vis_w}" y2="{yy - 30:.1f}" stroke="{LINEA}" stroke-width="1.5"/>')
        with L.entra(tt + 0.65, 0.4, "fade"):
            L.plano(despues.get("etiqueta_preguntas", "Para practicar"), gx + 40, yy + 4, "sans", 600, 25, TINTA)
        yy += 48
        for k, q in enumerate(despues["preguntas"]):
            ql = envolver_rico(q, "sans", 24, vis_w - 100)
            with L.entra(tt + 0.8 + k * 0.15, 0.4, "sube", dy=10):
                L.capas.append(f'<circle cx="{gx + 54}" cy="{yy - 8:.1f}" r="13" fill="none" stroke="{TINTA}" stroke-width="2.2"/>')
                L.rico(ql, gx + 84, yy, "sans", 24, TINTA, 1.34, tracking=0)
            yy += 24 * 1.34 * len(ql) + 18
    with L.entra(tg - 0.2, 0.5, "dibuja"):
        conecta(L, (m, py_, pw_, ph), (gx, py_ + ph + 40, gw, h - py_ - ph - 120), [fondo], color=TINTA,
                lienzo=(w, h), desde="abajo", hacia="izquierda")


# ---------------------------------------------------------------- 10. plantilla

def _flujo(texto, px, ancho_max, fam="mono"):
    """Parte una plantilla con [huecos] en renglones. Devuelve [[(texto, es_hueco, ancho)]]."""
    tok = []
    for parte in re.split(r"(\[[^\]]+\])", texto):
        if not parte:
            continue
        if parte.startswith("["):
            tok.append((parte[1:-1], True))
        else:
            pal = parte.split()
            if tok and tok[-1][1] and pal and not parte[0].isspace() and len(pal[0]) <= 2:
                t_, _ = tok.pop()
                tok.append((t_, "pega:" + pal.pop(0)))
            tok += [(p, False) for p in pal]
    esp = ancho(" ", fam, 400, px)
    lineas, act, wact = [], [], 0
    for t, hueco in tok:
        tw = ancho(t, "sans-it" if hueco else fam, 400, px - 4 if hueco else px) + (34 if hueco else 0)
        if isinstance(hueco, str):
            tw += ancho(hueco[5:], fam, 400, px) + 4
        add = tw + (esp if act else 0)
        if act and wact + add > ancho_max:
            lineas.append(act); act, wact = [], 0; add = tw
        act.append((t, hueco, tw)); wact += add
    lineas.append(act)
    return lineas, esp


def d_plantilla(L, lam, ctx):
    """Plantilla para copiar: el prompt en mono con los huecos como píldoras punteadas, el botón
    Copiar que el cursor pulsa, y abajo cómo queda llena (los valores con marcatexto)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    yb = _titulo_izq(L, ctx, lam, m * 1.05, px_max=70, px_min=50)
    t1 = L.ultimo
    px = 31
    cw = w - 2 * m
    lineas, esp = _flujo(lam["plantilla"], px, cw - 90)
    lh = px * 1.9
    ch = 104 + lh * len(lineas) + 30
    ej = lam.get("ejemplo", "")
    el = envolver_rico(ej, "sans", 28, cw - 120)
    eh = 36 + 28 * 0.8 + 28 * 1.4 * (len(el) - 1) + 34
    tp = lam.get("tip")
    alto_t = alto_tip(cw, tp, 27) if tp else 0
    libre = h - m * 0.9 - yb - ch - 70 - eh - alto_t
    g = max(36, min(90, libre / 3))
    y = yb + g
    with L.entra(t1 - 0.4, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(m, y, cw, ch, fill=BLANCO, rx=28)
        L.plano(lam.get("rotulo", "Plantilla"), m + 45, y + 62, "sans", 600, 26, TINTA)
        L.plano(lam.get("rotulo_sub", "para cualquier materia"), m + 45 + ancho(lam.get("rotulo", "Plantilla"), "sans", 600, 26) + 14,
                y + 62, "sans", 400, 24, GRIS_UI)
        L.linea(m + 45, y + 88, m + cw - 45, y + 88, "#ece9e2", 1.5)
    # botón Copiar con el cursor
    bt = lam.get("boton", "Copiar")
    bw = ancho(bt, "sans", 500, 23) + 82
    bx, by = m + cw - 40 - bw, y + 28
    llega = t1 + 1.5
    clic = llega + 0.12
    hecho = L.t is not None and L.t >= clic + 0.05
    with L.entra(t1 - 0.2, 0.4, "fade"):
        L.caja(bx, by, bw, 48, fill=TINTA if hecho else "#f3f0e8", rx=24, sombra=None, stroke=None if hecho else LINEA, sw=1.5)
        col = CREMA if hecho else TINTA
        if hecho:
            L.icono("check", bx + 20, by + 11, 26, col, 2.6)
        else:
            L.capas.append(f'<rect x="{bx + 22}" y="{by + 13}" width="16" height="19" rx="3" fill="none" stroke="{col}" stroke-width="2"/>'
                           f'<rect x="{bx + 27}" y="{by + 18}" width="16" height="19" rx="3" fill="#f3f0e8" stroke="{col}" stroke-width="2"/>')
        L.plano(lam.get("boton_hecho", "Copiado") if hecho else bt, bx + 56, by + 32, "sans", 500, 23, col)
    yy = y + 104 + px * 0.8 + 6
    t = t1
    for j, ln in enumerate(lineas):
        xx = m + 45
        with L.entra(t + j * 0.12, 0.35, "fade"):
            for tt, hueco, tw in ln:
                if hueco:
                    cwh = tw - (ancho(hueco[5:], "mono", 400, px) + 4 if isinstance(hueco, str) else 0)
                    L.caja(xx, yy - px * 0.98, cwh, px * 1.45, fill="#f6f3ec", rx=px * 0.72, sombra=None,
                           stroke="#a9a59b", sw=2)
                    L.capas[-1] = L.capas[-1].replace("/>", ' stroke-dasharray="7 6"/>')
                    L.plano(tt, xx + 17, yy - 2, "sans-it", 400, px - 4, MUTED)
                    if isinstance(hueco, str):
                        L.plano(hueco[5:], xx + tw - ancho(hueco[5:], "mono", 400, px), yy, "mono", 400, px, TINTA)
                else:
                    L.plano(tt, xx, yy, "mono", 400, px, TINTA)
                xx += tw + esp
        yy += lh
    L.cursor(bx + bw - 34, by + 30, 56, llega)
    # cómo queda
    y2 = y + ch + g + 40
    with L.entra(clic + 0.2, 0.4, "fade"):
        L.plano(lam.get("etiqueta_ejemplo", "Así queda"), m, y2 - 22, "sans", 600, 26, MUTED)
    with L.entra(clic + 0.25, 0.5, "sube", dy=24, opaco=2.5):
        L.caja(m, y2, cw, eh, fill=BURBUJA, rx=24, sombra=None)
        L.caja(m + 22, y2 + 22, 36, 36, fill=TINTA, rx=18, sombra=None)
        L.plano("A", m + 40, y2 + 47, "sans", 600, 19, CREMA, ancla="middle")
    yt = y2 + 36 + 28 * 0.8
    for v in lam.get("valores", []):
        for a, b, yy2 in frase_en(el, v, m + 80, yt, "sans", 28, 1.4):
            with L.entra(clic + 0.75, 0.4, "barre", caja=(a - 6, yy2 - 32, b - a + 14, 42)):
                L.resaltador(a - 4, yy2 - 29, b - a + 6, 36, MARCAS["arena"])
    with L.entra(clic + 0.35, 0.4, "fade"):
        L.rico(el, m + 80, yt, "sans", 28, TINTA, 1.4, tracking=0)
    if tp:
        with L.entra(L.fin_anim, 0.5, "sube"):
            tip(L, m, h - m * 0.9 - alto_t, cw, tp, 27)


DISENOS = {"conversacion": d_conversacion, "editor": d_editor, "terminal": d_terminal, "contraste": d_contraste,
           "foco": d_foco, "diagonal": d_diagonal, "anotado": d_anotado, "foto": d_foto,
           "antes_despues": d_antes_despues, "plantilla": d_plantilla}


def l_codigo(L, lam, ctx):
    d = lam.get("diseno", "conversacion")
    m_ = re.search(r'fill="(#[0-9a-fA-F]{6})"', L.capas[0])
    ctx = {**ctx, "fondo_hex": m_.group(1) if m_ else "#e3dad0"}
    if d not in DISENOS:
        raise SystemExit(f"Lámina codigo: diseño «{d}» desconocido ({', '.join(DISENOS)}).")
    DISENOS[d](L, lam, ctx)


TIPOS_CODIGO = {"codigo": l_codigo}
