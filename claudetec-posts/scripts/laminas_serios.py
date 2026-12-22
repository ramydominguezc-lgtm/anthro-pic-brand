#!/usr/bin/env python3
"""Láminas «serias» (ciencia, investigación, datos) y el tema navideño de ClaudeTec.

No se corre solo: `laminas.py` lo carga la primera vez que un encargo pide uno de estos
tipos o el tema `navidad`. Sale de investigacion/serios.md (40 piezas de Anthropic y
Claude: Índice Económico, Science Blog, interpretabilidad, felicitaciones de diciembre)
y de investigacion/propuesta-motor-serios.md.

Tipos nuevos:
    grafica          figura con marco greige, tarjeta marfil y pie en dos niveles
                     (lineas, barras_h, barras_v, puntos)
    hallazgos        varios resultados sin «1. 2. 3.» (indice, entradilla, ranking)
    paper            tarjeta de cita de un paper o reporte, con ficha y botón
    cifra_contexto   una cifra con su comparación y su fuente
    diagrama         flujo de 3 a 8 nodos (regiones, apilado)
    titulo_partido   portada de ciencia: línea sans negrita + línea serif y un collage
                     de archivo con un solo elemento resaltado
    postal           felicitación del tema navidad (tarjeta o terminal)

Tema: "tema": "navidad" (en el encargo o en una lámina) con "variante": "tarjeta" o
"terminal". Ver references/encargos.md.

Regla de color (Índice Económico 2026): un solo color de dato por lámina. La serie o barra
protagonista va en naranja de datos #eb6834, la comparación en azul #4a8fde y lo demás en
grises. El naranja del logo (#d97757) sigue reservado al logo y a Clawd.
"""
import base64, io, math, os, re

import laminas as LM
from laminas import (Lam, ancho, envolver_rico, ajustar_rico, balancear, ancho_linea, _titulo,
                     BLANCO, NOMBRES)
from componer import CREMA, TINTA, MUTED, LINEA, RAIZ
from movimiento import EASE, SUAVE, prog, clamp
import medios

# ---------------------------------------------------------------- tokens (medidos en serios/)

MARCO_FIG = "#e8e5dc"      # fondo greige de figura (Índice Económico, «How scientists use Claude»)
TARJETA_FIG = "#faf9f5"    # tarjeta marfil de la figura
EJE = "#73726d"            # ejes, topes, bordes de anotación
TXT_EJE = "#63625e"        # números y títulos de eje, categorías
REJILLA = "#eeede9"
BANDA = "#efebe3"          # bandas y zonas sombreadas
DATO = "#eb6834"           # serie protagonista (naranja de datos, no el del logo)
DATO_2 = "#4a8fde"         # comparación
DATO_GRIS = "#73726d"      # otros, antes, referencia
DATO_TENUE = "#cfcbc2"     # lo muy secundario
ERROR = "#3d3d3a"
REGION = {"salvia": "#e9eee7", "azul": "#e6edf3", "rosa": "#f4eaeb", "greige": "#efece6"}
BORDE_REGION = {"salvia": "#6f8f7a", "azul": "#6f93bf", "rosa": "#c27b8e", "greige": "#a9a59b"}
NODO_FINAL = "#d47766"
FLECHA = "#6b6a65"
GRANATE = "#603030"        # flechas del grafo de atribución
PILA = "#e9e4d8"           # tarjetas apiladas
PILA_BORDE = "#4a4740"
PANEL = {"noche": "#0f2f5c", "salvia": "#6f8a7a", "lavanda": "#8d88a8", "tinta": "#24231f", "papel": "#efe9dc"}
CUADRO = "#d8d0bf"          # líneas del papel cuadriculado
RETICULA = "#c9c3b5"
AMARILLO = "#f2e14c"

# temporada
NAV_SALVIA, NAV_ONDA, NAV_TARJETA = "#728a5a", "#86a06d", "#f6f6f0"
TERM_FONDO, TERM_BARRA, TERM_TITULO = "#1e1e1c", "#3d3d3b", "#8a877f"
NAV_VERDE, NAV_VERDE_CLARO, NAV_ROSA = "#427260", "#6fa58c", "#b86a80"
TERM_TEXTO, TERM_TENUE = "#f6f6f0", "#a9a69d"

# texto de las gráficas: medido para leerse en el teléfono (una lámina de 1080 se ve a ~390 pt;
# 20 px quedaban en ~7 pt). Antes de la ronda 7 eran 20/22.
FX_NUM, FX_TIT, FX_SERIE, FX_ANOT, FX_BANDA = 24, 25, 24, 23, 21

TIPOS_FIGURA = ("grafica", "diagrama")
FORMAS = ("lineas", "barras_h", "barras_v", "puntos")

# ---------------------------------------------------------------- utilidades


def _fmt(v, dec=None, unidad=""):
    if dec is None:
        dec = 0 if abs(v - round(v)) < 1e-9 else 1
    return f"{v:.{dec}f}{unidad}"


def _paso_bonito(rango, n=5):
    bruto = rango / max(1, n)
    e = 10 ** math.floor(math.log10(bruto)) if bruto > 0 else 1
    for k in (1, 2, 2.5, 5, 10):
        if bruto <= k * e:
            return k * e
    return 10 * e


def _escala(vals, cfg):
    """(min, max, paso) del eje: lo que diga el encargo o redondeado hacia afuera."""
    lo = cfg.get("min")
    hi = cfg.get("max")
    vmin, vmax = min(vals), max(vals)
    if lo is None:
        lo = 0 if vmin >= 0 else vmin
    if hi is None:
        hi = vmax
    paso = cfg.get("paso") or _paso_bonito(hi - lo)
    if cfg.get("min") is None:
        lo = math.floor(lo / paso) * paso
    if cfg.get("max") is None:
        hi = math.ceil(hi / paso - 1e-9) * paso
        if hi <= vmax and cfg.get("aire", True):
            hi += paso
    return lo, hi, paso


def _ticks(lo, hi, paso):
    out, v = [], lo
    while v <= hi + paso * 1e-6:
        out.append(round(v, 6))
        v += paso
    return out


def _lineas_planas(texto, fam, peso, px, ancho_max, max_l=None):
    ls = envolver_rico(texto, fam, px, ancho_max, peso, peso)
    if max_l and len(ls) > max_l:
        ls = ls[:max_l]
    return ls


def _ajusta(texto, fam, peso, ancho_max, max_l, px_max, px_min):
    for px in range(px_max, px_min - 1, -2):
        ls = envolver_rico(texto, fam, px, ancho_max, peso, peso)
        if len(ls) <= max_l:
            return px, balancear(texto, fam, px, ancho_max, peso) if peso == 400 else ls
    return px_min, envolver_rico(texto, fam, px_min, ancho_max, peso, peso)[:max_l]


def _txt(L, lineas, x, y, fam, peso, px, color, lh=1.2, ancla="start", tracking=0):
    """Texto en una sola familia y peso (líneas de envolver_rico). Devuelve la base de la última."""
    return L.rico(lineas, x, y, fam, px, color, lh, ancla=ancla, peso=peso, peso_neg=peso, tracking=tracking)


def _mixto(tokens, ancho_max, px):
    """tokens: [(palabra, fam, peso)] -> líneas que caben en ancho_max."""
    lineas, actual, w = [], [], 0
    for p, fam, peso in tokens:
        pw = ancho(p, fam, peso, px)
        sp = ancho(" ", fam, 400, px) if actual else 0
        if actual and w + sp + pw > ancho_max:
            lineas.append(actual); actual, w, sp = [], 0, 0
        actual.append((p, fam, peso)); w += sp + pw
    if actual:
        lineas.append(actual)
    return lineas


def _pinta_mixto(L, lineas, x, y, px, color, lh=1.3):
    for i, ln in enumerate(lineas):
        partes = []
        for j, (p, fam, peso) in enumerate(ln):
            t = p + (" " if j < len(ln) - 1 else "")
            from html import escape
            partes.append(f'<tspan font-family="{NOMBRES[fam]}" font-weight="{peso}">{escape(t)}</tspan>')
        L.capas.append(f'<text x="{x:.1f}" y="{y + i * px * lh:.1f}" font-size="{px}" fill="{color}" '
                       f'letter-spacing="0" xml:space="preserve">' + "".join(partes) + "</text>")
    return y + (len(lineas) - 1) * px * lh


def _logo_arriba(L, ctx, oscuro=False):
    """Con bloque LiFE el logo del grupo va arriba a la izquierda y más grande. Devuelve la y libre."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    if not ctx.get("life"):
        return None
    with L.fijo():
        alto = L.logo("claudetec--claro.svg" if oscuro else "claudetec.svg", m, m * 0.6, 270)
    return m * 0.6 + alto


def _pildora_boton(L, txt, cx, y, px=26, alto=64):
    tw = ancho(txt, "sans", 500, px)
    bw = tw + 64
    L.caja(cx - bw / 2, y, bw, alto, fill=MARCO_FIG, rx=alto / 2 if alto < 50 else 14, sombra=None, stroke=LINEA, sw=1.5)
    L.plano(txt, cx, y + alto / 2 + px * 0.36, "sans", 500, px, TINTA, ancla="middle")
    return bw


def _flecha_punta(L, x, y, ang, color, s=12):
    a1, a2 = ang + math.pi - 0.45, ang + math.pi + 0.45
    L.capas.append(f'<path d="M{x:.1f} {y:.1f} L{x + s * math.cos(a1):.1f} {y + s * math.sin(a1):.1f} '
                   f'L{x + s * math.cos(a2):.1f} {y + s * math.sin(a2):.1f} Z" fill="{color}"/>')


# ---------------------------------------------------------------- sistema de figura

def _pie_figura(lam, ancho_pie):
    """Medidas del pie de figura en dos niveles: (alto, partes)."""
    partes, alto = [], 0
    if lam.get("figura"):
        partes.append(("figura", lam["figura"].upper()))
        alto += 18 + 16
    if lam.get("hallazgo"):
        ls = _lineas_planas(lam["hallazgo"], "sans", 600, 30, ancho_pie, 2)
        partes.append(("hallazgo", ls))
        alto += 30 * 1.22 * len(ls) + 8
    if lam.get("descripcion"):
        ls = _lineas_planas(lam["descripcion"], "sans", 400, 22, ancho_pie, 2)
        partes.append(("descripcion", ls))
        alto += 22 * 1.38 * len(ls) + 6
    if lam.get("fuente"):
        ls = _lineas_planas(lam["fuente"], "mono", 400, 17, ancho_pie, 2)
        partes.append(("fuente", ls))
        alto += 17 * 1.4 * len(ls) + 4
    return alto, partes


def _pinta_pie(L, partes, x, y, t0):
    """Pinta el pie de figura con su base de arriba en y. Aparece en dos tiempos."""
    for k, (cual, val) in enumerate(partes):
        with L.entra(t0 + 0.12 * k, 0.45, "sube", dy=10):
            if cual == "figura":
                L.plano(val, x, y + 18, "mono", 400, 18, MUTED, tracking=1.5)
                y += 18 + 16
            elif cual == "hallazgo":
                yb = _txt(L, val, x, y + 30 * 0.9, "sans", 600, 30, TINTA, 1.22, tracking=-0.3)
                y = yb + 30 * 0.32 + 8
            elif cual == "descripcion":
                yb = _txt(L, val, x, y + 22 * 0.95, "sans", 400, 22, MUTED, 1.38)
                y = yb + 22 * 0.43 + 6
            else:
                yb = _txt(L, val, x, y + 17 * 1.0, "mono", 400, 17, MUTED, 1.4)
                y = yb + 17 * 0.4 + 4
    return y


def marco_figura(L, lam, ctx):
    """Marco de figura de 2026: fondo greige (el de la lámina), titular corto en sans negrita
    arriba, tarjeta marfil y pie de figura abajo. Devuelve (caja de la tarjeta, t0, pinta_pie)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    oscuro = False
    y = _logo_arriba(L, ctx, oscuro)
    y = (y + 44) if y else m * 0.62
    titulo = (lam.get("titulo") or "").replace("**", "")
    t1 = 0.15
    if titulo:
        px, ls = _ajusta(titulo, "sans", 600, w - 2 * m, 2, 52, 40)
        with L.palabras(0.15, por=0.08):
            yb = _txt(L, ls, w / 2, y + px * 0.86, "sans", 600, px, TINTA, 1.14, ancla="middle", tracking=-0.9)
        t1 = L.ultimo
        y = yb + px * 0.3
    if lam.get("subtitulo"):
        ls = _lineas_planas(lam["subtitulo"], "sans", 500, 26, w - 2 * m, 2)
        with L.entra(t1 - 0.15, 0.45, "fade"):
            yb = _txt(L, ls, w / 2, y + 30, "sans", 500, 26, MUTED, 1.3, ancla="middle")
        y = yb + 10
    ancho_pie = w - 2 * m - (240 if ctx.get("life") else 0)
    alto_pie, partes = _pie_figura(lam, ancho_pie)
    fin = h - m * 0.62
    y_pie = fin - alto_pie
    yc = y + 34
    hc = (y_pie - 36) - yc
    xc, wc = 48, w - 96
    with L.entra(t1 - 0.25, 0.5, "fade"):
        L.caja(xc, yc, wc, hc, fill=TARJETA_FIG, rx=22, sombra=None)

    def pie(t):
        _pinta_pie(L, partes, m, y_pie, t)
    return (xc, yc, wc, hc), t1 + 0.05, pie


# ---------------------------------------------------------------- gráficas

def _colores_series(series):
    if sum(1 for s in series if s.get("resaltar")) > 1:
        raise SystemExit("grafica: solo una serie puede llevar «resaltar» (un color de dato por lámina).")
    if len(series) > 4:
        raise SystemExit("grafica: máximo 4 series.")
    hay_resalte = any(s.get("resaltar") for s in series)
    out, grises = [], 0
    for k, s in enumerate(series):
        if s.get("color"):
            out.append(s["color"])
        elif s.get("resaltar") or (not hay_resalte and k == 0):
            out.append(DATO)
        elif s.get("comparar"):
            out.append(DATO_2)
        else:
            out.append(DATO_GRIS if grises == 0 else DATO_TENUE)
            grises += 1
    return out


def _texto_vertical(L, txt, x, y, px, color, peso=500):
    L.capas.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{NOMBRES["sans"]}" font-weight="{peso}" '
                   f'font-size="{px}" fill="{color}" text-anchor="middle" transform="rotate(-90 {x:.1f} {y:.1f})">'
                   f'{txt}</text>')


def _anotacion(L, an, px0, py0, pw, ph):
    txt = an["texto"]
    tw = ancho(txt, "sans", 500, FX_NUM)
    bw, bh = tw + 32, 44
    x = px0 + pw * float(an.get("x", 0.06))
    y = py0 + ph * (1 - float(an.get("y", 0.92)))
    x = min(x, px0 + pw - bw)
    L.caja(x, y, bw, bh, fill=TARJETA_FIG, rx=10, sombra=None, stroke=EJE, sw=2)
    L.plano(txt, x + 16, y + bh / 2 + 7, "sans", 500, FX_NUM, TINTA)


def _eje_y(L, ticks, lo, hi, px0, py0, ph, x_ini, x_fin, unidad, dec, rejilla=True, titulo=None, x_tit=None):
    Y = lambda v: py0 + ph * (1 - (v - lo) / (hi - lo))
    for v in ticks:
        yy = Y(v)
        if rejilla and abs(v - lo) > 1e-9:
            L.linea(x_ini, round(yy, 1), x_fin, round(yy, 1), REJILLA, 1.5)
        L.linea(x_ini - 8, round(yy, 1), x_ini, round(yy, 1), EJE, 2)
        L.plano(_fmt(v, dec if dec is not None and abs(v - round(v)) > 1e-9 else None), x_ini - 16, yy + 7,
                "sans", 400, FX_NUM, TXT_EJE, ancla="end")
    if titulo:
        _texto_vertical(L, titulo, x_tit, py0 + ph / 2, FX_TIT, TXT_EJE)
    return Y


def _area_trazado(g, caja, etiquetas_der=0, etiquetas_y=None, abajo=72):
    """Área de trazado dentro de la tarjeta: deja lugar a números del eje y, título del eje y,
    etiquetas directas a la derecha y categorías abajo."""
    xc, yc, wc, hc = caja
    izq = 40 + (etiquetas_y or 0) + 18 + (40 if (g.get("eje_y") or {}).get("titulo") else 0)
    arriba = 48
    der = 44 + etiquetas_der
    abajo += 34 if (g.get("eje_x") or {}).get("titulo") else 0
    return xc + izq, yc + arriba, wc - izq - der, hc - arriba - abajo


def g_lineas(L, g, caja, t0):
    cats = g["categorias"]
    series = g["series"]
    cols = _colores_series(series)
    n = len(cats)
    vals = [v for s in series for v in s["valores"] if v is not None]
    ey = g.get("eje_y") or {}
    lo, hi, paso = _escala(vals, ey)
    ticks = _ticks(lo, hi, paso)
    unidad, dec = g.get("unidad", ""), g.get("decimales")
    ancho_y = max(ancho(_fmt(v, dec, unidad), "sans", 400, FX_NUM) for v in ticks)
    ancho_et = max(ancho(s["nombre"], "sans", 600, FX_SERIE) for s in series) + 14
    px0, py0, pw, ph = _area_trazado(g, caja, ancho_et, ancho_y)
    margen_x = 26
    X = lambda i: px0 + margen_x + (pw - 2 * margen_x) * (i / max(1, n - 1))
    # ejes, rejilla y categorías
    with L.entra(t0, 0.4, "fade"):
        for b in g.get("bandas", []):
            xa, xb = max(px0, X(b["desde"])), min(px0 + pw, X(b["hasta"]))
            L.rect(round(xa, 1), round(py0, 1), round(xb - xa, 1), round(ph, 1), BANDA)
            if b.get("rotulo"):
                L.plano(b["rotulo"], (xa + xb) / 2, py0 + 26, "sans", 600, FX_BANDA, TXT_EJE, ancla="middle")
        Y = _eje_y(L, ticks, lo, hi, px0, py0, ph, px0, px0 + pw, unidad, dec,
                   titulo=ey.get("titulo"), x_tit=caja[0] + 40)
        L.linea(px0, py0 - 6, px0, py0 + ph, EJE, 2)
        L.linea(px0, py0 + ph, px0 + pw, py0 + ph, EJE, 2)
        # etiquetas con paso regular contado desde la última (la más reciente siempre se lee);
        # el paso crece hasta que la etiqueta más ancha cabe en su hueco
        anchos_c = max(ancho(p, "sans", 400, FX_NUM) for c in cats for p in str(c).split("\n"))
        hueco = (pw - 2 * margen_x) / max(1, n - 1)
        cada = max(1, math.ceil(n / int(g.get("max_etiquetas_x", 7))), math.ceil((anchos_c + 18) / max(1, hueco)))
        for i, c in enumerate(cats):
            if (n - 1 - i) % cada:
                continue
            L.linea(round(X(i), 1), py0 + ph, round(X(i), 1), py0 + ph + 8, EJE, 2)
            for k, parte in enumerate(str(c).split("\n")):
                L.plano(parte, X(i), py0 + ph + 38 + (FX_NUM + 4) * k, "sans", 400, FX_NUM, TXT_EJE, ancla="middle")
        ex = g.get("eje_x") or {}
        if ex.get("titulo"):
            L.plano(ex["titulo"], px0 + pw / 2, py0 + ph + 100, "sans", 500, FX_TIT, TXT_EJE, ancla="middle")
    t = t0 + 0.35
    ref = g.get("referencia")
    if ref and "valor" in ref:
        with L.entra(t, 0.5, "dibuja"):
            yy = round(Y(ref["valor"]), 1)
            L.capas.append(f'<line x1="{px0}" y1="{yy}" x2="{px0 + pw}" y2="{yy}" stroke="{ERROR}" '
                           f'stroke-width="2" stroke-dasharray="8 6"/>')
        if ref.get("rotulo"):
            with L.entra(t + 0.4, 0.4, "fade"):
                L.plano(ref["rotulo"], px0 + pw - 6, Y(ref["valor"]) - 10, "sans", 500, FX_BANDA, TXT_EJE, ancla="end")
    # etiquetas directas: se separan si chocan
    fin_y = []
    for s in series:
        ult = max(i for i, v in enumerate(s["valores"]) if v is not None)
        fin_y.append([Y(s["valores"][ult]) + 7, ult])
    orden = sorted(range(len(series)), key=lambda k: fin_y[k][0])
    for a, b in zip(orden, orden[1:]):
        if fin_y[b][0] - fin_y[a][0] < 26:
            fin_y[b][0] = fin_y[a][0] + 26
    # la serie resaltada se dibuja al final (encima) pero entra primero
    orden_pinta = sorted(range(len(series)), key=lambda k: 1 if cols[k] == DATO else 0)
    orden_entra = sorted(range(len(series)), key=lambda k: 0 if cols[k] == DATO else 1)
    for k in orden_pinta:
        s, col = series[k], cols[k]
        ti = t + 0.25 * orden_entra.index(k)
        pts = [(X(i), Y(v)) for i, v in enumerate(s["valores"]) if v is not None]
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        with L.entra(ti, 1.2, "barre", caja=(px0 - 10, py0 - 10, pw + 20, ph + 20)):
            L.camino(d, col, 3)
            for x, y in pts:
                L.capas.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="{col}"/>')
        with L.entra(ti + 1.05, 0.35, "fade"):
            x_ult = X(fin_y[k][1])
            L.plano(s["nombre"], x_ult + 12, fin_y[k][0], "sans", 600, FX_SERIE, col)
    if g.get("anotacion"):
        with L.entra(L.fin_anim, 0.35, "escala", centro=(px0 + pw / 2, py0 + ph / 2)):
            _anotacion(L, g["anotacion"], px0, py0, pw, ph)


def _barra_h(L, x, y, largo, grueso, color, r=6):
    if largo <= 0.5:
        return
    r = min(r, largo / 2, grueso / 2)
    L.capas.append(f'<path d="M{x:.1f} {y:.1f} H{x + largo - r:.1f} Q{x + largo:.1f} {y:.1f} {x + largo:.1f} {y + r:.1f} '
                   f'V{y + grueso - r:.1f} Q{x + largo:.1f} {y + grueso:.1f} {x + largo - r:.1f} {y + grueso:.1f} '
                   f'H{x:.1f} Z" fill="{color}"/>')


def _barra_v(L, x, y_base, alto, grueso, color, r=6):
    """Barra vertical con el extremo del valor redondeado (alto negativo = hacia abajo)."""
    if abs(alto) <= 0.5:
        return
    s = 1 if alto > 0 else -1
    a = abs(alto)
    r = min(r, a / 2, grueso / 2)
    top = y_base - s * a
    L.capas.append(f'<path d="M{x:.1f} {y_base:.1f} V{top + s * r:.1f} Q{x:.1f} {top:.1f} {x + r:.1f} {top:.1f} '
                   f'H{x + grueso - r:.1f} Q{x + grueso:.1f} {top:.1f} {x + grueso:.1f} {top + s * r:.1f} '
                   f'V{y_base:.1f} Z" fill="{color}"/>')


def _items_barras(g):
    """Barras de una serie: [(nombre, valor, color)] ya ordenadas (mayor a menor, «otros» al final)."""
    if g.get("series") and len(g["series"]) > 1 and g["forma"] == "barras_h":
        raise SystemExit("grafica barras_h: una sola serie (para comparar dos, usa barras_v).")
    if g.get("barras"):
        items = [dict(b) for b in g["barras"]]
    else:
        s = g["series"][0]
        items = [{"nombre": c, "valor": v} for c, v in zip(g["categorias"], s["valores"])]
        for b in items:
            if b["nombre"] in (g.get("otros") or []):
                b["otros"] = True
            if b["nombre"] == g.get("resaltar"):
                b["resaltar"] = True
    if len(items) > 12:
        raise SystemExit("grafica: máximo 12 barras.")
    if sum(1 for b in items if b.get("resaltar")) > 1:
        raise SystemExit("grafica: solo una barra puede llevar «resaltar».")
    if g.get("ordenar", True):
        items.sort(key=lambda b: (bool(b.get("otros")), -b["valor"]))
    hay = any(b.get("resaltar") for b in items)
    for b in items:
        if b.get("otros"):
            # «otros» no puede pesar más que las barras de datos: con una resaltada va tenue
            b["color"] = DATO_TENUE if hay else DATO_GRIS
        elif hay:
            b["color"] = DATO if b.get("resaltar") else DATO_TENUE
        else:
            b["color"] = DATO
    return items


def g_barras_h(L, g, caja, t0):
    items = _items_barras(g)
    unidad, dec = g.get("unidad", ""), g.get("decimales")
    n = len(items)
    xc, yc, wc, hc = caja
    px_cat = FX_NUM + 1 if n <= 8 else FX_NUM - 1
    max_et = 300
    etis = [_lineas_planas(str(b["nombre"]), "sans", 500, px_cat, max_et, 2) for b in items]
    ancho_cat = max(ancho_linea(ln, "sans", px_cat, 500, 500) for ls in etis for ln in ls)
    ex = g.get("eje_x") or {}
    con_eje = g.get("eje", True)
    izq = 40 + ancho_cat + 18
    px0, py0 = xc + izq, yc + 44
    abajo = (72 + (34 if ex.get("titulo") else 0)) if con_eje else 36
    vmax = max(b["valor"] for b in items)
    ancho_val = max(ancho(_fmt(b["valor"], dec, unidad), "sans", 600, FX_SERIE) for b in items) + 20
    pw = wc - izq - 40 - ancho_val
    ph = hc - 44 - abajo
    lo, hi, paso = _escala([0, vmax], ex)
    X = lambda v: px0 + pw * (v - lo) / (hi - lo)
    banda = ph / n
    grueso = min(64, banda * 0.62)
    with L.entra(t0, 0.4, "fade"):
        L.linea(px0, py0 - 4, px0, py0 + ph, EJE, 2)
        if con_eje:
            L.linea(px0, py0 + ph, px0 + pw, py0 + ph, EJE, 2)
            for v in _ticks(lo, hi, paso):
                L.linea(round(X(v), 1), py0 + ph, round(X(v), 1), py0 + ph + 8, EJE, 2)
                L.plano(_fmt(v, dec), X(v), py0 + ph + 38, "sans", 400, FX_NUM, TXT_EJE, ancla="middle")
            if ex.get("titulo"):
                L.plano(ex["titulo"], px0 + pw / 2, py0 + ph + 82, "sans", 500, FX_TIT, TXT_EJE, ancla="middle")
        for k, ls in enumerate(etis):
            cy = py0 + banda * (k + 0.5)
            _txt(L, ls, px0 - 18, cy + px_cat * 0.36 - (len(ls) - 1) * px_cat * 0.6, "sans", 500, px_cat, TXT_EJE,
                 1.2, ancla="end")
    for k, b in enumerate(items):
        ti = t0 + 0.3 + 0.06 * k
        q = prog(L.t, ti, 0.7, SUAVE)
        L._marca(ti + 0.7)
        y = py0 + banda * (k + 0.5) - grueso / 2
        largo = (X(b["valor"]) - px0) * q
        _barra_h(L, px0 + 1, y, largo, grueso, b["color"])
        with L.entra(ti + 0.55, 0.3, "fade"):
            L.plano(_fmt(b["valor"], dec, unidad), X(b["valor"]) + 10, y + grueso / 2 + 7, "sans", 600, FX_SERIE, TXT_EJE)
    if g.get("anotacion"):
        with L.entra(L.fin_anim, 0.35, "fade"):
            _anotacion(L, g["anotacion"], px0, py0, pw, ph)


def g_barras_v(L, g, caja, t0):
    cats = g["categorias"]
    series = g["series"]
    if len(cats) > 12:
        raise SystemExit("grafica: máximo 12 categorías.")
    cols = _colores_series(series)
    unidad, dec = g.get("unidad", ""), g.get("decimales")
    vals = [v for s in series for v in s["valores"]] + [0]
    ey = g.get("eje_y") or {}
    lo, hi, paso = _escala(vals, ey)
    ticks = _ticks(lo, hi, paso)
    ancho_y = max(ancho(_fmt(v, dec, unidad), "sans", 400, FX_NUM) for v in ticks)
    n, ns = len(cats), len(series)
    xc, yc, wc, hc = caja
    leyenda = ns > 1
    caja2 = (xc, yc + (46 if leyenda else 0), wc, hc - (46 if leyenda else 0))
    px0, py0, pw, ph = _area_trazado(g, caja2, 0, ancho_y, abajo=88)
    banda = pw / n
    # con 2 o 3 categorías la barra salía de 300 px y la lámina se volvía un bloque naranja
    grueso_total = min(banda * 0.66, 150 * len(series) + 8 * (len(series) - 1))
    sep = 4 if ns > 1 else 0
    gb = (grueso_total - sep * (ns - 1)) / ns
    Y = lambda v: py0 + ph * (1 - (v - lo) / (hi - lo))
    y0 = Y(0) if lo < 0 else py0 + ph
    with L.entra(t0, 0.4, "fade"):
        _eje_y(L, ticks, lo, hi, px0, py0, ph, px0, px0 + pw, unidad, dec, titulo=ey.get("titulo"),
               x_tit=xc + 40)
        L.linea(px0, py0 - 6, px0, py0 + ph, EJE, 2)
        L.linea(px0, round(y0, 1), px0 + pw, round(y0, 1), EJE, 2)
        for i, c in enumerate(cats):
            cx = px0 + banda * (i + 0.5)
            ls = _lineas_planas(str(c), "sans", 500, FX_NUM, banda - 8, 2)
            _txt(L, ls, cx, py0 + ph + 36, "sans", 500, FX_NUM, TXT_EJE, 1.2, ancla="middle")
        if leyenda:
            lx = px0
            for s, col in zip(series, cols):
                L.capas.append(f'<circle cx="{lx + 8:.1f}" cy="{yc + 44:.1f}" r="8" fill="{col}"/>')
                L.plano(s["nombre"], lx + 24, yc + 51, "sans", 500, FX_NUM, TXT_EJE)
                lx += 24 + ancho(s["nombre"], "sans", 500, FX_NUM) + 34
    valores = g.get("valores_visibles", n * ns <= 10 and not g.get("error"))
    err = g.get("error")
    for i in range(n):
        for k, (s, col) in enumerate(zip(series, cols)):
            v = s["valores"][i]
            ti = t0 + 0.3 + 0.06 * i + 0.1 * k
            q = prog(L.t, ti, 0.7, SUAVE)
            L._marca(ti + 0.7)
            x = px0 + banda * i + (banda - grueso_total) / 2 + k * (gb + sep)
            color = col
            if ns == 1 and g.get("resaltar") is not None:
                color = DATO if cats[i] == g["resaltar"] else DATO_TENUE
            _barra_v(L, x, y0, (y0 - Y(v)) * q, gb, color)
            if valores:
                with L.entra(ti + 0.55, 0.3, "fade"):
                    off = -10 if v >= 0 else 26
                    e = (s.get("error") or [0] * n)[i] if g.get("error") else 0
                    L.plano(_fmt(v, dec, unidad), x + gb / 2, Y(v + (e if v >= 0 else -e)) + off, "sans", 600, FX_NUM - 1, TXT_EJE, ancla="middle")
            if err and s.get("error"):
                e = s["error"][i]
                with L.entra(ti + 0.6, 0.3, "fade"):
                    xm = x + gb / 2
                    L.linea(round(xm, 1), round(Y(v + e), 1), round(xm, 1), round(Y(v - e), 1), ERROR, 2)
                    for yy in (Y(v + e), Y(v - e)):
                        L.linea(round(xm - 7, 1), round(yy, 1), round(xm + 7, 1), round(yy, 1), ERROR, 2)
    if g.get("anotacion"):
        with L.entra(L.fin_anim, 0.35, "fade"):
            _anotacion(L, g["anotacion"], px0, py0, pw, ph)


def g_puntos(L, g, caja, t0):
    series = g["series"]
    cols = _colores_series(series)
    # en dispersión lo secundario va tenue: el gris pesa demasiado con muchos puntos
    cols = [DATO_TENUE if c == DATO_GRIS else c for c in cols]
    xs = [p[0] for s in series for p in s["puntos"]]
    ys = [p[1] for s in series for p in s["puntos"]]
    ex, ey = g.get("eje_x") or {}, g.get("eje_y") or {}
    if g.get("referencia", {}).get("diagonal"):
        lo_c = min(min(xs), min(ys), ex.get("min", 1e9), ey.get("min", 1e9))
        hi_c = max(max(xs), max(ys))
        ex = {**{"min": lo_c, "max": hi_c}, **ex}
        ey = {**{"min": lo_c, "max": hi_c}, **ey}
    xlo, xhi, xp = _escala(xs, ex)
    ylo, yhi, yp = _escala(ys, ey)
    yt = _ticks(ylo, yhi, yp)
    unidad, dec = g.get("unidad", ""), g.get("decimales")
    ancho_y = max(ancho(_fmt(v, dec), "sans", 400, FX_NUM) for v in yt)
    ancho_et = max(ancho(s["nombre"], "sans", 600, FX_SERIE) for s in series) + 10
    px0, py0, pw, ph = _area_trazado(g, caja, 0, ancho_y)
    X = lambda v: px0 + pw * (v - xlo) / (xhi - xlo)
    Y = lambda v: py0 + ph * (1 - (v - ylo) / (yhi - ylo))
    with L.entra(t0, 0.4, "fade"):
        _eje_y(L, yt, ylo, yhi, px0, py0, ph, px0, px0 + pw, "", dec, titulo=ey.get("titulo"), x_tit=caja[0] + 40)
        L.linea(px0, py0 - 6, px0, py0 + ph, EJE, 2)
        L.linea(px0, py0 + ph, px0 + pw, py0 + ph, EJE, 2)
        for v in _ticks(xlo, xhi, xp):
            L.linea(round(X(v), 1), py0 + ph, round(X(v), 1), py0 + ph + 8, EJE, 2)
            L.plano(_fmt(v, dec), X(v), py0 + ph + 38, "sans", 400, FX_NUM, TXT_EJE, ancla="middle")
        if ex.get("titulo"):
            L.plano(ex["titulo"], px0 + pw / 2, py0 + ph + 82, "sans", 500, FX_TIT, TXT_EJE, ancla="middle")
    ref = g.get("referencia") or {}
    if ref.get("diagonal"):
        a, b = max(xlo, ylo), min(xhi, yhi)
        with L.entra(t0 + 0.3, 0.6, "dibuja"):
            L.capas.append(f'<line x1="{X(a):.1f}" y1="{Y(a):.1f}" x2="{X(b):.1f}" y2="{Y(b):.1f}" stroke="{ERROR}" '
                           f'stroke-width="2" stroke-dasharray="3 6" stroke-linecap="round"/>')
        if ref.get("rotulo"):
            ang = math.degrees(math.atan2(Y(b) - Y(a), X(b) - X(a)))
            fr = float(ref.get("posicion", 0.16))
            xr, yr = X(a + (b - a) * fr) + 16, Y(a + (b - a) * fr) + 22
            with L.entra(t0 + 0.8, 0.4, "fade"):
                L.capas.append(f'<text x="{xr:.1f}" y="{yr:.1f}" font-family="{NOMBRES["sans-it"]}" font-style="italic" '
                               f'font-size="{FX_BANDA}" fill="{TXT_EJE}" text-anchor="middle" '
                               f'transform="rotate({ang:.1f} {xr:.1f} {yr:.1f})">{ref["rotulo"]}</text>')
    t = t0 + 0.45
    orden = sorted(range(len(series)), key=lambda k: 1 if cols[k] == DATO else 0)
    for j, k in enumerate(orden):
        s, col = series[k], cols[k]
        pts = s["puntos"]
        dt = min(0.05, 0.9 / max(1, len(pts)))
        for i, (vx, vy) in enumerate(pts):
            ti = t + j * 0.5 + i * dt
            q = prog(L.t, ti, 0.3)
            L._marca(ti + 0.3)
            if q <= 0:
                continue
            r = 6 * (0.6 + 0.4 * q) if q < 1 else 6
            op = f' fill-opacity="{q:.3f}"' if q < 1 else ""
            L.capas.append(f'<circle cx="{X(vx):.1f}" cy="{Y(vy):.1f}" r="{r:.2f}" fill="{col}"{op}/>')
        tf = t + j * 0.5 + len(pts) * dt + 0.1
        if s.get("tendencia") and len(pts) > 1:
            mx = sum(p[0] for p in pts) / len(pts)
            my = sum(p[1] for p in pts) / len(pts)
            sxx = sum((p[0] - mx) ** 2 for p in pts) or 1
            b1 = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx
            x1, x2 = min(p[0] for p in pts), max(p[0] for p in pts)
            with L.entra(tf, 0.6, "dibuja"):
                L.capas.append(f'<line x1="{X(x1):.1f}" y1="{Y(my + b1 * (x1 - mx)):.1f}" x2="{X(x2):.1f}" '
                               f'y2="{Y(my + b1 * (x2 - mx)):.1f}" stroke="{col}" stroke-width="2.5" '
                               f'stroke-dasharray="8 6"/>')
        if s.get("rotulo_en"):
            vx, vy = s["rotulo_en"]
            with L.entra(tf + 0.3, 0.35, "fade"):
                L.plano(s["nombre"], X(vx), Y(vy), "sans", 600, FX_SERIE, DATO if col == DATO else TXT_EJE, ancla="middle")
    if g.get("anotacion"):
        with L.entra(L.fin_anim, 0.35, "fade"):
            _anotacion(L, g["anotacion"], px0, py0, pw, ph)


GRAFICAS = {"lineas": g_lineas, "barras_h": g_barras_h, "barras_v": g_barras_v, "puntos": g_puntos}


def l_grafica(L, lam, ctx):
    """Figura de datos con el sistema de 2026: marco (el fondo de la lámina), titular corto en
    sans negrita, tarjeta marfil con la gráfica y pie de figura («FIGURA 1» en mono, el hallazgo
    en una frase en sans negrita, método y fuente en gris). Con movimiento: ejes en 0.3 s, las
    líneas se dibujan de izquierda a derecha, las barras crecen desde el eje, los puntos
    aparecen y la anotación entra al final."""
    g = lam["grafica"]
    forma = g.get("forma", "lineas")
    if forma not in GRAFICAS:
        raise SystemExit(f"grafica: forma «{forma}» desconocida ({', '.join(FORMAS)}).")
    caja, t0, pie = marco_figura(L, lam, ctx)
    GRAFICAS[forma](L, {**g, "forma": forma}, caja, t0)
    pie(L.fin_anim - 0.2)


# ---------------------------------------------------------------- hallazgos

def _encabezado(L, ctx, lam, px_max=64, px_min=48):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    y = _logo_arriba(L, ctx)
    y = (y + 40) if y else m * 1.1
    with L.palabras(0.15):
        yb, px = _titulo(L, ctx, lam["titulo"], y, ancla="start", max_lineas=3, px_max=px_max, px_min=px_min)
    return yb, L.ultimo


def _ranking(L, items, x, y, w, h, t0, todas_iguales=False, unidad="", dec=None):
    """Ranking en barras: la etiqueta encima de su barra, el valor al final, sin eje. La primera
    barra en naranja de datos y las demás en gris (o todas iguales)."""
    n = len(items)
    vmax = max(it["valor"] for it in items)
    fila = h / n
    grueso = min(34, fila * 0.32)
    ancho_val = max(ancho(_fmt(it["valor"], dec, unidad), "sans", 600, 26) for it in items) + 18
    for k, it in enumerate(items):
        yy = y + fila * k
        ti = t0 + 0.12 * k
        with L.entra(ti, 0.4, "sube", dy=10):
            L.plano(it.get("titulo") or it.get("nombre"), x, yy + 30, "sans", 600, 26, TINTA)
            if it.get("texto"):
                L.plano(it["texto"], x + ancho(it.get("titulo") or it.get("nombre"), "sans", 600, 26) + 14, yy + 30,
                        "sans", 400, 22, MUTED)
        q = prog(L.t, ti + 0.15, 0.7, SUAVE)
        L._marca(ti + 0.85)
        color = DATO if (todas_iguales or k == 0) else "#b4b0a6"
        largo = (w - ancho_val) * it["valor"] / vmax
        _barra_h(L, x, yy + 48, largo * q, grueso, color)
        with L.entra(ti + 0.7, 0.3, "fade"):
            L.plano(_fmt(it["valor"], dec, unidad), x + largo + 12, yy + 48 + grueso / 2 + 9, "sans", 600, 26, TINTA)


def l_hallazgos(L, lam, ctx):
    """Varios resultados sin «1. 2. 3.». Estilos: indice (01 02 03 en mono gris con filetes,
    como los índices de anthropic.com), entradilla (negrita de entrada + una frase, en uno o dos
    grupos que contrastan) y ranking (barras con la etiqueta encima). Con movimiento: las filas
    entran una por una y cada filete se dibuja antes de su texto."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    estilo = lam.get("estilo", "indice")
    yb, t1 = _encabezado(L, ctx, lam)
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 28, w - 2 * m)
        with L.entra(t1 - 0.2, 0.5, "sube"):
            yb = L.rico(ls, m, yb + 34, "sans", 28, MUTED, 1.35, tracking=0) + 10
        t1 = L.ultimo
    fin = h - m * (1.25 if lam.get("fuente") else 0.9)
    if ctx.get("life"):
        fin = min(fin, h - m * 0.85 - 32 - 40)
    y0 = yb + 70
    if estilo == "indice":
        items = lam["items"][:5]
        con_cifra = any(it.get("cifra") for it in items)
        x_txt = m + 92
        ancho_txt = (w - m - x_txt) - (230 if con_cifra else 0)

        def medir(pt, px_):
            bl = []
            for it in items:
                tl = _lineas_planas(it["titulo"], "sans", 600, pt, ancho_txt, 2)
                xl = _lineas_planas(it.get("texto", ""), "serif", 400, px_, ancho_txt, 3) if it.get("texto") else []
                bl.append((tl, xl, pt * 1.2 * len(tl) + (px_ * 1.3 * len(xl) + 14 if xl else 0)))
            return bl
        # con 2 a 4 ítems el índice se veía chico y dejaba media lámina vacía (ronda 7): la letra
        # crece hasta 44/36 px mientras cada fila conserve al menos 52 px de aire arriba y abajo
        pt, px_x = 34, 28
        bloques = medir(pt, px_x)
        for pt_c, px_c in ((44, 36), (42, 34), (40, 33), (38, 31), (36, 30)):
            bl = medir(pt_c, px_c)
            if sum(b[2] for b in bl) + 2 * 52 * len(items) <= fin - y0:
                pt, px_x, bloques = pt_c, px_c, bl
                break
        contenido = sum(b[2] for b in bloques)
        hueco = (fin - y0 - contenido) / max(1, len(items))
        pad = max(26, min(80, hueco / 2))
        y = y0 + max(0, (fin - y0 - contenido - 2 * pad * len(items)) * 0.35)
        for k, (it, (tl, xl, alto)) in enumerate(zip(items, bloques)):
            ti = t1 - 0.1 + 0.16 * k
            with L.entra(ti, 0.4, "dibuja"):
                L.linea(m, round(y, 1), w - m, round(y, 1), LINEA, 1.5)
            with L.entra(ti + 0.18, 0.4, "sube", dy=14):
                yy = y + pad + pt * 0.85
                L.plano(f"{k + 1:02d}", m, yy, "mono", 400, round(pt * 0.82), MUTED)
                yb2 = _txt(L, tl, x_txt, yy, "sans", 600, pt, TINTA, 1.2, tracking=-0.4)
                if xl:
                    _txt(L, xl, x_txt, yb2 + 14 + px_x * 1.1, "serif", 400, px_x, MUTED, 1.3, tracking=-0.2)
                if it.get("cifra"):
                    L.plano(it["cifra"], w - m, yy + 18, "serif", 400, 60, TINTA, ancla="end", tracking=-1)
            y += alto + 2 * pad
        with L.entra(t1 - 0.1 + 0.16 * len(items), 0.4, "dibuja"):
            L.linea(m, round(y, 1), w - m, round(y, 1), LINEA, 1.5)
    elif estilo == "entradilla":
        grupos = lam.get("grupos") or [{"nombre": None, "items": lam["items"]}]
        # sin grupos caben 4 párrafos; con grupos, 2 grupos de hasta 3
        tope = 4 if len(grupos) == 1 and not grupos[0].get("nombre") else 3
        if len(grupos) > 2 or any(len(gr["items"]) > tope for gr in grupos):
            raise SystemExit("hallazgos entradilla: máximo 4 párrafos sin grupos, o 2 grupos de 3.")
        n_par = sum(len(gr["items"]) for gr in grupos)
        nombres = sum(1 for gr in grupos if gr.get("nombre"))
        # 46 px como tope: con 3 párrafos cortos a 40 px quedaba media lámina vacía (ronda 7)
        for px in range(46, 29, -2):
            prep = []
            for gr in grupos:
                par = []
                for it in gr["items"]:
                    lead = it["titulo"].rstrip(".") + "."
                    toks = [(p, "sans", 600) for p in lead.split()] + [(p, "serif", 400) for p in it.get("texto", "").split()]
                    par.append(_mixto(toks, w - 2 * m, px))
                prep.append(par)
            contenido = sum(len(ls) * px * 1.32 for par in prep for ls in par) + 78 * nombres
            if contenido + 40 * (n_par + len(grupos)) <= fin - y0:
                break
        huecos = (n_par - 1) + 1.4 * (len(grupos) - 1)
        gap = max(30, min(72, (fin - y0 - contenido) / max(1, huecos + 1.2)))
        total = contenido + gap * huecos
        y = y0 + max(0, (fin - y0 - total) * 0.42)
        k = 0
        for j, (gr, par) in enumerate(zip(grupos, prep)):
            if j:
                y += gap * 1.4
            if gr.get("nombre"):
                tg = t1 - 0.1 + 0.15 * k
                with L.entra(tg, 0.4, "dibuja"):
                    L.linea(m, round(y, 1), m + 48, round(y, 1), DATO if j == 0 else DATO_GRIS, 3)
                with L.entra(tg + 0.1, 0.4, "fade"):
                    L.plano(gr["nombre"], m, y + 44, "sans", 600, 24, MUTED)
                y += 78
            for q, ls in enumerate(par):
                if q:
                    y += gap
                with L.entra(t1 + 0.15 * k, 0.45, "sube", dy=14):
                    yb2 = _pinta_mixto(L, ls, m, y + px * 0.85, px, TINTA, 1.32)
                y = yb2 + px * 0.47
                k += 1
    elif estilo == "ranking":
        items = lam["items"]
        if not all("valor" in it for it in items):
            raise SystemExit("hallazgos ranking: cada ítem necesita «valor».")
        if lam.get("ordenar", True):
            items = sorted(items, key=lambda it: -it["valor"])
        alto = min(fin - y0, 175 * len(items))
        _ranking(L, items[:8], m, y0 + max(0, (fin - y0 - alto) * 0.4), w - 2 * m, alto, t1 - 0.1,
                 lam.get("todas_iguales", False), lam.get("unidad", ""), lam.get("decimales"))
    else:
        raise SystemExit(f"hallazgos: estilo «{estilo}» desconocido (indice, entradilla, ranking).")
    if lam.get("fuente"):
        with L.entra(L.fin_anim - 0.1, 0.4, "fade"):
            ls = _lineas_planas(lam["fuente"], "mono", 400, 17, w - 2 * m - (240 if ctx.get("life") else 0), 2)
            _txt(L, ls, m, h - m * 0.85 - 17 * 1.4 * (len(ls) - 1), "mono", 400, 17, MUTED, 1.4)


# ---------------------------------------------------------------- collage de ciencia (archivo + retícula)

_COLLAGE = {}


def _duotono(ruta, W, H, oscuro=(38, 36, 32), claro=(226, 220, 205), grano=9, semilla=7, foco="xMidYMid"):
    """Foto en dos tonos de archivo (tinta y papel), con grano fijo: JPEG en base64."""
    import numpy as np
    from PIL import Image, ImageOps
    clave = (ruta, W, H, oscuro, claro, grano, foco)
    if clave in _COLLAGE:
        return _COLLAGE[clave]
    ruta = medios.ruta_abs(ruta)
    im = medios.poster(ruta) if medios.es_video(ruta) else Image.open(ruta)
    im = ImageOps.grayscale(im.convert("RGB"))
    iw, ih = im.size
    k = max(W / iw, H / ih)
    ax = {"xMin": 0, "xMid": 0.5, "xMax": 1}[foco[:4]]
    ay = {"YMin": 0, "YMid": 0.5, "YMax": 1}[foco[4:8]]
    cw, ch = W / k, H / k
    cw, ch = min(cw, iw), min(ch, ih)  # sin esto, un redondeo da -1e-13 y PIL se cae
    x0, y0 = max(0.0, (iw - cw) * ax), max(0.0, (ih - ch) * ay)
    im = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    im = ImageOps.autocontrast(im, cutoff=1)
    a = np.asarray(im).astype(float) / 255
    rng = np.random.default_rng(semilla)
    a = np.clip(a + rng.normal(0, grano / 255, a.shape), 0, 1)
    o, c = np.array(oscuro, float), np.array(claro, float)
    rgb = (o[None, None] + (c - o)[None, None] * a[..., None]).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgb, "RGB").save(buf, "JPEG", quality=88)
    _COLLAGE[clave] = base64.b64encode(buf.getvalue()).decode()
    return _COLLAGE[clave]


def _pulso(L, cx, cy, r, color, tp):
    """El elemento resaltado aparece al final con un anillo que se abre una vez."""
    anillo = prog(L.t, tp + 0.4, 0.8)
    if 0 < anillo < 1:
        L.capas.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 26 * anillo:.1f}" fill="none" '
                       f'stroke="{color}" stroke-width="2" stroke-opacity="{0.7 * (1 - anillo):.3f}"/>')


def _m_puntos(L, caja, cfg, res, col_r, t0, cid):
    """Retícula de puntos con UN punto corrido de su lugar; su lugar queda como un anillo vacío
    (antes era un punto casi negro que en el panel tinta se leía como mancha)."""
    x, y, w, h = caja
    paso = float(cfg.get("paso", 62))
    cols = int((w - paso * 0.6) // paso)
    filas = int((h - paso * 0.6) // paso)
    gx = x + (w - (cols - 1) * paso) / 2
    gy = y + (h - (filas - 1) * paso) / 2
    rf = min(filas - 1, int(res.get("fila", filas // 2 + 1)))
    rc = min(cols - 1, int(res.get("col", cols // 3)))
    with L.entra(t0 + 0.4, 0.6, "fade"):
        for i in range(filas):
            for j in range(cols):
                if (i, j) != (rf, rc):
                    L.capas.append(f'<circle cx="{gx + j * paso:.1f}" cy="{gy + i * paso:.1f}" r="5.5" fill="{RETICULA}"/>')
    cx, cy = gx + rc * paso, gy + rf * paso
    tp = t0 + 1.0
    q = prog(L.t, tp, 0.5)
    L._marca(tp + 1.2)
    if q > 0:
        L.capas.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="none" stroke="{RETICULA}" '
                       f'stroke-width="1.6" stroke-opacity="{0.75 * q:.3f}"/>')
        dx, dy = 19 * q, 13 * q
        op = f' fill-opacity="{q:.3f}"' if q < 1 else ""
        L.capas.append(f'<circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="7.5" fill="{col_r}"{op}/>')
        _pulso(L, cx + dx, cy + dy, 7.5, col_r, tp)


def _m_digitos(L, caja, cfg, res, col_r, t0, cid):
    """Retícula de dígitos en mono con UNA columna resaltada (portada de Natural Language
    Autoencoders, may 2026). Sirve para tokens, contexto, datos."""
    import random
    x, y, w, h = caja
    rng = random.Random(int(cfg.get("semilla", 5)))
    px = 26
    paso_x, paso_y = 44, 46
    cols = int((w - 40) // paso_x)
    filas = int((h - 40) // paso_y)
    gx = x + (w - (cols - 1) * paso_x) / 2
    gy = y + (h - (filas - 1) * paso_y) / 2 + px * 0.35
    rc = min(cols - 1, int(res.get("col", cols * 2 // 3)))
    amarillo = AMARILLO if res.get("color", "amarillo") == "amarillo" else col_r
    dig = [[str(rng.randint(0, 9)) for _ in range(cols)] for _ in range(filas)]
    tp = t0 + 1.0
    q = prog(L.t, tp, 0.5)
    L._marca(tp + 1.2)
    xr = gx + rc * paso_x
    if q > 0:
        alto = (filas - 1) * paso_y + 40
        y_top = gy - px * 0.35 - 20
        op = f' fill-opacity="{q:.3f}"' if q < 1 else ""
        L.capas.append(f'<g clip-path="url(#{cid})"><rect x="{xr - 19:.1f}" y="{y_top + alto * (1 - q):.1f}" width="38" '
                       f'height="{alto * q:.1f}" rx="4" fill="{amarillo}"{op}/></g>')
    with L.entra(t0 + 0.4, 0.6, "fade"):
        for i in range(filas):
            for j in range(cols):
                resaltado = j == rc and q > 0.5
                color = "#1e1d1a" if resaltado else RETICULA
                L.plano(dig[i][j], gx + j * paso_x, gy + i * paso_y, "mono", 400, px, color, ancla="middle",
                        opacidad=1 if resaltado else 0.8)


def _m_cuadricula(L, caja, cfg, res, col_r, t0, cid):
    """Papel cuadriculado con una fila de puntos negros; UNO va dentro de un cuadro amarillo
    (tarjeta de «Piloting a speed limit on AI self-improvement», dic 2026). Sirve para etapas,
    pasos, una secuencia."""
    x, y, w, h = caja
    c = 31
    lineas = []
    k = 1
    while x + k * c < x + w:
        lineas.append(f"M{x + k * c:.1f} {y:.1f} V{y + h:.1f}")
        k += 1
    k = 1
    while y + k * c < y + h:
        lineas.append(f"M{x:.1f} {y + k * c:.1f} H{x + w:.1f}")
        k += 1
    with L.entra(t0 + 0.3, 0.6, "fade"):
        L.capas.append(f'<g clip-path="url(#{cid})"><path d="{" ".join(lineas)}" stroke="{CUADRO}" stroke-width="1.2" fill="none"/></g>')
    n = int(cfg.get("puntos", 5))
    paso = c * (3 if n <= 4 else 2)
    radio = 13 if n <= 4 else 10
    gx = x + round((w - (n - 1) * paso) / 2 / c) * c
    gy = y + round(h * float(res.get("altura", 0.55)) / c) * c
    rc = min(n - 1, int(res.get("col", 0)))
    amarillo = AMARILLO if res.get("color", "amarillo") == "amarillo" else col_r
    tp = t0 + 1.0
    q = prog(L.t, tp, 0.45)
    L._marca(tp + 1.2)
    cx = gx + rc * paso
    if q > 0:
        lado = (c * 2 if n <= 4 else c * 1.6) * (0.6 + 0.4 * q)
        op = f' fill-opacity="{q:.3f}"' if q < 1 else ""
        L.capas.append(f'<rect x="{cx - lado / 2:.1f}" y="{gy - lado / 2:.1f}" width="{lado:.1f}" height="{lado:.1f}" '
                       f'fill="{amarillo}"{op}/>')
    for j in range(n):
        with L.entra(t0 + 0.5 + 0.12 * j, 0.3, "escala", centro=(gx + j * paso, gy)):
            L.capas.append(f'<circle cx="{gx + j * paso:.1f}" cy="{gy:.1f}" r="{radio}" fill="#1e1d1a"/>')


def _m_red(L, caja, cfg, res, col_r, t0, cid):
    """Red de nodos en columnas con enlaces tenues y UN camino resaltado de izquierda a derecha
    (como un circuito trazado dentro del modelo). Sirve para interpretabilidad, atención."""
    import random
    x, y, w, h = caja
    rng = random.Random(int(cfg.get("semilla", 3)))
    n_col = int(cfg.get("columnas", 4))
    n_fil = int(cfg.get("filas", 6))
    mx, my = w * 0.16, h * 0.12
    xs = [x + mx + (w - 2 * mx) * j / (n_col - 1) for j in range(n_col)]
    ys = [y + my + (h - 2 * my) * i / (n_fil - 1) for i in range(n_fil)]
    camino = res.get("camino") or [rng.randrange(n_fil) for _ in range(n_col)]
    camino = [min(n_fil - 1, int(v)) for v in camino][:n_col]
    enlaces = []
    for j in range(n_col - 1):
        for i in range(n_fil):
            for k in range(n_fil):
                if abs(i - k) <= 2 and rng.random() < 0.42:
                    enlaces.append((j, i, k))
    with L.entra(t0 + 0.35, 0.7, "fade"):
        d = " ".join(f"M{xs[j]:.1f} {ys[i]:.1f} L{xs[j + 1]:.1f} {ys[k]:.1f}" for j, i, k in enlaces)
        L.capas.append(f'<path d="{d}" stroke="{RETICULA}" stroke-width="1.2" stroke-opacity="0.45" fill="none"/>')
        for j in range(n_col):
            for i in range(n_fil):
                L.capas.append(f'<circle cx="{xs[j]:.1f}" cy="{ys[i]:.1f}" r="8" fill="{RETICULA}"/>')
    tp = t0 + 1.0
    L._marca(tp + 1.4)
    for j in range(n_col - 1):
        with L.entra(tp + 0.18 * j, 0.3, "dibuja"):
            L.camino(f"M{xs[j]:.1f} {ys[camino[j]]:.1f} L{xs[j + 1]:.1f} {ys[camino[j + 1]]:.1f}", col_r, 3.5)
    for j in range(n_col):
        q = prog(L.t, tp + 0.18 * j - 0.05, 0.25)
        if q > 0:
            r = 9 if j < n_col - 1 else 11
            op = f' fill-opacity="{q:.3f}"' if q < 1 else ""
            L.capas.append(f'<circle cx="{xs[j]:.1f}" cy="{ys[camino[j]]:.1f}" r="{r}" fill="{col_r}"{op}/>')
    _pulso(L, xs[-1], ys[camino[-1]], 11, col_r, tp + 0.18 * (n_col - 1))


MOTIVOS = {"puntos": _m_puntos, "digitos": _m_digitos, "cuadricula": _m_cuadricula, "red": _m_red}


def collage_ciencia(L, cfg, x, y, w, h, t0, rx=16):
    """Díptico de archivo: a la izquierda una foto en dos tonos con grano (placa, grabado), a la
    derecha un panel de color plano con retícula de puntos y UN punto distinto, corrido de su
    lugar. `motivo` cambia lo que va en el panel: `puntos` (retícula, por defecto), `digitos`
    (dígitos mono con una columna amarilla), `cuadricula` (papel cuadriculado con una fila de
    puntos y uno en un cuadro amarillo; panel `papel`) o `red` (nodos en columnas con un camino
    resaltado). Con movimiento: los paneles se revelan con un barrido y el resalte llega al final."""
    cid = L._id("cc")
    L.defs.append(f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}"/></clipPath>')
    proporcion = float(cfg.get("division", 0.5))
    w1 = round(w * proporcion)
    por_defecto = "papel" if cfg.get("motivo") == "cuadricula" else "noche"
    color = PANEL.get(cfg.get("panel", por_defecto), cfg.get("panel", PANEL[por_defecto]))
    with L.entra(t0, 0.7, "barre", caja=(x, y, w, h)):
        L.capas.append(f'<g clip-path="url(#{cid})">')
        if cfg.get("foto"):
            papel = 34
            L.rect(x, y, w1, h, "#d9d3c4")
            b64 = _duotono(cfg["foto"], int(w1 - papel), int(h - papel), foco=cfg.get("foco", "xMidYMid"))
            L.capas.append(f'<image x="{x + papel:.1f}" y="{y + papel:.1f}" width="{int(w1 - papel)}" '
                           f'height="{int(h - papel)}" href="data:image/jpeg;base64,{b64}"/>')
        else:
            L.rect(x, y, w1, h, "#d9d3c4")
        L.rect(x + w1, y, w - w1, h, color)
        L.capas.append("</g>")
    motivo = cfg.get("motivo", "puntos")
    caja_p = (x + w1, y, w - w1, h)
    res = cfg.get("resalte") or {}
    col_r = AMARILLO if res.get("color") == "amarillo" else DATO
    if motivo not in MOTIVOS:
        raise SystemExit(f"collage: motivo «{motivo}» desconocido ({', '.join(MOTIVOS)}).")
    MOTIVOS[motivo](L, caja_p, cfg, res, col_r, t0, cid)
    return y + h


# ---------------------------------------------------------------- título partido y paper

def _titulo_partido(L, lam, ctx, y, ancho_max, px_max=64, px_min=44, t=0.15):
    """Primera línea en sans negrita y la segunda en serif regular, centradas, mismo tamaño.
    Devuelve (base de la última línea, px)."""
    w = ctx["w"]
    a, b = lam["titulo"].replace("**", ""), (lam.get("subtitulo") or "").replace("**", "")
    for px in range(px_max, px_min - 1, -2):
        la = envolver_rico(a, "sans", px, ancho_max, 600, 600)
        lb = envolver_rico(b, "serif", px, ancho_max) if b else []
        if len(la) <= 2 and len(lb) <= 2:
            break
    # sin palabra sola en un renglón («estudio:», «Claude»): si una parte se parte en dos, se
    # prueba un punto menos para que quepa en uno y, si no, se emparejan los renglones
    for px2 in (px - 2, px - 4):
        la2 = envolver_rico(a, "sans", px2, ancho_max, 600, 600)
        lb2 = envolver_rico(b, "serif", px2, ancho_max) if b else []
        if px2 >= px_min and len(la2) + len(lb2) < len(la) + len(lb):
            px, la, lb = px2, la2, lb2
            break
    if len(la) > 1:
        la = balancear(a, "sans", px, ancho_max, 600)
    if len(lb) > 1:
        lb = balancear(b, "serif", px, ancho_max)
    lh = 1.12
    with L.palabras(t, por=0.08):
        yb = _txt(L, la, w / 2, y + px * 0.86, "sans", 600, px, TINTA, lh, ancla="middle", tracking=-1.2)
    if lb:
        with L.palabras(L.ultimo - 0.15, por=0.08):
            yb = L.rico(lb, w / 2, yb + px * lh, "serif", px, TINTA, lh, ancla="middle", tracking=-1.0)
    return yb + px * 0.3, px


def l_titulo_partido(L, lam, ctx):
    """Portada de ciencia: titular partido (sans negrita + serif), botón opcional y un collage de
    archivo con un solo elemento resaltado (foto en dos tonos con grano + panel con retícula)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    y = _logo_arriba(L, ctx)
    y = (y + 70) if y else m * 1.5
    yb, px = _titulo_partido(L, lam, ctx, y, w - 2 * m, 68, 46)
    t1 = L.ultimo
    y = yb + 40
    if lam.get("bajada"):
        ls = _lineas_planas(lam["bajada"], "sans", 400, 28, w - 2.6 * m, 2)
        with L.entra(t1 - 0.15, 0.45, "sube"):
            yb2 = _txt(L, ls, w / 2, y + 22, "sans", 400, 28, MUTED, 1.3, ancla="middle")
        y = yb2 + 40
    if lam.get("boton"):
        with L.entra(t1, 0.35, "escala", centro=(w / 2, y + 30)):
            _pildora_boton(L, lam["boton"], w / 2, y, 26, 60)
        y += 60 + 48
    abajo = h - m * 1.05 - (0 if ctx.get("life") else 70)
    if ctx.get("life"):
        abajo = h - m * 0.85 - 32 - 36
    collage_ciencia(L, lam.get("collage") or {}, m, y, w - 2 * m, abajo - y, t1 + 0.1)
    if lam.get("logo", True) and not ctx.get("life"):
        with L.fijo():
            L.logo("claudetec.svg", m, h - m * 0.6 - 29, 190)
    if lam.get("pie"):
        with L.entra(L.fin_anim - 0.1, 0.4, "fade"):
            L.plano(lam["pie"], w - m, h - m * 0.6, "sans", 500, 22, MUTED, ancla="end")


def l_paper(L, lam, ctx):
    """Tarjeta de cita de un paper o reporte (cabeceras de anthropic.com/research): título
    partido centrado, botón «Leer el estudio», miniatura opcional (imagen o collage) y ficha
    Publicado / Equipo / Temas con filetes. `resumen`: entradilla serif itálica con filete."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    y = _logo_arriba(L, ctx)
    y = (y + 60) if y else m * 1.2
    yb, px = _titulo_partido(L, lam, ctx, y, w - 2 * m, 64, 44)
    t1 = L.ultimo
    y = yb + 30
    if lam.get("autores"):
        with L.entra(t1 - 0.15, 0.4, "fade"):
            L.plano(lam["autores"], w / 2, y + 26, "serif-it", 400, 26, MUTED, ancla="middle")
        y += 50
    if lam.get("boton"):
        with L.entra(t1, 0.35, "escala", centro=(w / 2, y + 30)):
            _pildora_boton(L, lam["boton"], w / 2, y + 6, 26, 60)
        y += 66 + 44
    filas = []
    if lam.get("fecha"):
        filas.append(("Publicado", [lam["fecha"]]))
    if lam.get("equipo"):
        filas.append(("Equipo", [lam["equipo"]]))
    if lam.get("temas"):
        filas.append(("Temas", list(lam["temas"])[:3]))
    alto_ficha = sum(26 + 34 * len(v) + 16 for _, v in filas)
    rs = _lineas_planas(lam["resumen"], "serif-it", 400, 30, w - 2 * m - 40, 4) if lam.get("resumen") else []
    alto_res = (30 * 1.3 * len(rs) + 44) if rs else 0
    fin = h - m * (1.3 if (lam.get("enlace") or ctx.get("life")) else 0.9)
    img = lam.get("imagen") or lam.get("collage")
    t2 = t1 + 0.15
    if img:
        alto_img = max(260, min(520, fin - y - alto_ficha - alto_res - 40))
        if lam.get("imagen"):
            with L.entra(t2, 0.6, "barre", caja=(m, y, w - 2 * m, alto_img)):
                L.foto_bloque(lam["imagen"], m, y, w - 2 * m, alto_img, rx=16, foco=lam.get("foco", "xMidYMid"),
                              inicio=LM._ini(lam), acercar=0.02)
        else:
            collage_ciencia(L, lam["collage"], m, y, w - 2 * m, alto_img, t2)
        y += alto_img + 40
    else:
        y += max(0, (fin - y - alto_ficha - alto_res) * 0.25)
    if rs:
        with L.entra(t2 + 0.3, 0.45, "sube"):
            L.linea(m, round(y, 1), m, round(y + 30 * 1.3 * len(rs) + 6, 1), LINEA, 3)
            _txt(L, rs, m + 34, y + 30, "serif-it", 400, 30, MUTED, 1.3, tracking=-0.3)
        y += alto_res
    for k, (et, vals) in enumerate(filas):
        ti = t2 + 0.45 + 0.12 * k
        with L.entra(ti, 0.4, "dibuja"):
            L.linea(m, round(y, 1), w - m, round(y, 1), LINEA, 1.5)
        with L.entra(ti + 0.1, 0.4, "fade"):
            L.plano(et, m, y + 26 + 24, "sans", 500, 24, TINTA)
            for j, v in enumerate(vals):
                L.plano(v, m + 230, y + 26 + 24 + 34 * j, "sans", 400, 24, MUTED)
        y += 26 + 34 * len(vals) + 16
    if filas:
        with L.entra(t2 + 0.45 + 0.12 * len(filas), 0.4, "dibuja"):
            L.linea(m, round(y, 1), w - m, round(y, 1), LINEA, 1.5)
    if lam.get("enlace"):
        with L.entra(L.fin_anim - 0.1, 0.4, "fade"):
            L.plano(lam["enlace"], m, h - m * 0.85, "mono", 400, 20, MUTED)
    if lam.get("logo", False) and not ctx.get("life"):
        with L.fijo():
            L.logo("claudetec.svg", w - m - 170, h - m * 0.85 - 25, 170)


# ---------------------------------------------------------------- cifra con contexto

_NUM = re.compile(r"^(\D*?)(\d+(?:[.,]\d+)?)(.*)$")


def _cuenta(cifra, q):
    """La cifra contando hacia arriba (q de 0 a 1), con el mismo formato."""
    mt = _NUM.match(cifra)
    if not mt or q >= 1:
        return cifra
    pre, num, suf = mt.groups()
    dec = len(num.split(".")[1]) if "." in num else 0
    v = float(num.replace(",", "")) * q
    return f"{pre}{v:.{dec}f}{suf}"


def l_cifra_contexto(L, lam, ctx):
    """Una cifra con su comparación y su fuente; la cifra nunca va sola. `antes` en serif gris,
    `despues` en serif tinta con un subrayado en naranja de datos (el único color), una frase de
    contexto y la fuente en mono. Con movimiento la cifra de `despues` cuenta hacia arriba y el
    subrayado se dibuja después."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    y = _logo_arriba(L, ctx)
    y = (y + 60) if y else m * 1.1
    t = 0.15
    if lam.get("titulo"):
        with L.palabras(0.15):
            y, _ = _titulo(L, ctx, lam["titulo"], y, ancla="start", max_lineas=2, px_max=56, px_min=44)
        t = L.ultimo
        y += 30
    antes, desp = lam.get("antes"), lam["despues"]
    # ronda 7: con «antes» la lámina quedaba con un tercio vacío abajo; todo sube un escalón
    px_f = 42 if antes else 46
    fl = _lineas_planas(lam.get("frase", ""), "serif", 400, px_f, w - 2 * m, 3) if lam.get("frase") else []
    px_d = 240 if antes else 250
    while ancho(desp["cifra"], "serif", 400, px_d) > w - 2 * m and px_d > 110:
        px_d -= 6
    px_a = min(150, px_d * 0.62)
    alto_a = px_a * 0.8 + 46 + 50 + 40 if antes else 0
    alto_d = px_d * 0.78 + 26 + 56 + 30
    alto_f = 70 + px_f * 1.25 * len(fl) if fl else 0
    fin = h - m * (1.5 if lam.get("fuente") else 1.0)
    y += max(30, (fin - y - alto_a - alto_d - alto_f) * 0.5)
    if antes:
        with L.entra(t, 0.45, "sube", dy=14):
            L.plano(antes["cifra"], m, y + px_a * 0.8, "serif", 400, round(px_a), DATO_GRIS, tracking=-2)
            L.plano(antes.get("etiqueta", ""), m, y + px_a * 0.8 + 46, "sans", 500, 28, MUTED)
        y += px_a * 0.8 + 46 + 50
        with L.entra(t + 0.35, 0.5, "dibuja"):
            L.linea(m, round(y, 1), w - m - 30, round(y, 1), LINEA, 1.5)
            L.camino(f"M{w - m - 44} {y - 12:.1f} L{w - m - 30} {y:.1f} L{w - m - 44} {y + 12:.1f}", LINEA, 1.8)
        y += 40
        t += 0.6
    q = prog(L.t, t, 0.9, SUAVE)
    L._marca(t + 0.9)
    with L.entra(t, 0.4, "fade"):
        L.plano(_cuenta(desp["cifra"], q), m, y + px_d * 0.78, "serif", 400, px_d, TINTA, tracking=-4)
    wc = ancho(desp["cifra"], "serif", 400, px_d)
    with L.entra(t + 0.9, 0.4, "dibuja"):
        L.camino(f"M{m + 4} {y + px_d * 0.78 + 26:.1f} L{m + wc - 4:.1f} {y + px_d * 0.78 + 24:.1f}", DATO, 8)
    y += px_d * 0.78 + 26 + 56
    with L.entra(t + 0.5, 0.45, "fade"):
        L.plano(desp.get("etiqueta", ""), m, y, "sans", 500, 30, TINTA)
    y += 30
    if fl:
        with L.entra(t + 1.1, 0.5, "sube"):
            _txt(L, fl, m, y + 70, "serif", 400, px_f, TINTA, 1.25, tracking=-0.5)
    if lam.get("fuente"):
        with L.entra(L.fin_anim - 0.1, 0.4, "fade"):
            ls = _lineas_planas(lam["fuente"], "mono", 400, 18, w - 2 * m - (240 if ctx.get("life") else 0), 2)
            _txt(L, ls, m, h - m * 0.85 - 18 * 1.4 * (len(ls) - 1), "mono", 400, 18, MUTED, 1.4)


# ---------------------------------------------------------------- diagramas

def _niveles(nodos, flechas):
    ids = [n["id"] for n in nodos]
    nivel = {i: 0 for i in ids}
    for _ in range(len(ids)):
        for a, b in flechas:
            if nivel[b] < nivel[a] + 1:
                nivel[b] = nivel[a] + 1
    for n in nodos:
        if "fila" in n:
            nivel[n["id"]] = int(n["fila"])
    return nivel


def _px_codigo(px, codigo=None, ancho_max=None):
    """Código del nodo a 20-24 px; se achica (hasta 15) si no cabe en el nodo."""
    c = max(20, min(24, round(px * 0.6)))
    while codigo and ancho_max and c > 15 and ancho(codigo, "mono", 400, c) > ancho_max:
        c -= 1
    return c


def l_diagrama(L, lam, ctx):
    """Flujo de 3 a 8 nodos de arriba abajo dentro del marco de figura. Estilos: regiones (grupos
    en regiones tintadas salvia, azul o rosa con su barra de color, nodos blancos con borde del
    color de su grupo, flechas en codo y un solo nodo final relleno en terracota, como el
    diagrama de Fermat) y apilado (cada nodo es una pila de 3 tarjetas y las flechas van en
    granate, como el grafo de atribución). Con movimiento: los nodos aparecen en el orden de las
    flechas, cada flecha se dibuja antes de su nodo y el final hace un pulso; en apilado las
    tres tarjetas de cada pila caen una sobre otra."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    estilo = lam.get("estilo", "regiones")
    if estilo not in ("regiones", "apilado"):
        raise SystemExit(f"diagrama: estilo «{estilo}» desconocido (regiones, apilado).")
    nodos = lam["nodos"]
    if not 2 <= len(nodos) <= 9:
        raise SystemExit("diagrama: de 3 a 8 nodos.")
    if sum(1 for n in nodos if n.get("final")) > 1:
        raise SystemExit("diagrama: un solo nodo «final».")
    flechas = [tuple(f) for f in lam.get("flechas", [])]
    caja, t0, pie = marco_figura(L, lam, ctx)
    xc, yc, wc, hc = caja
    grupos = {g["id"]: g for g in lam.get("grupos", [])}
    nivel = _niveles(nodos, flechas)
    n_niv = max(nivel.values()) + 1
    filas = [f for f in ([n for n in nodos if nivel[n["id"]] == k] for k in range(n_niv)) if f]
    for k, f in enumerate(filas):          # niveles sin huecos
        for n in f:
            nivel[n["id"]] = k
    n_niv = len(filas)
    if any(len(f) > 3 for f in filas):
        raise SystemExit("diagrama: máximo 3 nodos por fila (usa «fila» para repartirlos).")
    # orden dentro de la fila: por grupo (en el orden en que se declaran) y luego como vienen
    orden_g = {gid: k for k, gid in enumerate(grupos)}
    for f in filas:
        f.sort(key=lambda n: (orden_g.get(n.get("grupo"), 99), nodos.index(n)))
    # medidas de cada nodo
    pad_x = 40 if estilo == "regiones" else 60
    ancho_util = wc - 2 * pad_x
    def medir(px):
        med = {}
        for f in filas:
            k = len(f)
            nw = min(420, (ancho_util - 60 * (k - 1) - (56 if grupos else 0) * k) / k)
            for n in f:
                ls = _lineas_planas(n["texto"], "sans", 600 if estilo == "regiones" else 500, px,
                                    nw - (76 if lam.get("numerar") else 44), 3)
                # el código va a 20-24 px (antes 17, ilegible en el teléfono)
                alto = 36 + px * 1.18 * len(ls) + (_px_codigo(px) * 1.6 if n.get("codigo") else 0) + (px - 26) * 1.2
                med[n["id"]] = [nw, alto, ls]
        return med
    # con pocos nodos el texto crece (26 a 40 px) para que el flujo no quede chico en media
    # tarjeta vacía: se queda el mayor tamaño que deja al menos 120 px entre filas. En la ronda 8
    # un diagrama de 4 nodos a 32 px dejaba un tercio de la tarjeta vacío arriba y abajo.
    px, medidas = 26, medir(26)
    for cand in (40, 37, 34, 32, 30, 28):
        med = medir(cand)
        alto_f = sum(max(med[n["id"]][1] for n in f) for f in filas)
        if hc - 80 - alto_f - 130 * len(grupos) >= 120 * max(1, len(filas) - 1 + (1 if grupos else 0)):
            px, medidas = cand, med
            break
    # encabezados de región: el nombre y la bajada caben a la izquierda de la flecha que entra al
    # primer nodo del grupo (se achican o parten en renglones); esa fila deja aire arriba
    cabeceras, cab_fila = {}, {}
    if estilo == "regiones":
        for gid, g in grupos.items():
            miembros = [n for n in nodos if n.get("grupo") == gid]
            if not miembros:
                continue
            k0 = min(nivel[n["id"]] for n in miembros)
            primero = [n for n in filas[k0] if n.get("grupo") == gid][0]
            limite = max(110, medidas[primero["id"]][0] / 2 - 36)
            # el nombre de la región no baja de 22 px (antes llegaba a 18, ilegible en el
            # teléfono): si no cabe, se parte en dos renglones
            pxn = 26
            while pxn > 22 and ancho(g["nombre"], "sans", 600, pxn) > limite:
                pxn -= 1
            nombre = _lineas_planas(g["nombre"], "sans", 600, pxn, limite, 2)
            sub = _lineas_planas(g["sub"], "sans", 400, 22, limite, 3) if g.get("sub") else []
            alto_c = 22 + pxn * 1.15 * len(nombre) + 26 * len(sub) + 26
            cabeceras[gid] = (k0, pxn, sub, alto_c, nombre)
            cab_fila[k0] = max(cab_fila.get(k0, 0), alto_c)
    alto_filas = [max(medidas[n["id"]][1] for n in f) for f in filas]
    extra = sum(cab_fila.values())
    margen_v = 40
    libre = hc - 2 * margen_v - sum(alto_filas) - extra
    gap = max(56, libre / max(1, n_niv - 1 + (1 if grupos else 0)))
    gap = min(gap, 200)
    total = sum(alto_filas) + extra + gap * (n_niv - 1)
    y = yc + margen_v + max(0, (hc - 2 * margen_v - total) / 2)
    pos = {}
    for k, f in enumerate(filas):
        y += cab_fila.get(k, 0)
        anchos = [medidas[n["id"]][0] for n in f]
        sep = 60 + (56 if grupos else 0)
        tot = sum(anchos) + sep * (len(f) - 1)
        x = xc + (wc - tot) / 2
        for n, nw in zip(f, anchos):
            ah = medidas[n["id"]][1]
            pos[n["id"]] = (x, y + (alto_filas[k] - ah) / 2, nw, ah)
            x += nw + sep
        y += alto_filas[k] + gap
    # orden de aparición: por nivel
    orden = sorted(nodos, key=lambda n: (nivel[n["id"]], nodos.index(n)))
    t_nodo = {n["id"]: t0 + 0.35 + 0.42 * k for k, n in enumerate(orden)}
    # regiones
    if estilo == "regiones":
        for j, (gid, g) in enumerate(grupos.items()):
            miembros = [pos[n["id"]] for n in nodos if n.get("grupo") == gid]
            if not miembros:
                continue
            x1 = min(p[0] for p in miembros) - 28
            x2 = max(p[0] + p[2] for p in miembros) + 28
            k0, pxn, sub, _, nombre = cabeceras[gid]
            y1 = min(p[1] for p in miembros) - cab_fila[k0] + 6
            y2 = max(p[1] + p[3] for p in miembros) + 28
            color = g.get("color", "salvia")
            ti = min(t_nodo[n["id"]] for n in nodos if n.get("grupo") == gid) - 0.25
            with L.entra(ti, 0.5, "fade"):
                L.caja(x1, y1, x2 - x1, y2 - y1, fill=REGION.get(color, color), rx=16, sombra=None)
                alto_n = pxn * 1.15 * len(nombre)
                L.rect(x1 + 22, y1 + 20, 4, max(40, alto_n + 26 * len(sub) + 4), BORDE_REGION.get(color, EJE))
                _txt(L, nombre, x1 + 40, y1 + 18 + pxn * 0.85, "sans", 600, pxn, TINTA, 1.15)
                if sub:
                    _txt(L, sub, x1 + 40, y1 + 18 + alto_n + 24, "sans", 400, 22, MUTED, 1.2)
    # flechas (en codo); se dibujan justo antes del nodo destino
    col_f = FLECHA if estilo == "regiones" else GRANATE
    for a, b in flechas:
        xa, ya, wa, ha = pos[a]
        xb, yb, wb, hb = pos[b]
        tf = t_nodo[b] - 0.38
        with L.entra(tf, 0.42, "dibuja"):
            if abs(ya - yb) < 2:              # misma fila: flecha horizontal
                x1, x2 = (xa + wa, xb) if xb > xa else (xa, xb + wb)
                yy = ya + ha / 2
                L.camino(f"M{x1 + 4:.1f} {yy:.1f} L{x2 - 14:.1f} {yy:.1f}", col_f, 3)
                fin = (x2 - 4, yy, 0 if xb > xa else math.pi)
            else:
                x1, y1 = xa + wa / 2, ya + ha
                x2, y2 = xb + wb / 2, yb
                ym = y1 + (y2 - y1) / 2
                if abs(x1 - x2) < 2:
                    d = f"M{x1:.1f} {y1 + 2:.1f} L{x2:.1f} {y2 - 14:.1f}"
                else:
                    r = 10
                    sx = 1 if x2 > x1 else -1
                    d = (f"M{x1:.1f} {y1 + 2:.1f} L{x1:.1f} {ym - r:.1f} Q{x1:.1f} {ym:.1f} {x1 + sx * r:.1f} {ym:.1f} "
                         f"L{x2 - sx * r:.1f} {ym:.1f} Q{x2:.1f} {ym:.1f} {x2:.1f} {ym + r:.1f} L{x2:.1f} {y2 - 14:.1f}")
                L.camino(d, col_f, 3)
                fin = (x2, y2 - 3, math.pi / 2)
        with L.entra(tf + 0.36, 0.12, "fade"):
            _flecha_punta(L, fin[0], fin[1], fin[2], col_f, 13)
    # nodos
    for k, n in enumerate(nodos):
        x, y, nw, ah = pos[n["id"]]
        ls = medidas[n["id"]][2]
        ti = t_nodo[n["id"]]
        g = grupos.get(n.get("grupo"))
        borde = BORDE_REGION.get(g.get("color", "salvia"), EJE) if g else "#a9a59b"
        final = n.get("final")
        if estilo == "apilado":
            for c in (2, 1, 0):
                with L.entra(ti + (2 - c) * 0.07, 0.35, "sube", dy=-30, opaco=3):
                    L.caja(x + 5 * c, y + 5 * c, nw, ah, fill=NODO_FINAL if (final and c == 0) else PILA, rx=9,
                           sombra=None, stroke=PILA_BORDE, sw=1.6)
            col_t = BLANCO if final else TINTA
            with L.entra(ti + 0.2, 0.3, "fade"):
                cpx = _px_codigo(px, n.get("codigo"), nw - 28)
                ty = y + ah / 2 - (len(ls) - 1) * px * 1.18 / 2 + px * 0.36 - (cpx * 0.8 if n.get("codigo") else 0)
                _txt(L, ls, x + nw / 2, ty, "sans", 500, px, col_t, 1.18, ancla="middle")
                if n.get("codigo"):
                    L.plano(n["codigo"], x + nw / 2, y + ah - 22, "mono", 400, cpx, BLANCO if final else MUTED, ancla="middle")
            continue
        s = 1.0
        if final and L.t is not None:
            tp = ti + 0.4
            s = 1 + 0.04 * (prog(L.t, tp, 0.18) - prog(L.t, tp + 0.18, 0.3))
        with L.entra(ti, 0.35, "sube", dy=12, opaco=2.5):
            if abs(s - 1) > 1e-4:
                cx, cy = x + nw / 2, y + ah / 2
                L.capas.append(f'<g transform="translate({cx:.1f} {cy:.1f}) scale({s:.4f}) translate({-cx:.1f} {-cy:.1f})">')
            if final:
                L.caja(x, y, nw, ah, fill=NODO_FINAL, rx=10, sombra=None)
            else:
                L.caja(x, y, nw, ah, fill=BLANCO, rx=10, sombra=None, stroke=borde, sw=2)
            col_t = BLANCO if final else TINTA
            cpx = _px_codigo(px, n.get("codigo"), nw - 28)
            ty = y + ah / 2 - (len(ls) - 1) * px * 1.18 / 2 + px * 0.36 - (cpx * 0.8 if n.get("codigo") else 0)
            cx_t = x + nw / 2 + (14 if lam.get("numerar") else 0)
            _txt(L, ls, cx_t, ty, "sans", 600, px, col_t, 1.18, ancla="middle", tracking=-0.3)
            if n.get("codigo"):
                L.plano(n["codigo"], x + nw / 2, y + ah - 22, "mono", 400, cpx, "#fbeae5" if final else MUTED,
                        ancla="middle")
            if lam.get("numerar"):
                L.plano(f"{orden.index(n) + 1:02d}", x + 12, y + 24, "mono", 400, 16, "#fbeae5" if final else MUTED)
            if abs(s - 1) > 1e-4:
                L.capas.append("</g>")
    pie(L.fin_anim - 0.1)


# ---------------------------------------------------------------- tema navidad

def variante_navidad(encargo, lam):
    if (lam.get("tema") or encargo.get("tema")) != "navidad":
        return None
    v = lam.get("variante") or encargo.get("variante") or "tarjeta"
    if v not in ("tarjeta", "terminal"):
        raise SystemExit(f"tema navidad: variante «{v}» desconocida (tarjeta, terminal).")
    return v


def fondo_tema(encargo, lam):
    """Color de la lámina que pone el tema (None si no hay tema)."""
    v = variante_navidad(encargo, lam)
    if v == "tarjeta":
        return NAV_SALVIA
    if v == "terminal":
        return TERM_FONDO if lam["tipo"] == "postal" else MARCO_FIG
    return None


def _ondas(w, h, semilla=11):
    import random
    rnd = random.Random(semilla)
    out = []
    for k in range(5):
        y = h * (0.08 + 0.21 * k) + rnd.uniform(-30, 30)
        d = f"M-60 {y:.0f}"
        x = -60
        while x < w + 60:
            dx = rnd.uniform(220, 340)
            amp = rnd.uniform(40, 110) * (1 if (x // 300) % 2 else -1)
            d += f" C{x + dx * 0.3:.0f} {y - amp:.0f} {x + dx * 0.7:.0f} {y + amp:.0f} {x + dx:.0f} {y + rnd.uniform(-20, 20):.0f}"
            x += dx
        out.append(d)
    return out


TARJETA_NAV = (0.083, 0.07)      # márgenes de la tarjeta marfil (medidos en la felicitación de 2025)


def pinta_tema(L, encargo, lam, ctx):
    """Fondo del tema (va en las capas de fondo: no se anima ni se funde). Cambia ctx['m'] para
    que todo quede dentro de la tarjeta. Devuelve True si pintó algo."""
    v = variante_navidad(encargo, lam)
    if not v:
        return False
    ctx["tema"] = v
    w, h = L.w, L.h
    if v == "tarjeta":
        dx = 20 * (L.t / L.total) if (L.t is not None and L.total) else 0.0
        if L.t is not None:
            L.fondo_movil = True
        L.capas.append(f'<g transform="translate({dx:.2f} 0)">')
        for d in _ondas(w, h):
            L.capas.append(f'<path d="{d}" fill="none" stroke="{NAV_ONDA}" stroke-opacity="0.55" stroke-width="4" '
                           f'stroke-linecap="round"/>')
        L.capas.append("</g>")
        mx, my = round(w * TARJETA_NAV[0]), round(h * TARJETA_NAV[1])
        L.rect(mx, my, w - 2 * mx, h - 2 * my, NAV_TARJETA)
        ctx["m"] = mx + 52
        ctx["tarjeta"] = (mx, my, w - 2 * mx, h - 2 * my)
    elif lam["tipo"] == "postal":
        ctx["oscuro"] = True
    elif lam["tipo"] != "postal":
        # terminal: las láminas que no son la postal llevan el marco greige y el borde punteado rosa
        L.capas.append(f'<rect x="28" y="28" width="{w - 56}" height="{h - 56}" rx="14" fill="none" stroke="{NAV_ROSA}" '
                       f'stroke-width="2" stroke-dasharray="6 6"/>')
    L.fondo_n = len(L.capas)
    return True


# --- regalo dibujado a mano (felicitación de 2025)

def _tiembla(pts, semilla, amp=1.6):
    import random
    rnd = random.Random(semilla)
    return [(x + rnd.uniform(-amp, amp), y + rnd.uniform(-amp, amp)) for x, y in pts]


def regalo_a_mano(L, cx, cy, s, t0, color=TINTA):
    """Regalo con moño y etiqueta, de trazo irregular (como el icono de la felicitación de 2025).
    Con movimiento se dibuja solo, trazo por trazo, y luego salen tres rayitas de brillo."""
    k = s / 120.0
    X = lambda x: cx + (x - 60) * k
    Y = lambda y: cy + (y - 60) * k

    def poli(pts, semilla, cerrar=False):
        p = _tiembla(pts, semilla)
        d = f"M{X(p[0][0]):.1f} {Y(p[0][1]):.1f} " + " ".join(f"L{X(x):.1f} {Y(y):.1f}" for x, y in p[1:])
        return d + (" Z" if cerrar else "")

    def curva(c, semilla):
        p = _tiembla(c, semilla, 1.2)
        return (f"M{X(p[0][0]):.1f} {Y(p[0][1]):.1f} C{X(p[1][0]):.1f} {Y(p[1][1]):.1f} {X(p[2][0]):.1f} {Y(p[2][1]):.1f} "
                f"{X(p[3][0]):.1f} {Y(p[3][1]):.1f}")
    sw = max(2.6, min(5.6, 3.4 * k))  # a 300 px el trazo sigue fino, como el icono de 2025
    trazos = [
        poli([(24, 44), (61, 43), (100, 45), (99, 79), (101, 113), (60, 112), (23, 114), (25, 80), (24, 44)], 1),
        poli([(61, 44), (60, 78), (62, 112)], 2),
        curva([(61, 42), (50, 26), (32, 22), (34, 34)], 3),
        curva([(34, 34), (36, 44), (52, 44), (61, 42)], 4),
        curva([(61, 42), (72, 25), (93, 22), (90, 34)], 5),
        curva([(90, 34), (88, 44), (70, 45), (61, 42)], 6),
        curva([(62, 46), (78, 52), (66, 66), (80, 74)], 7),
    ]
    etiqueta = [(18, 66), (46, 54), (54, 76), (26, 88)]
    with L.entra(t0, 1.4, "dibuja"):
        for d in trazos:
            L.camino(d, color, sw)
    with L.entra(t0 + 1.25, 0.35, "fade"):
        p = _tiembla(etiqueta, 8, 1.0)
        L.capas.append('<path d="' + "M" + " L".join(f"{X(x):.1f} {Y(y):.1f}" for x, y in p) + ' Z" '
                       f'fill="#e3dccb" stroke="{color}" stroke-width="{sw:.1f}" stroke-linejoin="round"/>')
    with L.entra(t0 + 1.3, 0.5, "dibuja"):
        L.camino(curva([(58, 44), (50, 48), (46, 52), (44, 57)], 9), color, sw * 0.8)
        L.camino(f"M{X(26):.1f} {Y(74):.1f} q{3 * k:.1f} {7 * k:.1f} {6 * k:.1f} 0 q{3 * k:.1f} {7 * k:.1f} {6 * k:.1f} 0 "
                 f"q{3 * k:.1f} {7 * k:.1f} {6 * k:.1f} 0", color, sw * 0.8)
    # brillo: tres rayitas que salen del moño (solo en el video; en la fija no están)
    if L.t is not None:
        for j, (a, b) in enumerate((((54, 14), (50, 4)), ((68, 14), (74, 4)), ((78, 22), (88, 16)))):
            ti = t0 + 1.9 + 0.12 * j
            q = prog(L.t, ti, 0.25, SUAVE)
            sale = 1 - prog(L.t, ti + 0.9, 0.35)
            if q > 0 and sale > 0:
                x1, y1 = X(a[0]), Y(a[1])
                x2, y2 = x1 + (X(b[0]) - x1) * q, y1 + (Y(b[1]) - y1) * q
                L.capas.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                               f'stroke-width="{sw * 0.8:.1f}" stroke-linecap="round" stroke-opacity="{sale:.3f}"/>')
        L._marca(t0 + 2.6)


# --- regalo en puntos braille (gift.txt, dic 2025)

def _mascara_regalo(cols, filas):
    """Celdas encendidas del regalo: 'v' caja verde, 'c' verde claro (filas alternas), 'r' rosa."""
    out = {}
    for i in range(filas):
        for j in range(cols):
            u, v = (j + 0.5) / cols, (i + 0.5) / filas
            cinta = abs(u - 0.5) < 0.045
            if 0.40 <= v < 0.47 and 0.06 <= u <= 0.94:
                out[(i, j)] = "r" if cinta or v < 0.425 else ("c" if i % 2 else "v")
            elif 0.49 <= v <= 1.0 and 0.11 <= u <= 0.89:
                out[(i, j)] = "r" if cinta else ("c" if i % 2 else "v")
            else:
                for cx in (0.34, 0.66):
                    du, dv = (u - cx) / 0.16, (v - 0.21) / 0.15
                    rr = math.hypot(du, dv)
                    if 0.72 < rr < 1.0:
                        out[(i, j)] = "r"
                if math.hypot((u - 0.5) / 0.05, (v - 0.36) / 0.05) < 1:
                    out[(i, j)] = "r"
    return out


def regalo_braille(L, cx, cy, ancho_, t0):
    """Regalo hecho de puntos braille (caja verde, moño y cinta rosa). Con movimiento se imprime
    por filas de arriba abajo, 40 ms por fila."""
    cols, filas = 44, 40
    s = ancho_ / (cols * 1.25)
    out = _mascara_regalo(cols, filas)
    X = lambda j: cx - ancho_ / 2 + j * s + (j // 2) * s * 0.5
    Y = lambda i: cy - filas * s * 1.1 / 2 + i * s + (i // 4) * s * 0.4
    col = {"v": NAV_VERDE, "c": NAV_VERDE_CLARO, "r": NAV_ROSA}
    r = s * 0.32
    for i in range(filas):
        ti = t0 + 0.04 * i
        L._marca(ti + 0.1)
        if L.t is not None and L.t < ti:
            continue
        for j in range(cols):
            c = out.get((i, j))
            if c:
                L.capas.append(f'<circle cx="{X(j):.1f}" cy="{Y(i):.1f}" r="{r:.2f}" fill="{col[c]}"/>')


# --- Clawd con gorro (copia del enfoque de claudetec-reels/scripts/reel.py)

GORRO = [
    "W.........",
    ".RRR......",
    ".RRRRRR...",
    ".RRRRRRRR.",
    "WWWWWWWWWW",
]
GORRO_COLOR = {"R": (200, 55, 45, 255), "W": (251, 250, 247, 255)}
POSES_CON_GORRO = ("base", "caminando", "saltando")
_GORROS = {}


def clawd_con_gorro(pose):
    """Cuadros de la pose (1 px por celda) con el gorro pintado sobre la cabeza."""
    import numpy as np
    if pose in _GORROS:
        return _GORROS[pose]
    if pose not in POSES_CON_GORRO:
        raise SystemExit(f"postal: el gorro va con {', '.join(POSES_CON_GORRO)}.")
    info, fijo, cuadros = medios.pose_clawd(pose)
    marcos = [fijo] + list(cuadros)

    def corrida(fila):
        """La corrida de coral más larga de una fila: (largo, inicio, fin)."""
        mejor, ini = (0, 0, 0), None
        for x, v in enumerate(list(fila) + [False]):
            if v and ini is None:
                ini = x
            elif not v and ini is not None:
                mejor = max(mejor, (x - ini, ini, x))
                ini = None
        return mejor

    def cabeza(a):
        # la cabeza es la primera fila cuya corrida de coral es ancha: en «saltando» los brazos
        # levantados son lo primero de arriba y el gorro quedaba encima de ellos (ronda 7)
        coral = (a[..., 3] > 128) & (a[..., 0] > 150) & (a[..., 1] < 150)
        runs = [corrida(coral[y]) for y in range(a.shape[0])]
        tope = max(r[0] for r in runs)
        for y, (largo, x1, x2) in enumerate(runs):
            if largo >= 0.5 * tope:
                return y, x1, x2
        fs = np.nonzero(coral.any(axis=1))[0]
        cs = np.nonzero(coral[fs.min()])[0]
        return fs.min(), cs.min(), cs.max() + 1
    datos = [cabeza(a) for a in marcos]
    u = max(1, round((datos[0][2] - datos[0][1]) / 8))
    alto = len(GORRO) * u
    pad = max(0, max(alto - y for y, _, _ in datos))
    out = []
    for a, (y, x1, x2) in zip(marcos, datos):
        b = np.zeros((a.shape[0] + pad, a.shape[1], 4), dtype=np.uint8)
        b[pad:] = a
        y0, x0 = y + pad - alto, x1 - u
        for fi, fila in enumerate(GORRO):
            for ci, ch in enumerate(fila):
                if ch in GORRO_COLOR:
                    yy, xx = y0 + fi * u, x0 + ci * u
                    b[max(0, yy):yy + u, max(0, xx):min(b.shape[1], xx + u)] = GORRO_COLOR[ch]
        out.append(b)
    _GORROS[pose] = (info, out[0], out[1:] or [out[0]])
    return _GORROS[pose]


def _png_b64(arr, f):
    import numpy as np
    from PIL import Image
    im = Image.fromarray(np.repeat(np.repeat(arr, f, 0), f, 1), "RGBA")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def clawd_gorro(L, pose, cx, y_base, ancho_, t0):
    """Clawd pixel con gorro de Santa, centrado en cx con las patas en y_base. Entra con fundido y
    subida corta; si la pose es animada repite sus cuadros."""
    info, fijo, cuadros = clawd_con_gorro(pose)
    f = max(2, int(ancho_ // fijo.shape[1]))
    i = None
    if L.t is not None and info.get("cuadros"):
        k = int(max(0.0, L.t - t0) * float(info["fps"]))
        i = k % len(cuadros)
    arr = fijo if i is None else cuadros[i]
    iw, ih = arr.shape[1] * f, arr.shape[0] * f
    p = prog(L.t, t0, 0.6)
    L._marca(t0 + 0.6)
    if p <= 0:
        return
    dy = 24 * (1 - p)
    op = f' opacity="{p:.3f}"' if p < 1 else ""
    L.capas.append(f'<image x="{cx - iw / 2:.0f}" y="{y_base - ih + dy:.0f}" width="{iw}" height="{ih}"{op} '
                   f'image-rendering="optimizeSpeed" href="data:image/png;base64,{_png_b64(arr, f)}"/>')


def l_postal(L, lam, ctx):
    """Felicitación de temporada. Variante tarjeta: tarjeta marfil sobre marco salvia con líneas
    onduladas, un regalo dibujado a mano, titular serif y bajada serif, centrados. Variante
    terminal: la lámina es una ventana de terminal (barra con semáforo y nombre de archivo, borde
    punteado rosa) con un regalo en puntos braille o Clawd con gorro, y el texto en mono."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    v = ctx.get("tema") or "tarjeta"
    if v == "tarjeta":
        mx, my, cw, ch = ctx.get("tarjeta", (90, 95, w - 180, h - 190))
        # regalo, titular y bajada ocupan cerca de la mitad de la tarjeta: con 170 px de regalo y
        # titular de 56-76 px quedaba un motivo chico en una tarjeta vacía (ronda 7)
        px_t, ls_t = _ajusta(lam["titulo"].replace("**", ""), "serif", 400, cw - 150, 2, 92, 60)
        lb = _lineas_planas(lam["bajada"], "serif", 400, 38, cw - 190, 3) if lam.get("bajada") else []
        s_ico = round(min(300, ch * 0.25))
        bloque = s_ico + 64 + px_t * 1.12 * len(ls_t) + (30 + 38 * 1.3 * len(lb) if lb else 0)
        y = my + (ch - bloque) * 0.46
        regalo_a_mano(L, w / 2, y + s_ico / 2, s_ico, 0.2)
        y += s_ico + 64
        with L.palabras(0.9, por=0.08):
            yb = L.rico(ls_t, w / 2, y + px_t * 0.82, "serif", px_t, TINTA, 1.12, ancla="middle", tracking=-1.0)
        if lb:
            with L.entra(L.ultimo - 0.1, 0.5, "sube"):
                _txt(L, lb, w / 2, yb + px_t * 0.3 + 30 + 38 * 0.8, "serif", 400, 38, "#3a3935", 1.3, ancla="middle",
                     tracking=-0.3)
        if lam.get("logo", True):
            with L.fijo():
                if ctx.get("life"):
                    L.logo("claudetec.svg", mx + 52, my + 46, 240)
                else:
                    L.logo("claudetec.svg", w / 2, my + ch - 92, 200, ancla="middle")
        return
    # terminal
    barra = 70
    with L.fijo():
        L.rect(0, 0, w, barra, TERM_BARRA)
        for k, c in enumerate(("#ed6a5e", "#f5bf4f", "#61c554")):
            L.capas.append(f'<circle cx="{38 + 34 * k}" cy="{barra / 2}" r="10" fill="{c}"/>')
        L.plano(lam.get("archivo", "regalo.txt"), w / 2, barra / 2 + 9, "mono", 400, 26, TERM_TITULO, ancla="middle")
    ins = 34
    with L.entra(0.05, 0.6, "barre", caja=(0, barra, w, h - barra), eje="y"):
        L.capas.append(f'<path d="M{ins + 12} {barra + ins} H{w - ins - 12} Q{w - ins} {barra + ins} {w - ins} {barra + ins + 12} '
                       f'V{h - ins - 12} Q{w - ins} {h - ins} {w - ins - 12} {h - ins} H{ins + 12} Q{ins} {h - ins} {ins} {h - ins - 12} '
                       f'V{barra + ins + 12} Q{ins} {barra + ins} {ins + 12} {barra + ins} Z" fill="none" stroke="{NAV_ROSA}" '
                       f'stroke-width="2.5" stroke-dasharray="7 7"/>')
    motivo = lam.get("motivo", "regalo")
    tl = _lineas_planas(lam["titulo"].replace("**", ""), "mono", 500, 38, w - 2 * m - 60, 2)
    bl = _lineas_planas(lam.get("bajada", ""), "mono", 400, 27, w - 2 * m - 60, 3) if lam.get("bajada") else []
    alto_txt = 38 * 1.3 * len(tl) + (24 + 27 * 1.45 * len(bl) if bl else 0)
    alto_mot = 470 if motivo == "regalo" else 360
    arriba, abajo = barra + ins + 40, h - ins - (150 if ctx.get("life") else 130)
    y = arriba + max(0, (abajo - arriba - alto_mot - 90 - alto_txt) * 0.5)
    if motivo == "clawd":
        clawd_gorro(L, lam.get("pose_clawd", "base"), w / 2, y + alto_mot - 10, 300, 0.3)
        t_txt = 1.0
    else:
        regalo_braille(L, w / 2, y + alto_mot / 2, 560, 0.3)
        t_txt = 0.3 + 0.04 * 40 + 0.1
    y += alto_mot + 90
    with L.entra(t_txt, 0.45, "fade"):
        yb = _txt(L, tl, w / 2, y + 38 * 0.8, "mono", 500, 38, TERM_TEXTO, 1.3, ancla="middle", tracking=-0.5)
    yb2 = yb
    if bl:
        with L.entra(t_txt + 0.3, 0.45, "fade"):
            yb2 = _txt(L, bl, w / 2, yb + 24 + 27 * 1.2, "mono", 400, 27, TERM_TENUE, 1.45, ancla="middle")
    # cursor de bloque que parpadea al final del texto (530 ms)
    ult = (bl or tl)[-1]
    pxu = 27 if bl else 38
    xu = w / 2 + ancho_linea(ult, "mono", pxu, 400 if bl else 500, 400 if bl else 500) / 2 + 8
    tc = t_txt + 0.75
    L._marca(tc + 0.6)
    enc = L.t is None or (L.t >= tc and ((L.t - tc) % 1.06) < 0.53)
    if enc and (L.t is None or L.t >= tc):
        L.rect(round(xu, 1), round(yb2 - pxu * 0.78, 1), round(pxu * 0.6, 1), round(pxu * 1.0, 1), TERM_TENUE)
    if lam.get("logo", True):
        with L.fijo():
            if ctx.get("life"):
                L.logo("claudetec--claro.svg", m, h - m * 0.85 - 41, 270)
            else:
                L.logo("claudetec--claro.svg", w / 2, h - ins - 78, 200, ancla="middle")


TIPOS_SERIOS = {"grafica": l_grafica, "hallazgos": l_hallazgos, "paper": l_paper, "cifra_contexto": l_cifra_contexto,
                "diagrama": l_diagrama, "titulo_partido": l_titulo_partido, "postal": l_postal}
