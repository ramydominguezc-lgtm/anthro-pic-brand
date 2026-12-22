"""Estilos de lista para la lámina `pasos` (4:5): los mismos de los reels, en una sola imagen.

`laminas.py` lo carga cuando un `pasos` trae `estilo`. Sin `estilo`, `pasos` sigue siendo la
tarjeta de enlace con el índice de siempre. Salen de la investigación «tanda 2» y serios §2.4
(tarjetas de UI flotantes con sombra, cursor, trazos a mano, «atenuada + foco») y de lo que
Ramses pidió en dic 2026: el índice 01 02 03 con filetes y numeral gris se veía simple y vacío.

    {"tipo": "pasos", "estilo": "nodos", "titulo": "Un **experimento**",
     "pasos": [{"titulo": "Haz una **pregunta** que se pueda medir", "texto": "...", "muestra": {...}}, ...]}

Estilos:
    demo       una idea en grande con la tarjeta de su acción que se escribe sola, y abajo la tira
               de todos los pasos con el actual levantado
    nodos      tarjetas-nodo en zigzag unidas por flechas a mano; la actual blanca y levantada,
               las hechas con palomita y las que faltan punteadas
    diagonal   tarjetas apiladas en diagonal como documentos, con su pestaña
    tareas     panel de tareas tipo app sobre una ventana atenuada, con casillas y cursor
    tarjetas   rejilla de tarjetas (para listas que no son secuencia), cada una con su muestra
"""
import re

import laminas as LM
from laminas import ancho, envolver_rico, ajustar_rico, ancho_linea, _mezcla, BLANCO, GRIS_UI
from componer import CREMA, TINTA, MUTED, LINEA, NARANJA
from movimiento import prog, clamp
import laminas_codigo as LC


def _items(lam):
    out = []
    for p in lam["pasos"][:6]:
        out.append({"titulo": p} if isinstance(p, str) else dict(p))
    return out


def _fondo(L):
    m_ = re.search(r'fill="(#[0-9a-fA-F]{6})"', L.capas[0])
    return m_.group(1) if m_ else "#e3dad0"


def _chip(L, x, y, k, estado="actual", px=24, w_=72, h_=46):
    """Chip mono «01»: actual relleno de tinta, hecho con palomita, pendiente con contorno."""
    if estado == "hecho":
        L.capas.append(f'<circle cx="{x + h_ / 2:.1f}" cy="{y + h_ / 2:.1f}" r="{h_ / 2 - 1:.1f}" fill="none" '
                       f'stroke="{_mezcla(TINTA, "#ffffff", 0.45)}" stroke-width="2.4"/>')
        L.icono("check", x + h_ * 0.16, y + h_ * 0.16, h_ * 0.68, NARANJA, 3.2)
        return h_
    if estado == "naranja":
        L.caja(x, y, w_, h_, fill=NARANJA, rx=h_ / 2, sombra=None)
        L.plano(f"{k:02d}", x + w_ / 2, y + h_ / 2 + px * 0.36, "mono", 500, px, BLANCO, ancla="middle")
        return w_
    lleno = estado == "actual"
    L.caja(x, y, w_, h_, fill=TINTA if lleno else "none", rx=h_ / 2, sombra=None,
           stroke=None if lleno else TINTA, sw=2.2)
    L.plano(f"{k:02d}", x + w_ / 2, y + h_ / 2 + px * 0.36, "mono", 500, px, BLANCO if lleno else TINTA, ancla="middle")
    return w_


def _titulo(L, ctx, lam, px_max=78, px_min=54, ancho_max=None):
    """Titular serif arriba a la izquierda (palabra por palabra) y bajada sans. Logo con LiFE."""
    w, m = ctx["w"], ctx["m"]
    y = m * 1.05
    if ctx.get("life"):
        with L.fijo():
            alto = L.logo("claudetec.svg", m, m * 0.6, 270)
        y = m * 0.6 + alto + 50
    return LC._titulo_izq(L, ctx, lam, y, px_max, px_min, ancho_max=ancho_max)


def _logo_pie(L, ctx, lam):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    if lam.get("logo") and not ctx.get("life"):
        with L.fijo():
            L.logo("claudetec.svg", m, h - m * 0.62 - 40, 190)
        return 70
    return 0


def _texto_lineas(it, px, w_, fam="sans"):
    return envolver_rico(it["texto"], fam, px, w_) if it.get("texto") else []


def _subraya_negrita(L, lns, x, y, fam, px, lh, color=NARANJA, sw=4):
    for i, ln in enumerate(lns):
        idx = [j for j, (_, n) in enumerate(ln) if n]
        if idx:
            a = x + ancho_linea(ln[:idx[0]], fam, px) + (ancho(" ", fam, 400, px) if idx[0] else 0)
            b = x + ancho_linea(ln[:idx[-1] + 1], fam, px)
            LC.subraya(L, a - 4, b + 6, y + i * px * lh + px * 0.2, color, sw, i)
            return


# ---------------------------------------------------------------- nodos

def e_nodos(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    foco = lam.get("foco", n - 1)
    yb = _titulo(L, ctx, lam, 78, 54)
    t1 = L.ultimo
    abajo = h - m * 0.9 - _logo_pie(L, ctx, lam)
    NW = 860 if n >= 4 else 800
    for pt, px in ((46, 30), (44, 28), (42, 27), (40, 26), (38, 25), (36, 24), (34, 23)):
        cajas = []
        for it in its:
            tl = envolver_rico(it["titulo"], "serif", pt, NW - 180)
            xl = _texto_lineas(it, px, NW - 180)
            hh = 40 + pt * 0.8 + pt * 1.12 * (len(tl) - 1) + (18 + px * 1.36 * len(xl) - px * 0.36 if xl else 0) + 40
            cajas.append((tl, xl, max(hh, 120)))
        total = sum(c[2] for c in cajas)
        if abajo - yb - total >= 64 * (n - 1) + 40:
            break
    gap = min(120, (abajo - yb - total - 40) / max(1, n - 1 + 0.6))
    y = yb + max(40, gap * 0.6)
    pos = []
    for k, (it, (tl, xl, hh)) in enumerate(zip(its, cajas)):
        x = m if k % 2 == 0 else w - m - NW
        pos.append((x, y, hh))
        y += hh + gap
    claro = _mezcla(BLANCO, fondo, 0.42)
    c_fl = _mezcla(TINTA, fondo, 0.45)
    t = t1 - 0.2
    for k, (it, (tl, xl, hh), (x, y, _)) in enumerate(zip(its, cajas, pos)):
        estado = "hecho" if k < foco else ("actual" if k == foco else "pendiente")
        actual = k == foco
        tk = t + k * 0.42
        if k:
            x0, y0, h0 = pos[k - 1]
            sx, ey = x0 + 46 + 36, y - 16
            ex_ = x + 46 + 36
            with L.entra(tk - 0.15, 0.4, "dibuja"):
                d = (f"M{sx:.1f} {y0 + h0 + 14:.1f} C{sx + (6 if ex_ > sx else -6):.1f} {y0 + h0 + gap * 0.6:.1f} "
                     f"{ex_ - (10 if ex_ > sx else -10):.1f} {ey - gap * 0.45:.1f} {ex_:.1f} {ey:.1f}")
                L.camino(d, c_fl, 3.6)
                L.camino(f"M{ex_ - 11:.1f} {ey - 13:.1f} L{ex_:.1f} {ey:.1f} L{ex_ + 12:.1f} {ey - 12:.1f}", c_fl, 3.6)
        with L.entra(tk, 0.5, "sube", dx=(-30 if k % 2 == 0 else 30), dy=16, opaco=2.5):
            with L.mueve(0, 0):
                if actual:
                    L.caja(x, y - 6, NW, hh, rx=34)
                elif estado == "pendiente":
                    L.caja(x, y, NW, hh, fill=claro, rx=34, sombra=None, stroke=c_fl, sw=2)
                    L.capas[-1] = L.capas[-1].replace("/>", ' stroke-dasharray="10 10"/>')
                else:
                    L.caja(x, y, NW, hh, fill=claro, rx=34, sombra=None)
                dy = -6 if actual else 0
                _chip(L, x + 46, y + 38 + dy, k + 1, estado)
                col = TINTA if actual else _mezcla(TINTA, claro, 0.25)
                yt = y + 40 + pt * 0.8 + dy
                L.rico(tl, x + 150, yt, "serif", pt, col, 1.12, tracking=-0.5)
                if xl:
                    L.rico(xl, x + 152, yt + pt * 1.12 * (len(tl) - 1) + 18 + px * 0.95, "sans", px,
                           MUTED if actual else _mezcla(MUTED, claro, 0.15), 1.36, tracking=0)
        if actual:
            with L.entra(tk + 0.4, 0.5, "dibuja"):
                _subraya_negrita(L, tl, x + 150, y + 40 + pt * 0.8 - 6, "serif", pt, 1.12)


# ---------------------------------------------------------------- diagonal

def e_diagonal(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    its = _items(lam)
    n = len(its)
    yb = _titulo(L, ctx, lam, 80, 56)
    t1 = L.ultimo
    abajo = h - m * 0.8 - _logo_pie(L, ctx, lam)
    CW = 820 if n <= 3 else 780
    dx = (w - 2 * m + 30 - CW) / max(1, n - 1)
    rot = [-1.4, 1.0, -0.8, 1.2, -1.0, 0.8]
    def medir(pt, px):
        tabs, fulls = [], []
        for it in its:
            tl = envolver_rico(it["titulo"], "serif", pt, CW - 100)
            xl = _texto_lineas(it, px, CW - 100)
            tab = 30 + 48 + 24 + pt * 0.8 + pt * 1.12 * (len(tl) - 1) + 26
            full = tab + (px * 1.36 * len(xl) + 18 if xl else 0) + 30
            tabs.append(tab); fulls.append((full, tl, xl))
        return tabs, fulls
    tamanos = ((58, 34), (56, 33), (54, 32), (52, 31), (50, 30), (48, 30), (46, 29), (44, 28), (42, 27), (40, 26))
    ver = None
    for pt, px in tamanos:                      # primero: cada tarjeta completa, apenas encimada
        tabs, fulls = medir(pt, px)
        if abajo - yb - (sum(f[0] for f in fulls) - 14 * (n - 1)) >= 60:
            ver = "todo"
            break
    if ver is None:                             # si no cabe: las de atrás solo con su pestaña
        for pt, px in tamanos:
            tabs, fulls = medir(pt, px)
            if abajo - yb - (sum(tabs[:-1]) + fulls[-1][0]) >= 60:
                ver = "pestanas"
                break
    alturas = [f[0] for f in fulls] if ver == "todo" else tabs[:-1] + [fulls[-1][0]]
    pasos_y = [f[0] - 14 for f in fulls] if ver == "todo" else tabs
    total = sum(pasos_y[:-1]) + alturas[-1]
    y = yb + max(40, (abajo - yb - total) * 0.45)
    t = t1 - 0.2
    for k, it in enumerate(its):
        full, tl, xl = fulls[k]
        x = m - 15 + k * dx
        ch = full if (ver == "todo" or k == n - 1) else full
        arriba = k == n - 1
        tk = t + k * 0.38
        cx, cy = x + CW / 2, y + ch / 2
        with L.entra(tk, 0.6, "sube", dx=220, dy=-12, opaco=2.5):
            L.capas.append(f'<g transform="rotate({rot[k % 6]} {cx:.1f} {cy:.1f})">')
            L.caja(x, y, CW, ch, rx=34, sombra="sombra" if arriba else "sombra2")
            _chip(L, x + 46, y + 30, k + 1, "naranja" if arriba else "pendiente", w_=78, h_=48)
            L.plano(lam.get("rotulo_paso", "Paso {k} de {n}").format(k=k + 1, n=n), x + 46 + 98, y + 63, "sans", 500, 25, MUTED)
            for j in range(3):
                L.capas.append(f'<circle cx="{x + CW - 70 + j * 16:.1f}" cy="{y + 54:.1f}" r="4" fill="{LINEA}"/>')
            yt = y + 30 + 48 + 24 + pt * 0.8
            L.rico(tl, x + 46, yt, "serif", pt, TINTA, 1.12, tracking=-0.5)
            if xl and (ver == "todo" or arriba):
                L.rico(xl, x + 48, yt + pt * 1.12 * (len(tl) - 1) + 18 + px * 0.95, "sans", px, MUTED, 1.36, tracking=0)
            L.capas.append("</g>")
        if arriba:
            with L.entra(tk + 0.5, 0.5, "dibuja"):
                _subraya_negrita(L, tl, x + 46, yt, "serif", pt, 1.12)
        y += pasos_y[k]


# ---------------------------------------------------------------- tareas

def e_tareas(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    hechas = lam.get("foco", n // 2)
    yb = _titulo(L, ctx, lam, 78, 54)
    t1 = L.ultimo
    abajo = h - m * 0.7 - _logo_pie(L, ctx, lam)
    PX, PW = m + 70, w - m - 70 - 20 + 40
    for pt, px in ((58, 34), (56, 33), (54, 32), (52, 32), (50, 31), (48, 30), (46, 29), (44, 29), (42, 28), (40, 27), (38, 26), (36, 25)):
        filas = []
        for k, it in enumerate(its):
            tl = envolver_rico(it["titulo"], "serif", pt, PW - 200)
            xl = _texto_lineas(it, px, PW - 200)
            hc = 34 + pt * 0.8 + pt * 1.12 * (len(tl) - 1) + 34
            he = hc + (12 + px * 1.36 * len(xl) if xl else 0)
            filas.append((tl, xl, he))
        cab = 130
        alto = cab + sum(f[2] for f in filas) + 30
        if alto <= abajo - yb - 150:
            break
    base = _mezcla(BLANCO, fondo, 0.45)
    lin = _mezcla(base, TINTA, 0.1)
    by = yb + 50
    bh = abajo - by + 60
    py = by + max(50, (bh - 60 - alto) * 0.5)
    with L.entra(t1 - 0.4, 0.6, "sube", dy=30, opaco=2.5):
        L.caja(m * 0.4, by, w - m * 0.4 + 80, bh, fill=base, rx=34, sombra="sombra2")
        L.rect(m * 0.4 + 28, by + 32, 180, 42, lin, rx=12)
        for k in range(10):
            ww = [120, 96, 140, 84, 112, 130, 76, 104, 90, 118][k]
            yk = by + 120 + k * 62
            if yk > by + bh - 70:
                break
            L.rect(m * 0.4 + 34, yk, 24, 24, lin, rx=6)
            L.rect(m * 0.4 + 70, yk + 6, ww, 12, lin, rx=6)
    tp = t1 - 0.1
    with L.entra(tp, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(PX, py, PW, alto, rx=38)
        L.plano(lam.get("panel") or re.sub(r"\*\*", "", lam["titulo"]), PX + 50, py + 80, "sans", 600, 38, TINTA)
        L.plano(lam.get("contador") or f"{hechas}/{n} hechas", PX + PW - 70 - 40 if PX + PW > w else PX + PW - 50, py + 78, "mono", 400, 26, MUTED,
                ancla="end")
        L.linea(PX + 50, py + cab - 18, min(PX + PW, w) - 50, py + cab - 18, "#ece9e2", 1.5)
    y = py + cab
    vis_r = min(PX + PW, w + 10)
    for k, (it, (tl, xl, he)) in enumerate(zip(its, filas)):
        tk = tp + 0.35 + k * 0.2
        hecho = k < hechas
        actual = k == hechas
        with L.entra(tk, 0.4, "sube", dy=12):
            if actual:
                L.caja(PX + 22, y - 2, vis_r - PX - 44, he + 4, fill="#f4f1ea", rx=22, sombra=None)
            cyc = y + 34 + pt * 0.45
            if hecho:
                L.capas.append(f'<circle cx="{PX + 72}" cy="{cyc:.1f}" r="19" fill="{TINTA}"/>')
                L.icono("check", PX + 72 - 13, cyc - 13, 26, BLANCO, 3)
            else:
                L.capas.append(f'<circle cx="{PX + 72}" cy="{cyc:.1f}" r="19" fill="none" stroke="{TINTA}" stroke-width="2.4"/>')
            L.rico(tl, PX + 124, y + 34 + pt * 0.8, "serif", pt, MUTED if hecho else TINTA, 1.12, tracking=-0.5)
            if xl:
                L.rico(xl, PX + 126, y + 34 + pt * 0.8 + pt * 1.12 * (len(tl) - 1) + 12 + px * 0.95, "sans", px,
                       MUTED if not hecho else _mezcla(MUTED, BLANCO, 0.3), 1.36, tracking=0)
            if k < n - 1 and not actual and k + 1 != hechas:
                L.linea(PX + 124, y + he, vis_r - 50, y + he, "#ece9e2", 1.5)
        if actual:
            L.cursor(PX + 72 - 4, cyc - 2, 58, tp + 0.35 + n * 0.2 + 0.4)
        y += he


# ---------------------------------------------------------------- tarjetas

def muestra(L, tipo, x, y, w_, h_, texto="", fondo="#e3dad0"):
    """Motivo chico de UI dentro de una tarjeta: terminal, editor, app, navegador o prompt."""
    if tipo == "terminal":
        L.caja(x, y, w_, h_, fill=LC.TERM, rx=16, sombra=None)
        for k in range(3):
            L.capas.append(f'<circle cx="{x + 22 + k * 16}" cy="{y + 20}" r="5" fill="#4a4945"/>')
        L.plano("> " + (texto or "claude"), x + 22, y + h_ * 0.62, "mono", 400, 24, LC.TERM_TXT)
        cw = ancho("M", "mono", 400, 24)
        L.rect(round(x + 22 + cw * (len(texto or "claude") + 2) + 3, 1), round(y + h_ * 0.62 - 20, 1), round(cw, 1), 26, LC.TERM_TXT)
    elif tipo == "editor":
        L.caja(x, y, w_, h_, fill="#fcfbf8", rx=16, sombra=None, stroke=LINEA, sw=1.5)
        L.rect(x + 1, y + 1, w_ - 2, 30, LC.BARRA, rx=15)
        L.rect(x + 14, y + 8, 90, 20, "#fcfbf8", rx=6)
        cols = [LC.SINTAXIS["clave"], TINTA, LC.SINTAXIS["cadena"], TINTA]
        for k in range(4):
            yy = y + 48 + k * 22
            if yy > y + h_ - 14:
                break
            L.rect(x + 16, yy, 12, 8, "#d8d5cc", rx=3)
            L.rect(x + 38 + (k % 2) * 18, yy, [70, 110, 60, 90][k], 9, cols[k], rx=4)
        pw = w_ * 0.36
        L.rect(x + w_ - pw - 8, y + 38, pw, h_ - 46, "#f1eee7", rx=10)
        L.logo("claude-glyph.svg", x + w_ - pw + 6, y + 48, 18)
        for k in range(2):
            L.rect(x + w_ - pw + 6, y + 76 + k * 16, pw - 30 - k * 20, 7, "#d8d5cc", rx=3)
    elif tipo == "app":
        L.caja(x, y, w_, h_, fill=LC.VENTANA, rx=16, sombra=None, stroke=LINEA, sw=1.5)
        L.rect(x + 1, y + 1, 70, h_ - 2, "#f0ede6", rx=15)
        for k in range(4):
            L.rect(x + 14, y + 22 + k * 20, 40, 7, "#d8d5cc", rx=3)
        cx = x + 70 + (w_ - 70) / 2
        L.logo("claude-glyph.svg", cx - 60, y + h_ * 0.30, 22)
        L.rect(cx - 30, y + h_ * 0.30 + 6, 92, 10, "#cfcbc2", rx=5)
        L.caja(x + 90, y + h_ * 0.58, w_ - 110, 34, fill=BLANCO, rx=10, sombra=None, stroke=LINEA, sw=1.5)
        L.rect(x + w_ - 50, y + h_ * 0.58 + 7, 20, 20, NARANJA, rx=5)
    elif tipo == "navegador":
        L.caja(x, y, w_, h_, fill=LC.VENTANA, rx=16, sombra=None, stroke=LINEA, sw=1.5)
        L.rect(x + 1, y + 1, w_ - 2, 44, "#f0ede6", rx=15)
        L.caja(x + 16, y + 9, w_ - 32, 28, fill=BLANCO, rx=14, sombra=None)
        L.icono("globo", x + 26, y + 13, 20, MUTED, 2)
        L.plano(texto or "claude.ai", x + 54, y + 30, "sans", 500, 19, TINTA)
        for k in range(3):
            L.rect(x + 22, y + 64 + k * 18, [150, 110, 130][k], 8, "#d8d5cc", rx=4)
        L.rect(x + w_ - 110, y + 60, 86, h_ - 76, "#efece5", rx=8)
    elif tipo == "prompt":
        L.caja(x, y, w_, h_, fill=BLANCO, rx=18, sombra=None, stroke=LINEA, sw=1.5)
        lns = envolver_rico(texto, "sans", 22, w_ - 40)[:2]
        L.rico(lns, x + 20, y + 36, "sans", 22, TINTA, 1.3, tracking=0)
        LC.boton_enviar(L, x + w_ - 50, y + h_ - 48, 34)


def e_tarjetas(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    foco = lam.get("foco", 1 if n > 1 else 0)
    yb = _titulo(L, ctx, lam, 80, 56)
    t1 = L.ultimo
    abajo = h - m * 0.9 - _logo_pie(L, ctx, lam)
    cols = 2 if n in (2, 4) or n > 4 else (1 if n == 1 else 3)
    if n == 3:
        cols = 1
    filas = -(-n // cols)
    g = 26
    cw = (w - 2 * m - g * (cols - 1)) / cols
    top = yb + 56
    chh = (abajo - top - g * (filas - 1)) / filas
    claro = _mezcla(BLANCO, fondo, 0.4)
    for k, it in enumerate(its):
        r, c = divmod(k, cols)
        x, y = m + c * (cw + g), top + r * (chh + g)
        act = k == foco
        tk = t1 - 0.25 + k * 0.16
        with L.entra(tk, 0.5, "sube", dy=24, opaco=2.5):
            L.caja(x, y - (8 if act else 0), cw, chh, fill=BLANCO if act else claro, rx=30,
                   sombra="sombra" if act else None)
            dy = -8 if act else 0
            _chip(L, x + 30, y + 30 + dy, k + 1, "actual" if act else "pendiente", px=20, w_=62, h_=38)
            L.camino(f"M{x + cw - 58:.1f} {y + 66 + dy:.1f} L{x + cw - 34:.1f} {y + 42 + dy:.1f} M{x + cw - 52:.1f} "
                     f"{y + 42 + dy:.1f} H{x + cw - 34:.1f} V{y + 60 + dy:.1f}", MUTED, 2.4)
            mu = it.get("muestra")
            pt = 40 if cols == 2 else 44
            tl = envolver_rico(it["titulo"], "serif", pt, cw - 60)
            xl = _texto_lineas(it, 24, cw - 60)
            alto_txt = pt * 1.12 * len(tl) + (10 + 24 * 1.36 * len(xl) if xl else 0)
            yt = y + chh - 30 - alto_txt + pt * 0.8 + dy
            if mu:
                mh = min(170, yt - pt * 0.8 - (y + 92 + dy) - 22)
                if mh > 80:
                    mw = cw - 60
                    muestra(L, mu.get("tipo", "prompt"), x + 30, y + 92 + dy, mw, mh, mu.get("texto", ""), fondo)
            L.rico(tl, x + 30, yt, "serif", pt, TINTA, 1.12, tracking=-0.5)
            if xl:
                L.rico(xl, x + 31, yt + pt * 1.12 * (len(tl) - 1) + 10 + 24 * 0.95, "sans", 24, MUTED, 1.36, tracking=0)
        if act:
            with L.entra(tk + 0.5, 0.45, "dibuja"):
                for i, ln in enumerate(tl):
                    LC.subraya(L, x + 28, x + 34 + ancho_linea(ln, "serif", pt), yt + i * pt * 1.12 + pt * 0.22,
                               NARANJA, 3.6, i)
                    break


# ---------------------------------------------------------------- demo

def e_demo(L, lam, ctx):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    foco = lam.get("foco", n - 1)
    it = its[foco]
    y0 = m * 1.05
    if ctx.get("life"):
        with L.fijo():
            alto = L.logo("claudetec.svg", m, m * 0.6, 270)
        y0 = m * 0.6 + alto + 40
    etq = re.sub(r"\*\*", "", lam.get("titulo", ""))
    yl = y0 + 34
    with L.entra(0.0, 0.4, "fade"):
        L.plano(etq, m, yl, "sans", 500, 30, TINTA)
        L.plano(f"{foco + 1:02d} / {n:02d}", w - m, yl, "mono", 400, 28, MUTED, ancla="end")
        L.linea(m, yl + 34, w - m, yl + 34, _mezcla(TINTA, fondo, 0.78), 2)
    with L.entra(0.15, 0.7, "barre", caja=(m, yl + 30, (w - 2 * m) * (foco + 1) / n, 10)):
        L.linea(m, yl + 34, m + (w - 2 * m) * (foco + 1) / n, yl + 34, TINTA, 2.6)
    # tira de todos los pasos abajo
    abajo = h - m * 0.8 - _logo_pie(L, ctx, lam)
    tw_ = (w - 2 * m - 16 * (n - 1)) / n
    tira_h = 168
    ty = abajo - tira_h
    claro = _mezcla(BLANCO, fondo, 0.4)
    # paso en foco: título grande, tarjeta de la muestra y línea
    mu = it.get("muestra")
    pt = 84
    for pt in range(88, 58, -2):
        tl = envolver_rico(it["titulo"], "serif", pt, w - 2 * m)
        if len(tl) <= 3:
            break
    xl = _texto_lineas(it, 32, w - 2 * m)
    card_h = 0
    motivo = mu and mu.get("tipo") in ("terminal", "editor", "app", "navegador")
    if motivo:
        esc = (w - 2 * m) / 440
        card_h = 170 * esc
    elif mu:
        prompt = mu.get("tipo") == "prompt"
        cl = envolver_rico(mu["texto"], "sans", 36, w - 2 * m - 112)
        card_h = (56 + 36 * 0.8 + 36 * 1.34 * (len(cl) - 1) + 40 + 64 + 30) if prompt else \
                 (56 + 40 + 30 + 36 * 0.8 + 36 * 1.34 * (len(cl) - 1) + 50)
    bloque = pt * 1.08 * len(tl) + (60 + card_h + 50 if mu else 0) + (40 + 32 * 1.36 * len(xl) if xl else 0)
    arriba = yl + 34 + 40
    y = arriba + max(20, (ty - 50 - arriba - bloque) * 0.45)
    with L.palabras(0.3):
        L.rico(tl, m, y + pt * 0.8, "serif", pt, TINTA, 1.08, tracking=-1.2)
    t1 = L.ultimo
    with L.entra(t1 - 0.1, 0.6, "dibuja"):
        _subraya_negrita(L, tl, m, y + pt * 0.8, "serif", pt, 1.08, NARANJA, 5)
    y += pt * 1.08 * len(tl) + 30
    if mu:
        y += 30
        cw = w - 2 * m
        tc = t1 - 0.2
        for k_, (ins, baja, a) in enumerate(((60, 56, 0.3), (30, 28, 0.6))):
            with L.entra(tc + 0.1 * (1 - k_), 0.5, "sube", dy=30, opaco=2.5):
                L.caja(m + ins, y + baja, cw - 2 * ins, card_h, fill=_mezcla(BLANCO, fondo, a), rx=34, sombra=None)
        if motivo:
            with L.entra(tc, 0.55, "sube", dy=40, opaco=2.5):
                L.caja(m, y, cw, card_h, fill="#000", rx=16 * esc, sombra="sombra")
                L.capas.append(f'<g transform="translate({m:.1f} {y:.1f}) scale({esc:.4f})">')
                muestra(L, mu["tipo"], 0, 0, 440, 170, mu.get("texto", ""), fondo)
                L.capas.append("</g>")
        else:
            with L.entra(tc, 0.55, "sube", dy=40, opaco=2.5):
                L.caja(m, y, cw, card_h, rx=34, stroke=LINEA if prompt else None, sw=1.5)
        if motivo:
            pass
        elif prompt:
            n_car = len(" ".join(mu["texto"].split()))
            llega = tc + 0.45 + n_car / max(45.0, n_car / 1.1) + 0.1
            clic = llega + 0.12
            LC.escribe(L, cl, m + 56, y + 56 + 36 * 0.8, "sans", 36, TINTA, 1.34, tc + 0.4)
            yf = y + card_h - 30 - 60
            L.capas.append(f'<circle cx="{m + 86:.1f}" cy="{yf + 30:.1f}" r="27" fill="none" stroke="{LINEA}" stroke-width="2.2"/>')
            L.camino(f"M{m + 86:.1f} {yf + 17:.1f} V{yf + 43:.1f} M{m + 73:.1f} {yf + 30:.1f} H{m + 99:.1f}", MUTED, 2.8)
            L.plano("Claude", m + cw - 56 - 60 - 24, yf + 39, "sans", 500, 27, MUTED, ancla="end")
            LC.boton_enviar(L, m + cw - 56 - 60, yf, 60, L.pulso(clic))
            L.cursor(m + cw - 56 - 30 - 6, yf + 26, 62, llega, sale=True)
        else:
            with L.entra(tc + 0.3, 0.35, "fade"):
                L.capas.append(f'<circle cx="{m + 66:.1f}" cy="{y + 56 + 28:.1f}" r="10" fill="none" stroke="{MUTED}" stroke-width="3"/>')
                L.plano(mu.get("etiqueta", ""), m + 90, y + 56 + 38, "sans", 600, 30, MUTED)
            LC.escribe(L, cl, m + 56, y + 56 + 40 + 30 + 36 * 0.8, "sans", 36, TINTA, 1.34, tc + 0.45)
        y += card_h + 50
    if xl:
        with L.entra(L.fin_anim - 0.3, 0.5, "sube"):
            L.rico(xl, m, y + 32 * 0.8, "sans", 32, MUTED, 1.36, tracking=0)
    # tira
    for k, it2 in enumerate(its):
        x = m + k * (tw_ + 16)
        act = k == foco
        with L.entra(0.2 + k * 0.1, 0.45, "sube", dy=20, opaco=2.5):
            L.caja(x, ty - (10 if act else 0), tw_, tira_h, fill=BLANCO if act else claro, rx=24,
                   sombra="sombra" if act else None)
            dy = -10 if act else 0
            _chip(L, x + 20, ty + 20 + dy, k + 1, "hecho" if k < foco else ("actual" if act else "pendiente"),
                  px=18, w_=54, h_=34)
            sl = envolver_rico(it2["titulo"], "serif", 25, tw_ - 36)[:3]
            L.rico(sl, x + 20, ty + 92 + dy, "serif", 25, TINTA if act else MUTED, 1.15, tracking=-0.2)


ESTILOS = {"demo": e_demo, "nodos": e_nodos, "diagonal": e_diagonal, "tareas": e_tareas, "tarjetas": e_tarjetas}


def pasos_estilo(L, lam, ctx):
    e = lam["estilo"]
    if e not in ESTILOS:
        raise SystemExit(f"Lámina pasos: estilo «{e}» desconocido ({', '.join(ESTILOS)}).")
    ESTILOS[e](L, lam, ctx)
