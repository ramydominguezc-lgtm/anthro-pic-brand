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

Familia demo (cada paso se demuestra con su `muestra`: prompt, respuesta, antes y después):
    demo_ventana        chat de claude.ai con los pasos como pestañas, prompt, respuesta y documento
    demo_foto           foto real con los pasos como etiquetas, el prompt sobre su canto y «Sigue»
    demo_antes_despues  antes (hoja girada), le pides, después (Claude) y la línea de avance
    demo_anotado        todos los pasos como partes de un solo prompt, con marcatexto y llaves
    demo_pila           el paso en una tarjeta grande y los que siguen asomando detrás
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


# ---------------------------------------------------------------- demo v2: piezas comunes
# Cinco diseños de la familia «demo» (dic 2026: Ramses vio la comparativa y le vio potencial solo
# a `demo`, pero la tarjeta se veía sola y quedaba aire). Cada paso se demuestra con algo
# concreto: la `muestra` del paso trae lo que el estudiante le pide a Claude y lo que sale.
#
#   muestra {prompt, respuesta, frase (palabras exactas de la respuesta que se marcan),
#            antes, despues {titulo, texto} o texto, parte (trozo de un prompt único)}
#   paso    {titulo, texto, nombre (nombre corto para pestañas y etiquetas), muestra, foto}

MARCA_RESP = "#f3e2c9"


def _mu(it):
    """Muestra del paso, normalizada (acepta el formato viejo de `demo`: tipo prompt + texto)."""
    mu = dict(it.get("muestra") or {})
    if "prompt" not in mu and mu.get("tipo") == "prompt" and mu.get("texto"):
        mu["prompt"] = mu["texto"]
    d = mu.get("resultado") or mu.get("despues")
    if isinstance(d, str):
        d = {"texto": d}
    mu["_entrega"] = d
    return mu


def _nombre(it):
    """Nombre corto del paso: `nombre`, o la palabra en negrita del titular."""
    if it.get("nombre"):
        return it["nombre"]
    m_ = re.search(r"\*\*(.+?)\*\*", it["titulo"])
    s = m_.group(1) if m_ else it["titulo"].split()[0]
    return s[:1].upper() + s[1:]


def _foco_de(lam, n, defecto=0):
    f = lam.get("foco")
    return max(0, min(n - 1, int(defecto if f is None else f)))


def _corta(txt, fam, peso, px, w_):
    if ancho(txt, fam, peso, px) <= w_:
        return txt
    while txt and ancho(txt + "…", fam, peso, px) > w_:
        txt = txt[:-1]
    return txt.rstrip(" ,.") + "…"


def _alto_tu(w_, texto, px):
    return 34 + px * 0.8 + px * 1.36 * (len(envolver_rico(texto, "sans", px, w_ - 120)) - 1) + 30


def _alto_claude(w_, texto, px):
    return px * 0.85 + px * 1.34 * (len(envolver_rico(texto, "serif", px, w_ - 56)) - 1) + px * 0.35


def _claude(L, x, y, w_, texto, px, t0, frase=None, glifo=34, color=TINTA):
    """Respuesta de Claude (serif con el asterisco) que aparece por palabras; `frase` se marca con
    marcatexto detrás. Devuelve el alto."""
    lns = envolver_rico(texto, "serif", px, w_ - 56)
    yb = y + px * 0.85
    with L.entra(t0, 0.35, "fade"):
        L.logo("claude-glyph.svg", x, y + px * 0.85 - glifo * 0.86, glifo)
    if frase:
        for j, (a, b, yy) in enumerate(LC.frase_en(lns, frase, x + 56, yb, "serif", px, 1.34)):
            with L.entra(t0 + 0.55 + j * 0.15, 0.4, "barre", caja=(a - 8, yy - px * 0.95, b - a + 18, px * 1.3)):
                L.resaltador(a, yy - px * 0.86, b - a - 5, px * 1.1, MARCA_RESP)
    with L.palabras(t0 + 0.15, por=0.03, dur=0.3):
        L.rico(lns, x + 56, yb, "serif", px, color, 1.34, tracking=-0.2)
    return px * 0.85 + px * 1.34 * (len(lns) - 1) + px * 0.35


def _alto_entrega(w_, d, px):
    a = 30 + 34
    if d.get("texto"):
        a += 14 + px * 1.36 * len(envolver_rico(d["texto"], "sans", px, w_ - 64))
    return a + 26


def _entrega(L, x, y, w_, d, px, rotulo="Documento", fill="#f6f3ec"):
    """Lo que Claude entrega (un documento corto): ícono de hoja, título y texto."""
    h_ = _alto_entrega(w_, d, px)
    L.caja(x, y, w_, h_, fill=fill, rx=20, sombra=None)
    ix, iy = x + 30, y + 30
    L.caja(ix, iy, 26, 32, fill="none", rx=5, sombra=None, stroke=MUTED, sw=2.2)
    L.linea(ix + 7, iy + 12, ix + 19, iy + 12, MUTED, 2)
    L.linea(ix + 7, iy + 20, ix + 16, iy + 20, MUTED, 2)
    tit = d.get("titulo") or rotulo
    libre = w_ - 28 - (ix + 42 - x) - ancho(tit, "sans", 600, px)
    if d.get("titulo") and libre >= ancho(rotulo, "sans", 400, px - 4) + 24:
        L.plano(rotulo, x + w_ - 28, iy + 24, "sans", 400, px - 4, GRIS_UI, ancla="end")
    L.plano(_corta(tit, "sans", 600, px, w_ - 28 - (ix + 42 - x)), ix + 42, iy + 25, "sans", 600, px, TINTA)
    if d.get("texto"):
        tl = envolver_rico(d["texto"], "sans", px, w_ - 64)
        L.rico(tl, x + 30, iy + 34 + 14 + px * 0.9, "sans", px, TINTA, 1.36, tracking=0)
    return h_


def _caja_respuesta(L, x, y, w_, h_=200, px=26, texto="Responde a Claude"):
    """Caja para responder, vacía, que se sale por abajo."""
    L.caja(x, y, w_, h_, fill=BLANCO, rx=26, sombra="sombra2", stroke=LINEA, sw=1.5)
    L.plano(texto, x + 40, y + 52, "sans", 400, px, "#b3b0a7")
    L.capas.append(f'<circle cx="{x + 64:.1f}" cy="{y + 108:.1f}" r="22" fill="none" stroke="{LINEA}" stroke-width="2"/>')
    L.camino(f"M{x + 64:.1f} {y + 98:.1f} V{y + 118:.1f} M{x + 54:.1f} {y + 108:.1f} H{x + 74:.1f}", MUTED, 2.4)
    LC.boton_enviar(L, x + w_ - 40 - 48, y + 84, 48, color=_mezcla(NARANJA, BLANCO, 0.45))


# ---------------------------------------------------------------- demo_ventana

def e_demo_ventana(L, lam, ctx):
    """El paso actual como un chat de claude.ai: la ventana trae los pasos como pestañas arriba (la
    actual abierta, las hechas con palomita), la ruta del proyecto, el prompt del estudiante que se
    escribe, la respuesta de Claude con la frase clave marcada, lo que entrega y la caja para seguir."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    foco = _foco_de(lam, n, 0)
    it = its[foco]
    mu = _mu(it)
    yb = _titulo(L, ctx, {"titulo": it["titulo"], "texto": it.get("texto")}, 72, 52)
    t1 = L.ultimo
    vx, vy = m * 0.5, yb + 46
    vw, vh = w - vx + 80, h - vy + 80
    BAR = 88
    barra = _mezcla(LC.VENTANA, fondo, 0.42)
    with L.entra(t1 - 0.45, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(vx, vy, vw, vh, fill=LC.VENTANA, rx=30)
        L.capas.append(f'<path d="M{vx:.1f} {vy + 30:.1f} a30 30 0 0 1 30 -30 H{vx + vw:.1f} V{vy + BAR:.1f} '
                       f'H{vx:.1f} Z" fill="{barra}"/>')
        for k in range(3):
            L.capas.append(f'<circle cx="{vx + 36 + k * 24:.1f}" cy="{vy + 40:.1f}" r="7" '
                           f'fill="{_mezcla(TINTA, barra, 0.78)}"/>')
    # pestañas: un paso cada una, del ancho de su nombre
    x0 = vx + 118
    disp = w - 4 - x0
    for pxp in (24, 23, 22, 21, 20, 19):
        anchos = [(82 if k == foco else 60) + ancho(_nombre(i2), "sans", 500, pxp) + 26 for k, i2 in enumerate(its)]
        if sum(anchos) + 6 * (n - 1) <= disp:
            break
    extra = max(0, (disp - sum(anchos) - 6 * (n - 1)) / n)
    anchos = [min(a + extra, a + 60) for a in anchos]
    th = 60
    ty = vy + BAR - th
    tt = t1 - 0.25
    x = x0
    for k, it2 in enumerate(its):
        tw_ = anchos[k]
        act = k == foco
        with L.entra(tt + k * 0.08, 0.4, "sube" if act else "fade", dy=10):
            if act:
                L.capas.append(f'<path d="M{x - 10:.1f} {ty + th:.1f} Q{x:.1f} {ty + th:.1f} {x:.1f} {ty + th - 10:.1f} '
                               f'V{ty + 16:.1f} a16 16 0 0 1 16 -16 H{x + tw_ - 16:.1f} a16 16 0 0 1 16 16 '
                               f'V{ty + th - 10:.1f} Q{x + tw_:.1f} {ty + th:.1f} {x + tw_ + 10:.1f} {ty + th:.1f} Z" '
                               f'fill="{LC.VENTANA}"/>')
                L.caja(x + 18, ty + 17, 46, 28, fill=TINTA, rx=14, sombra=None)
                L.plano(f"{k + 1:02d}", x + 41, ty + 37, "mono", 500, 17, BLANCO, ancla="middle")
                xn = x + 78
            elif k < foco:
                L.icono("check", x + 16, ty + 18, 24, NARANJA, 3)
                xn = x + 52
            else:
                L.plano(f"{k + 1:02d}", x + 16, ty + 39, "mono", 400, 19, MUTED)
                xn = x + 52
            L.plano(_corta(_nombre(it2), "sans", 500, pxp, x + tw_ - 14 - xn), xn, ty + 39, "sans", 500, pxp,
                    TINTA if act else MUTED)
            if not act and k + 1 != foco and k < n - 1:
                L.linea(x + tw_ + 3, ty + 18, x + tw_ + 3, ty + th - 14, _mezcla(TINTA, barra, 0.75), 1.5)
        x += tw_ + 6
    # ruta del proyecto
    yr = vy + BAR + 54
    with L.entra(t1 - 0.1, 0.4, "fade"):
        L.logo("claude-glyph.svg", vx + 52, yr - 22, 26)
        ruta = re.sub(r"\*\*", "", lam.get("titulo", ""))
        L.plano(ruta, vx + 90, yr, "sans", 500, 23, TINTA)
        rw = ancho(ruta, "sans", 500, 23)
        L.plano("›", vx + 90 + rw + 18, yr - 1, "sans", 400, 25, GRIS_UI)
        L.plano(f"Paso {foco + 1} de {n}", vx + 90 + rw + 44, yr, "sans", 400, 23, GRIS_UI)
    # conversación
    xc = vx + 52
    cw = w - m * 0.5 - xc - 14
    prompt = mu.get("prompt", "")
    resp = mu.get("respuesta", "")
    ent = mu.get("_entrega")
    top = yr + 40
    tope = h - 118                                # la caja de responder asoma desde aquí
    for px in (34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24):
        hu = _alto_tu(cw - 90, prompt, px - 2) if prompt else 0
        hc = _alto_claude(cw, resp, px) if resp else 0
        he = _alto_entrega(cw - 56, ent, px - 4) if ent else 0
        alto = hu + hc + he
        huecos = (1 if prompt else 0) + (1 if resp else 0) + (1 if ent else 0) + 1
        if alto + huecos * 50 <= tope - top:
            break
    g = max(30, min(84, (tope - top - alto) / huecos))
    y = top + g * 0.8
    tc = t1
    if prompt:
        with L.entra(tc, 0.45, "sube", dy=20, opaco=2.5):
            LC.mensaje_tu(L, xc + 90, y, cw - 90, prompt, px - 2, ini=tc + 0.25,
                          inicial=lam.get("inicial", "A"))
        tc = L.ultimo
        y += hu + g
    if resp:
        _claude(L, xc, y, cw, resp, px, tc, mu.get("frase"))
        tc = L.ultimo
        y += hc + g
    if ent:
        with L.entra(tc - 0.1, 0.5, "sube", dy=24, opaco=2.5):
            _entrega(L, xc + 56, y, cw - 56, ent, px - 4)
        y += he + g
    with L.entra(t1 - 0.2, 0.5, "fade"):
        _caja_respuesta(L, xc - 10, tope, cw + 20)


# ---------------------------------------------------------------- demo_foto

def e_demo_foto(L, lam, ctx):
    """Foto real a sangre arriba con los pasos como etiquetas encima (hechos con palomita, el actual
    blanco y levantado). Sobre el canto de la foto, el prompt del paso que se escribe y la respuesta
    de Claude corrida; abajo la serie, el titular del paso y su línea."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    its = _items(lam)
    n = len(its)
    foco = _foco_de(lam, n, 0)
    it = its[foco]
    mu = _mu(it)
    foto = it.get("foto") or lam.get("foto") or "assets/fotos/libres/05-laptop-cafe-escritorio.jpg"
    corte = round(h * lam.get("alto_foto", 0.48))
    with L.entra(0.0, 0.6, "fade"):
        L.foto_bloque(foto, -6, 0, w + 12, corte, foco=it.get("foco_foto") or lam.get("foco_foto", "xMidYMid"),
                      inicio=LM._ini(lam))
    # etiquetas de los pasos sobre la foto
    for px in (24, 23, 22, 21, 20):
        anchos = [22 + 34 + 12 + ancho(_nombre(i2), "sans", 600 if k == foco else 500, px) + 26
                  for k, i2 in enumerate(its)]
        if sum(anchos) + 12 * (n - 1) <= w - 2 * m or px == 20:
            break
    filas, act = [[]], 0
    for k, a in enumerate(anchos):
        if act + a > w - 2 * m and filas[-1]:
            filas.append([]); act = 0
        filas[-1].append(k); act += a + 12
    yp = m * 0.62
    for fila in filas:
        x = m
        for k in fila:
            a = anchos[k]
            tk = 0.25 + k * 0.1
            with L.entra(tk, 0.4, "sube", dy=-12, opaco=2.5):
                if k == foco:
                    L.caja(x, yp, a, 56, fill=BLANCO, rx=28, sombra="sombra")
                    L.capas.append(f'<circle cx="{x + 39:.1f}" cy="{yp + 28:.1f}" r="17" fill="{TINTA}"/>')
                    L.plano(f"{k + 1}", x + 39, yp + 34.5, "mono", 500, 18, BLANCO, ancla="middle")
                else:
                    L.caja(x, yp, a, 56, fill=BLANCO, rx=28, sombra="sombra2", opacidad=0.84)
                    if k < foco:
                        L.icono("check", x + 26, yp + 15, 26, NARANJA, 3)
                    else:
                        L.capas.append(f'<circle cx="{x + 39:.1f}" cy="{yp + 28:.1f}" r="15" fill="none" '
                                       f'stroke="{MUTED}" stroke-width="2"/>')
                        L.plano(f"{k + 1}", x + 39, yp + 34, "mono", 400, 17, MUTED, ancla="middle")
                L.plano(_nombre(its[k]), x + 68, yp + 36, "sans", 600 if k == foco else 500, px,
                        TINTA if k == foco else MUTED)
            x += a + 12
        yp += 68
    # prompt sobre el canto de la foto y la respuesta de Claude corrida
    cw = w - 2 * m
    prompt, resp = mu.get("prompt", ""), mu.get("respuesta", "")
    lns = envolver_rico(prompt, "sans", 29, cw - 84)
    alto_c = 44 + 29 * 0.8 + 29 * 1.36 * (len(lns) - 1) + 40 + 64 + 26
    y_c = corte - alto_c * 0.55
    tc = 0.6
    n_car = len(" ".join(prompt.split()))
    llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
    clic = llega + 0.12
    with L.entra(tc, 0.55, "sube", dy=40, opaco=2.5):
        hc, boton = LC.caja_prompt(L, m, y_c, cw, prompt, 29, ini=tc + 0.35, presion=L.pulso(clic),
                                   pie=lam.get("modelo", "Claude"))
    L.cursor(boton[0] - 6, boton[1] - 4, 58, llega, sale=True)
    y = y_c + hc + 24
    serie = f'{re.sub(r"[*][*]", "", lam.get("titulo", ""))}  ·  Paso {foco + 1} de {n}'
    paso_t = {"titulo": it["titulo"], "texto": it.get("texto")}
    alto_t = LC._alto_titulo(ctx, paso_t, 66, 48)
    abajo = h - m * 0.95 - _logo_pie(L, ctx, lam)
    # pie: lo que sigue (o que ya está), con filete arriba
    pie_h = 0
    if lam.get("sigue", True):
        pie_h = 96
        yp_ = abajo - 30
        if foco < n - 1:
            nxt = envolver_rico(its[foco + 1]["titulo"], "serif", 32, 10 ** 6)[0]
            nxt_txt = _corta(" ".join(p for p, _ in nxt), "serif", 400, 32, w - 2 * m - 190)
            rot = "Sigue"
        else:
            nxt_txt, rot = f"Los {n} pasos, listos", "Al final"
        with L.entra(1.2, 0.5, "dibuja"):
            L.capas.append(f'<line x1="{m}" y1="{yp_ - 52:.1f}" x2="{w - m}" y2="{yp_ - 52:.1f}" stroke="{TINTA}" '
                           f'stroke-opacity="0.22" stroke-width="1.5"/>')
        with L.entra(1.3, 0.45, "sube", dy=10):
            L.plano(rot, m, yp_, "sans", 600, 24, MUTED)
            L.plano(nxt_txt, m + 104, yp_ + 1, "serif", 400, 32, TINTA)
            xa = m + 104 + ancho(nxt_txt, "serif", 400, 32) + 22
        with L.entra(1.6, 0.4, "dibuja"):
            L.flecha_mano(min(xa, w - m - 70), yp_ - 10, 60, TINTA, 3.4)
        abajo -= pie_h
    if resp:
        rx = m + 70
        for pr in (31, 30, 29, 28, 27, 26, 25, 24):
            rl = envolver_rico(resp, "serif", pr, w - m - rx - 116)
            rh = 44 + pr * 0.85 + pr * 1.34 * (len(rl) - 1) + 40
            if abajo - (y + rh) - alto_t - 70 >= 60:
                break
        with L.entra(clic + 0.15, 0.45, "escala", centro=(w / 2, y + rh / 2)):
            L.caja(rx, y, w - m - rx, rh, rx=24, sombra="sombra2", opacidad=0.97)
            L.logo("claude-glyph.svg", rx + 30, y + 36, 32)
        fr = mu.get("frase")
        if fr:
            for j, (a, b, yy) in enumerate(LC.frase_en(rl, fr, rx + 80, y + 44 + pr * 0.85, "serif", pr, 1.34)):
                with L.entra(clic + 0.9 + j * 0.15, 0.4, "barre", caja=(a - 8, yy - pr, b - a + 18, pr * 1.3)):
                    L.resaltador(a, yy - pr * 0.86, b - a - 5, pr * 1.1, MARCA_RESP)
        with L.palabras(clic + 0.3, por=0.03, dur=0.3):
            L.rico(rl, rx + 80, y + 44 + pr * 0.85, "serif", pr, TINTA, 1.34, tracking=-0.2)
        y += rh
    yt = y + max(60, (abajo - y - alto_t - 50) * 0.55)
    with L.entra(0.1, 0.4, "fade"):
        L.plano(serie, m, yt, "sans", 500, 26, MUTED)
    LC._titulo_izq(L, ctx, paso_t, yt + 28, 66, 48)


# ---------------------------------------------------------------- demo_antes_despues

def e_demo_antes_despues(L, lam, ctx):
    """El paso como una transformación: lo que harías sin pensarlo (hoja atenuada y girada), lo que
    le pides a Claude y lo que sale (tarjeta blanca con la respuesta y el resultado, que se sale por
    la derecha), unidos por flechas a mano. Abajo, el avance de todos los pasos en una línea."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    foco = _foco_de(lam, n, 0)
    it = its[foco]
    mu = _mu(it)
    yb = _titulo(L, ctx, {"titulo": it["titulo"], "texto": it.get("texto")}, 70, 50)
    t1 = L.ultimo
    abajo = h - m * 0.8 - _logo_pie(L, ctx, lam)
    ys = abajo - 74                               # línea de avance
    # ---- avance de los pasos (abajo)
    x1, x2 = m + 34, w - m - 34
    xs = [x1 + k * (x2 - x1) / max(1, n - 1) for k in range(n)]
    claro = _mezcla(TINTA, fondo, 0.72)
    with L.entra(0.1, 0.8, "barre", caja=(m, ys - 30, w - 2 * m, 60)):
        L.linea(x1, ys, x2, ys, claro, 3)
        L.linea(x1, ys, xs[foco], ys, TINTA, 3.2)
    for k, x in enumerate(xs):
        with L.entra(0.2 + k * 0.12, 0.35, "fade"):
            if k < foco:
                L.capas.append(f'<circle cx="{x:.1f}" cy="{ys:.1f}" r="19" fill="{TINTA}"/>')
                L.icono("check", x - 12, ys - 12, 24, BLANCO, 3)
            elif k == foco:
                L.capas.append(f'<circle cx="{x:.1f}" cy="{ys:.1f}" r="25" fill="{BLANCO}" stroke="{TINTA}" stroke-width="3"/>')
                L.capas.append(f'<circle cx="{x:.1f}" cy="{ys:.1f}" r="9" fill="{NARANJA}"/>')
            else:
                L.capas.append(f'<circle cx="{x:.1f}" cy="{ys:.1f}" r="17" fill="{fondo}" stroke="{claro}" stroke-width="3"/>')
            nom = _nombre(its[k])
            act = k == foco
            tw_ = ancho(nom, "sans", 600 if act else 500, 23)
            xc = min(max(x, m + tw_ / 2), w - m - tw_ / 2)
            L.plano(nom, xc, ys + 64, "sans", 600 if act else 500, 23, TINTA if act else MUTED, ancla="middle")
    # ---- zona media: antes y lo que le pides a la izquierda, después a la derecha
    top = yb + 34
    bot = ys - 74
    aw = 404
    gx = m + aw + 44
    vis = w - gx - 40
    gy = top + 34
    gh = bot - gy
    resp, ent = mu.get("respuesta", ""), mu.get("_entrega")
    for pr in (36, 35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23):
        hr = _alto_claude(vis - 34, resp, pr) if resp else 0
        he = _alto_entrega(vis - 34, ent, pr - 3) if ent else 0
        if 110 + hr + (60 + he if ent else 0) + 40 <= gh:
            break
    antes = mu.get("antes", "")
    prompt = mu.get("prompt", "")
    for pa, pp in ((40, 29), (38, 28), (36, 27), (34, 26), (32, 25), (30, 24)):
        al = envolver_rico(antes, "serif-it", pa, aw - 80)
        ah = 74 + pa * 1.42 * len(al) + 90
        pl = envolver_rico(prompt, "sans", pp, aw - 72 - 28)
        ph = 36 + pp * 0.8 + pp * 1.36 * (len(pl) - 1) + 34
        if ah + 140 + ph <= gh:
            break
    ax, ay = m - 6, gy
    py_ = gy + gh - ph
    hoja = _mezcla("#fbf8f1", fondo, 0.3)
    with L.entra(t1 - 0.4, 0.45, "fade"):
        L.plano(lam.get("etiqueta_antes", "Antes"), m, ay - 26, "sans", 600, 25, MUTED)
    with L.entra(t1 - 0.35, 0.55, "sube", dy=30, opaco=2.5):
        L.capas.append(f'<g transform="rotate(-2.5 {ax + aw / 2:.1f} {ay + ah / 2:.1f})">')
        L.caja(ax, ay, aw, ah, fill=hoja, rx=10, sombra="sombra2")
        paso_r = pa * 1.42
        for j in range(int((ah - 60) // paso_r)):
            L.linea(ax + 26, ay + 84 + j * paso_r, ax + aw - 26, ay + 84 + j * paso_r, "#e3ddcf", 1.5)
        L.rico(al, ax + 36, ay + 74, "serif-it", pa, "#77746c", 1.42, tracking=-0.3)
        L.capas.append(f'<ellipse cx="{ax + aw - 84:.1f}" cy="{ay + ah - 46:.1f}" rx="50" ry="26" fill="none" '
                       f'stroke="#9a968c" stroke-width="2.2" transform="rotate(-8 {ax + aw - 84:.1f} {ay + ah - 46:.1f})"/>')
        L.plano("??", ax + aw - 98, ay + ah - 36, "serif-it", 400, 28, "#77746c")
        L.capas.append("</g>")
    # ---- lo que le pides
    with L.entra(t1 + 0.15, 0.5, "sube", dy=20, opaco=2.5):
        L.plano(lam.get("etiqueta_prompt", "Le pides"), m, py_ - 26, "sans", 600, 25, MUTED)
        L.caja(m, py_, aw, ph, rx=24, stroke=LINEA, sw=1.5)
        L.caja(m + 22, py_ + 22, 34, 34, fill=TINTA, rx=17, sombra=None)
        L.plano(lam.get("inicial", "A"), m + 39, py_ + 46, "sans", 600, 18, CREMA, ancla="middle")
    with L.entra(t1 + 0.15, 0.5, "sube", dy=20):
        LC.escribe(L, pl, m + 72, py_ + 36 + pp * 0.8, "sans", pp, TINTA, 1.36, t1 + 0.45)
    tg = L.ultimo
    if py_ - 60 - (ay + ah) >= 90:
        with L.entra(t1 + 0.05, 0.45, "dibuja"):
            L.flecha_curva(ax + 90, ay + ah + 18, m + 48, py_ - 58, TINTA, 3.4, giro=1)
    # ---- después: tarjeta blanca con la respuesta de Claude y lo que entrega
    with L.entra(tg - 0.1, 0.45, "fade"):
        L.plano(lam.get("etiqueta_despues", "Después"), gx + 8, gy - 26, "sans", 600, 25, TINTA)
    with L.entra(tg, 0.6, "sube", dy=50, opaco=2.5):
        L.caja(gx, gy, w - gx + 60, gh, rx=28)
        L.plano("Claude", gx + 40, gy + 54, "sans", 600, 24, TINTA)
        for j in range(3):
            L.capas.append(f'<circle cx="{w - 70 + j * 14:.1f}" cy="{gy + 46:.1f}" r="4" fill="{LINEA}"/>')
        L.linea(gx + 40, gy + 80, w - 40, gy + 80, "#ece9e2", 1.5)
    if resp:
        _claude(L, gx + 34, gy + 112, vis - 34, resp, pr, tg + 0.3, mu.get("frase"), glifo=30)
    if ent:
        with L.entra(L.ultimo - 0.1, 0.5, "sube", dy=16, opaco=2.5):
            _entrega(L, gx + 34, gy + gh - 40 - he, vis - 34, ent, pr - 3, lam.get("rotulo_entrega", "Resultado"))
    with L.entra(tg - 0.2, 0.5, "dibuja"):
        L.flecha_curva(m + aw - 70, py_ - 34, gx - 12, py_ - 170, TINTA, 3.4, giro=-1)


# ---------------------------------------------------------------- demo_anotado

def e_demo_anotado(L, lam, ctx):
    """Todos los pasos en un solo prompt: cada paso es una parte del prompt con su marcatexto pastel
    y, a la derecha, una llave a mano con su número y su nombre. Debajo, la respuesta de Claude con
    la frase clave marcada y, si hay, la ficha «Tip:». Con `foco`, las demás partes se atenúan."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    its = _items(lam)
    n = len(its)
    foco = lam.get("foco")
    yb = _titulo(L, ctx, lam, 72, 52)
    t1 = L.ultimo
    partes = [(_mu(i2).get("parte") or _mu(i2).get("prompt") or re.sub(r"[*][*]", "", i2["titulo"])) for i2 in its]
    cw = 620
    lh, sep = 1.42, 24
    tp = lam.get("tip")
    abajo = h - m * 0.85 - _logo_pie(L, ctx, lam)
    alto_t = LC.alto_tip(w - 2 * m, tp, 27) if tp else 0
    resp = lam.get("respuesta", "")
    rx = m + 64
    rw = w - m * 0.6 - rx
    for px in range(36, 25, -1):
        bloques = [envolver_rico(p, "sans", px, cw - 90) for p in partes]
        ch = 54 + sum(px * lh * len(b) for b in bloques) + sep * (n - 1) + 24 + 64 + 28
        pr = min(31, px - 2)
        hr = (40 + _alto_claude(rw - 40, resp, pr) + 30) if resp else 0
        necesita = ch + (36 + hr if resp else 0) + (40 + alto_t if tp else 0)
        if abajo - yb - necesita >= 90:
            break
    libre = abajo - yb - necesita
    g = max(36, min(90, libre / 3))
    y = yb + g
    x = m
    with L.entra(t1 - 0.4, 0.55, "sube", dy=40, opaco=2.5):
        L.caja(x, y, cw, ch, rx=28, stroke=LINEA, sw=1.5)
        yf = y + ch - 28 - 52
        L.capas.append(f'<circle cx="{x + 66:.1f}" cy="{yf + 26:.1f}" r="24" fill="none" stroke="{LINEA}" stroke-width="2"/>')
        L.camino(f"M{x + 66:.1f} {yf + 15:.1f} V{yf + 37:.1f} M{x + 55:.1f} {yf + 26:.1f} H{x + 77:.1f}", MUTED, 2.6)
        L.plano(lam.get("modelo", "Claude"), x + cw - 44 - 52 - 22, yf + 34, "sans", 500, 23, MUTED, ancla="end")
        LC.boton_enviar(L, x + cw - 44 - 52, yf, 52)
    yy = y + 54 + px * 0.8
    colores = ["salvia", "azul", "lavanda", "arena", "rosa"]
    bx = x + cw + 16
    lw = w - 24 - (bx + 46)
    for k, (it, b) in enumerate(zip(its, bloques)):
        col = LC.MARCAS[colores[k % 5]]
        apag = foco is not None and k != foco
        if apag:
            col = _mezcla(col, BLANCO, 0.55)
        tk = t1 + k * 0.45
        y_ini = yy - px * 0.82
        for j, ln in enumerate(b):
            wl = ancho_linea(ln, "sans", px)
            yl = yy + j * px * lh
            with L.entra(tk + 0.25 + j * 0.1, 0.35, "barre", caja=(x + 38, yl - px * 0.95, wl + 18, px * 1.3)):
                L.resaltador(x + 40, yl - px * 0.9, wl + 6, px * 1.18, col)
        with L.entra(tk, 0.4, "fade"):
            L.rico(b, x + 45, yy, "sans", px, MUTED if apag else TINTA, lh, tracking=0)
        y_fin = yy + (len(b) - 1) * px * lh + px * 0.3
        with L.entra(tk + 0.3, 0.4, "dibuja"):
            LC.llave(L, bx, y_ini, y_fin, _mezcla(TINTA, BLANCO, 0.5) if apag else TINTA, 3)
        # etiqueta: número y el titular del paso (serif, con su palabra en negrita)
        for pe in (27, 26, 25, 24, 23, 22):
            nom = envolver_rico(it["titulo"], "serif", pe, lw)
            if len(nom) <= 3 and 30 + 10 + pe * 1.14 * len(nom) <= max(px * lh * len(b) + sep, 96):
                break
        ym = (y_ini + y_fin) / 2
        bloque_h = 30 + 10 + pe * 1.14 * len(nom) - pe * 0.3
        yc = ym - bloque_h / 2
        with L.entra(tk + 0.5, 0.35, "sube", dy=8):
            lleno = foco is None or k == foco
            L.caja(bx + 46, yc, 48, 30, fill=TINTA if lleno else "none", rx=15, sombra=None,
                   stroke=None if lleno else MUTED, sw=2)
            L.plano(f"{k + 1:02d}", bx + 70, yc + 21.5, "mono", 500, 17, BLANCO if lleno else MUTED, ancla="middle")
            L.rico(nom, bx + 46, yc + 30 + 10 + pe * 0.8, "serif", pe, MUTED if apag else TINTA, 1.14,
                   tracking=-0.3)
        yy += px * lh * len(b) + sep
    tf = t1 + n * 0.45 + 0.4
    y2 = y + ch + 36
    if resp:
        with L.entra(tf, 0.5, "sube", dy=24, opaco=2.5):
            L.caja(rx, y2, w - rx + 60, hr, rx=26, sombra="sombra2")
        _claude(L, rx + 30, y2 + 40, rw - 40, resp, pr, tf + 0.2, lam.get("frase"), glifo=32)
        y2 += hr
    if tp:
        with L.entra(L.fin_anim - 0.2, 0.5, "sube"):
            LC.tip(L, m, max(y2 + 40, abajo - alto_t), w - 2 * m, tp, 27)


# ---------------------------------------------------------------- demo_pila

def e_demo_pila(L, lam, ctx):
    """El paso actual en una tarjeta grande con su conversación (prompt que se escribe y respuesta
    de Claude) y, detrás, los pasos que vienen como tarjetas más chicas que asoman por arriba con su
    número y su titular. Los pasos hechos van en una fila de palomitas bajo el titular."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    fondo = _fondo(L)
    its = _items(lam)
    n = len(its)
    foco = _foco_de(lam, n, 0)
    it = its[foco]
    mu = _mu(it)
    yb = _titulo(L, ctx, lam, 74, 54)
    t1 = L.ultimo
    pend = list(range(foco + 1, n))[:3]
    hechos = list(range(0, foco))
    asoman = pend if pend else hechos[::-1][:3]
    y = yb + 30
    if hechos and pend:
        x = m
        with L.entra(t1 - 0.2, 0.4, "fade"):
            L.plano("Listo:", x, y + 34, "sans", 600, 24, MUTED)
        x += ancho("Listo:", "sans", 600, 24) + 16
        for j, k in enumerate(hechos):
            nom = _nombre(its[k])
            bw = 20 + 26 + 10 + ancho(nom, "sans", 500, 23) + 22
            with L.entra(t1 - 0.1 + j * 0.1, 0.4, "sube", dy=8):
                L.caja(x, y, bw, 48, fill="none", rx=24, sombra=None, stroke=_mezcla(TINTA, fondo, 0.6), sw=2)
                L.icono("check", x + 16, y + 11, 26, NARANJA, 3)
                L.plano(nom, x + 56, y + 32, "sans", 500, 23, MUTED)
            x += bw + 10
        y += 48
    PEEK = 80
    fx = m * 0.55
    fw = w - 2 * fx
    pad = 52
    tw = fw - 2 * pad
    prompt, resp, ent = mu.get("prompt", ""), mu.get("respuesta", ""), mu.get("_entrega")
    fy = y + 40 + PEEK * len(asoman)
    abajo = h - 44
    for pt, px in ((62, 31), (60, 30), (58, 30), (56, 29), (54, 28), (52, 28), (50, 27), (48, 26), (46, 26),
                   (44, 25), (42, 24)):
        tl = envolver_rico(it["titulo"], "serif", pt, tw)
        xl = _texto_lineas(it, px, tw)
        a_tit = 34 + 46 + 44 + pt * 0.8 + pt * 1.1 * (len(tl) - 1) + (24 + px * 1.36 * len(xl) - px * 0.3 if xl else 0)
        hu = _alto_tu(tw - 60, prompt, px - 2) if prompt else 0
        hc = _alto_claude(tw, resp, px) if resp else 0
        he = _alto_entrega(tw - 56, ent, px - 4) if ent else 0
        huecos = 2 + (1 if resp else 0) + (1 if ent else 0)
        cuerpo = a_tit + hu + hc + he
        if fy + cuerpo + huecos * 30 <= abajo:
            break
    g = max(30, min(60, (abajo - fy - cuerpo) / huecos))
    t = t1 - 0.1
    # tarjetas que asoman detrás (de la más lejana a la más cercana)
    for d in range(len(asoman), 0, -1):
        k = asoman[d - 1]
        it2 = its[k]
        cx_, cy_ = fx + 26 * d, fy - PEEK * d
        cw_ = fw - 52 * d
        fill = _mezcla(BLANCO, fondo, 0.12 + 0.2 * d)
        with L.entra(t + (len(asoman) - d) * 0.15, 0.45, "sube", dy=-24, opaco=2.5):
            L.caja(cx_, cy_, cw_, PEEK + 120, fill=fill, rx=28, sombra="sombra2")
            hecho = k < foco
            if hecho:
                L.icono("check", cx_ + 34, cy_ + 22, 30, NARANJA, 3)
            else:
                L.caja(cx_ + 32, cy_ + 21, 56, 36, fill="none", rx=18, sombra=None, stroke=MUTED, sw=2)
                L.plano(f"{k + 1:02d}", cx_ + 60, cy_ + 46, "mono", 500, 19, MUTED, ancla="middle")
            px_t = 30
            rot = ("Sigue" if d == 1 else "Después") if not hecho else "Hecho"
            rw_ = ancho(rot, "sans", 500, 22)
            tit = envolver_rico(it2["titulo"], "serif", px_t, 10 ** 6)[0]
            txt = _corta(" ".join(p for p, _ in tit), "serif", 400, px_t, cw_ - 110 - rw_ - 70)
            L.plano(txt, cx_ + 108, cy_ + 49, "serif", 400, px_t, _mezcla(TINTA, fill, 0.15 + 0.12 * d))
            L.plano(rot, cx_ + cw_ - 34, cy_ + 47, "sans", 500, 22, GRIS_UI, ancla="end")
    # tarjeta del paso actual
    tf = t + len(asoman) * 0.15 + 0.1
    with L.entra(tf, 0.6, "sube", dy=60, opaco=2.5):
        L.caja(fx, fy, fw, h - fy + 80, rx=32)
        L.caja(fx + pad, fy + 34, 72, 46, fill=NARANJA, rx=23, sombra=None)
        L.plano(f"{foco + 1:02d}", fx + pad + 36, fy + 64, "mono", 500, 23, BLANCO, ancla="middle")
        L.plano(lam.get("rotulo_paso", "Paso {k} de {n}").format(k=foco + 1, n=n), fx + pad + 92, fy + 65,
                "sans", 500, 25, MUTED)
        for j in range(3):
            L.capas.append(f'<circle cx="{fx + fw - 80 + j * 16:.1f}" cy="{fy + 57:.1f}" r="4" fill="{LINEA}"/>')
        yt = fy + 34 + 46 + 44 + pt * 0.8
        L.rico(tl, fx + pad, yt, "serif", pt, TINTA, 1.1, tracking=-0.6)
        if xl:
            L.rico(xl, fx + pad + 2, yt + pt * 1.1 * (len(tl) - 1) + 24 + px * 0.95, "sans", px, MUTED, 1.36, tracking=0)
    with L.entra(tf + 0.45, 0.45, "dibuja"):
        _subraya_negrita(L, tl, fx + pad, yt, "serif", pt, 1.1, NARANJA, 4.5)
    y = fy + a_tit + g * 0.5
    with L.entra(tf + 0.4, 0.4, "dibuja"):
        L.linea(fx + pad, y, fx + fw - pad, y, "#ece9e2", 1.5)
    y += g * 0.5 + 6
    tc = tf + 0.5
    if prompt:
        with L.entra(tc, 0.45, "sube", dy=16, opaco=2.5):
            LC.mensaje_tu(L, fx + pad + 60, y, tw - 60, prompt, px - 2, ini=tc + 0.2, inicial=lam.get("inicial", "A"))
        tc = L.ultimo
        y += hu + g
    if resp:
        _claude(L, fx + pad, y, tw, resp, px, tc, mu.get("frase"))
        tc = L.ultimo
        y += hc + g
    if ent:
        with L.entra(tc - 0.1, 0.5, "sube", dy=20, opaco=2.5):
            _entrega(L, fx + pad + 56, y, tw - 56, ent, px - 4)


ESTILOS = {"demo": e_demo, "nodos": e_nodos, "diagonal": e_diagonal, "tareas": e_tareas, "tarjetas": e_tarjetas,
           "demo_ventana": e_demo_ventana, "demo_foto": e_demo_foto, "demo_antes_despues": e_demo_antes_despues,
           "demo_anotado": e_demo_anotado, "demo_pila": e_demo_pila}


def pasos_estilo(L, lam, ctx):
    e = lam["estilo"]
    if e not in ESTILOS:
        raise SystemExit(f"Lámina pasos: estilo «{e}» desconocido ({', '.join(ESTILOS)}).")
    ESTILOS[e](L, lam, ctx)
