#!/usr/bin/env python3
"""Compone una pieza de ClaudeTec a partir de un encargo en JSON.

    python3 scripts/componer.py encargo.json salida.png

El encargo elige una de seis plantillas (portada, ficha, dato, cita, evento,
cierre) y llena sus huecos. El modelo escribe el texto y elige la foto; la
plantilla pone tamaños, márgenes, colores y posiciones. Esa división es el
punto: lo que antes se improvisaba en cada pieza ahora es fijo.

Sale un PNG y, junto a él, el SVG editable. No necesita navegador: el SVG se
rasteriza con resvg (pip install resvg-py pillow).
"""
import base64, json, os, re, sys
from html import escape
from PIL import Image, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(RAIZ, "assets", "fonts")

# Tokens medidos en las publicaciones de Claude (ver references/patrones-claude.md)
CREMA = "#faf9f5"
TINTA = "#141413"
BANDA = "#1b1a18"
MUTED = "#6f6d66"        # texto secundario sobre crema
MUTED_OSC = "#a9a69d"    # texto secundario sobre oscuro
LINEA = "#dcd9cf"        # filetes sobre crema
LINEA_OSC = "#3b3a36"    # filetes sobre oscuro
SALVIA = "#cdd4c1"       # resalte principal de una tabla o dato
CIELO = "#c8d7e5"        # resalte secundario
NARANJA = "#d97757"      # solo logo y, como mucho, un punto

SERIF = "Claudetec Serif"   # Newsreader (OFL), renombrada para el render
SANS = "Claudetec Sans"     # DM Sans (OFL), renombrada para el render
ARCH = {
    ("serif", 400): "newsreader-latin-400-normal.ttf",
    ("serif", 500): "newsreader-latin-500-normal.ttf",
    ("serif", 600): "newsreader-latin-600-normal.ttf",
    ("serif-it", 400): "newsreader-latin-400-italic.ttf",
    ("sans", 400): "dm-sans-latin-400-normal.ttf",
    ("sans", 500): "dm-sans-latin-500-normal.ttf",
    ("sans", 600): "dm-sans-latin-600-normal.ttf",
    ("sans-it", 400): "dm-sans-latin-400-italic.ttf",
}
FORMATOS = {"post": (1080, 1350), "story": (1080, 1920), "cuadrado": (1080, 1080)}


def fuente(fam, peso, px):
    return ImageFont.truetype(os.path.join(F, ARCH[(fam, peso)]), px)


def envolver(texto, fam, peso, px, ancho):
    f = fuente(fam, peso, px)
    lineas = []
    for parrafo in texto.split("\n"):
        actual = ""
        for palabra in parrafo.split():
            prueba = (actual + " " + palabra).strip()
            if f.getlength(prueba) <= ancho or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    return lineas


def ajustar(texto, fam, peso, ancho, max_lineas, px_max, px_min):
    """El tamaño más grande que cabe en max_lineas. Llena el hueco en vez de dejarlo."""
    for px in range(px_max, px_min - 1, -2):
        ls = envolver(texto, fam, peso, px, ancho)
        if len(ls) <= max_lineas:
            return px, ls
    return px_min, envolver(texto, fam, peso, px_min, ancho)


class Lienzo:
    def __init__(self, w, h, fondo):
        self.w, self.h = w, h
        self.capas = [f'<rect width="{w}" height="{h}" fill="{fondo}"/>']

    def rect(self, x, y, w, h, color, rx=0):
        self.capas.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}"/>')

    def linea(self, x1, y1, x2, y2, color, grosor=1.5):
        self.capas.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{grosor}"/>')

    def foto(self, ruta, x, y, w, h):
        ruta = ruta if os.path.isabs(ruta) else os.path.join(RAIZ, ruta)
        with open(ruta, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode()
        tipo = "png" if ruta.lower().endswith(".png") else "jpeg"
        cid = f"c{len(self.capas)}"
        self.capas.append(
            f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
            f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
            f'clip-path="url(#{cid})" href="data:image/{tipo};base64,{b64}"/>')

    def logo(self, nombre, x, y, ancho, ancla="start"):
        ruta = os.path.join(RAIZ, "assets", "logos", nombre)
        svg = open(ruta, encoding="utf-8").read()
        m = re.search(r'viewBox="([\d.\s-]+)"', svg)
        vb = [float(v) for v in m.group(1).split()]
        alto = ancho * vb[3] / vb[2]
        if ancla == "middle":
            x = x - ancho / 2
        b64 = base64.b64encode(svg.encode()).decode()
        self.capas.append(f'<image x="{x}" y="{y}" width="{ancho}" height="{alto}" '
                          f'href="data:image/svg+xml;base64,{b64}"/>')
        return alto

    def texto(self, lineas, x, y, fam, peso, px, color, interlinea=1.15, ancla="start", tracking=0):
        nombre = SERIF if fam.startswith("serif") else SANS
        estilo = "italic" if fam.endswith("-it") else "normal"
        sal = int(px * interlinea)
        tsp = "".join(f'<tspan x="{x}" dy="{0 if i == 0 else sal}">{escape(l)}</tspan>' for i, l in enumerate(lineas))
        ls = f' letter-spacing="{tracking}"' if tracking else ""
        self.capas.append(f'<text x="{x}" y="{y}" font-family="{nombre}" font-weight="{peso}" font-style="{estilo}" '
                          f'font-size="{px}" fill="{color}" text-anchor="{ancla}"{ls}>{tsp}</text>')
        return y + sal * (len(lineas) - 1)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">' + "".join(self.capas) + "</svg>")


def margen(w):
    return round(w * 0.072)


# ---------------------------------------------------------------- plantillas

def portada(e, w, h):
    """Bloque oscuro arriba con titular serif centrado; foto a sangre abajo.
    Opcional: una tira vertical de una segunda foto a la izquierda."""
    L = Lienzo(w, h, TINTA)
    tira = round(w * 0.16) if e.get("foto2") else 0
    cx = tira + (w - tira) / 2
    ancho_txt = (w - tira) - 2 * margen(w)
    y = round(h * 0.075)
    px, ls = ajustar(e["titular"], "serif", 600, ancho_txt, 3, 104, 64)
    sp, sl = (ajustar(e["subtitulo"], "sans", 400, ancho_txt, 2, 36, 28) if e.get("subtitulo") else (0, []))
    alto_logo = 300 * 846 / 5603
    fin_txt = y + alto_logo + round(h * 0.07) + px * 0.8 + px * 1.06 * (len(ls) - 1) + (sp * 1.9 + sp * 1.3 * (len(sl) - 1) if sl else 0)
    corte = round(max(h * e.get("corte", 0.46), fin_txt + margen(w) * 1.1))
    L.foto(e["foto"], tira, corte, w - tira, h - corte)
    if tira:
        L.foto(e["foto2"], 0, 0, tira, h)
    L.logo("claudetec--claro.svg", cx, y, 300, "middle")
    y_tit = y + alto_logo + round(h * 0.07) + px * 0.8
    yf = L.texto(ls, cx, y_tit, "serif", 600, px, CREMA, 1.06, "middle", -0.5)
    if sl:
        L.texto(sl, cx, yf + sp * 1.9, "sans", 400, sp, MUTED_OSC, 1.3, "middle")
    return L


def ficha(e, w, h):
    """Foto o captura arriba (~78%), banda oscura abajo con descripción, autor y tip."""
    L = Lienzo(w, h, BANDA)
    m = margen(w)
    ancho = w - 2 * m
    dp, dl = ajustar(e["texto"], "sans", 500, ancho, 3, 38, 30)
    tip = e.get("tip")
    tl = envolver(tip, "sans", 400, 30, ancho - 60) if tip else []
    alto_banda = round(m * 0.85 + len(dl) * dp * 1.28 + 50 + (60 + len(tl) * 39 if tip else 0) + m * 0.7)
    alto_foto = h - alto_banda
    L.foto(e["foto"], 0, 0, w, alto_foto)
    if e.get("nota"):
        f = fuente("sans", 400, 24)
        nw = f.getlength(e["nota"]) + 44
        L.rect(w / 2 - nw / 2, alto_foto - 78, nw, 44, "rgba(20,20,19,0.55)", 22)
        L.texto([e["nota"]], w / 2, alto_foto - 48, "sans", 400, 24, CREMA, ancla="middle")
    y = alto_foto + m * 0.85 + dp * 0.8
    y = L.texto(dl, m, y, "sans", 500, dp, CREMA, 1.28)
    if e.get("autor"):
        y += 52
        L.capas.append(f'<text x="{m}" y="{y}" font-family="{SANS}" font-size="30" fill="{MUTED_OSC}">Por '
                       f'<tspan font-weight="600" fill="{CREMA}">{escape(e["autor"])}</tspan></text>')
    if tip:
        y += 34
        L.linea(m, y, w - m, y, LINEA_OSC, 2)
        y += 52
        L.capas.append(f'<text x="{m}" y="{y}" font-family="{SANS}" font-size="30" font-weight="600" fill="{CREMA}">Tip:</text>')
        L.texto(tl, m + 62, y, "sans", 400, 30, MUTED_OSC, 1.3)
    return L


def dato(e, w, h):
    """Crema. Titular serif, entradilla sans y una lista de datos con filetes finos.
    Con un solo valor por fila, el número va grande en serif a la derecha (lista de cifras).
    Con varias columnas es una tabla; una columna puede ir resaltada en salvia, nunca en naranja."""
    L = Lienzo(w, h, CREMA)
    m = margen(w)
    ancho = w - 2 * m
    filas = e["filas"]
    cols = e.get("columnas", [])
    ncol = max(len(f.get("valores", [])) for f in filas) if filas else 0
    cifras = ncol == 1 and not cols
    px, ls = ajustar(e["titular"], "serif", 600, ancho, 3, 92, 56)
    y = m + px * 0.82
    y = L.texto(ls, m, y, "serif", 600, px, TINTA, 1.04, tracking=-0.5)
    if e.get("entradilla"):
        el = envolver(e["entradilla"], "sans", 400, 32, ancho)
        y = L.texto(el, m, y + 66, "sans", 400, 32, MUTED, 1.35)
    pie_y = h - m
    alto_logo = 34
    y_tabla = y + 64
    y_fin = pie_y - alto_logo - 56 - (44 if e.get("fuente") else 0)
    cab = 60 if cols else 0
    alto_fila = max(84, min(190, (y_fin - y_tabla - cab) / max(1, len(filas))))
    if cifras:
        vpx = min(96, int(alto_fila * 0.62))
        ancho_val = max(fuente("serif", 600, vpx).getlength(f["valores"][0]) for f in filas) + 40
        ancho_et = ancho - ancho_val
    else:
        ancho_et = ancho * (0.42 if ncol else 1)
        ancho_val = (ancho - ancho_et) / max(1, ncol)
    resalte = e.get("resaltar_columna")
    resalte_fila = e.get("resaltar_fila")
    if resalte is not None and not cifras:
        rx = m + ancho_et + resalte * ancho_val
        L.rect(rx, y_tabla, ancho_val, cab + alto_fila * len(filas), SALVIA)
    if cols:
        for j, c in enumerate(cols):
            L.texto([c], m + ancho_et + j * ancho_val + 18, y_tabla + 40, "sans", 600, 28, TINTA)
        L.linea(m, y_tabla + cab, w - m, y_tabla + cab, TINTA, 2)
    else:
        L.linea(m, y_tabla, w - m, y_tabla, TINTA, 2)
    yy = y_tabla + cab
    for i, f in enumerate(filas):
        if resalte_fila == i:
            L.rect(m - 18, yy, ancho + 36, alto_fila, SALVIA)
        base = yy + alto_fila / 2
        el = envolver(f["etiqueta"], "sans", 500, 32, ancho_et - 30)
        if f.get("sub"):
            L.texto(el, m, base - 6 - 20 * (len(el) - 1), "sans", 600, 32, TINTA, 1.25)
            L.texto([f["sub"]], m, base + 32, "sans", 400, 24, MUTED)
        else:
            L.texto(el, m, base + 11 - 20 * (len(el) - 1), "sans", 500, 32, TINTA, 1.25)
        for j, v in enumerate(f.get("valores", [])):
            if cifras:
                L.texto([v], w - m, base + vpx * 0.34, "serif", 600, vpx, TINTA, ancla="end", tracking=-0.5)
            else:
                fuerte = resalte == j
                L.texto([v], m + ancho_et + j * ancho_val + 18, base + 11, "sans", 600 if fuerte else 400, 32, TINTA)
        yy += alto_fila
        L.linea(m, yy, w - m, yy, LINEA, 1.5)
    if e.get("fuente"):
        L.texto([e["fuente"]], m, pie_y - alto_logo - 34, "sans", 400, 22, MUTED)
    L.logo("claudetec.svg", m, pie_y - alto_logo, 230)
    return L

def cita(e, w, h):
    """Crema. Cita en serif grande que llena el lienzo, atribución en sans.
    Opcional: foto a sangre arriba. Sin comillas decorativas gigantes."""
    L = Lienzo(w, h, CREMA)
    m = margen(w)
    ancho = w - 2 * m
    y0 = m * 1.2
    if e.get("foto"):
        alto_f = round(h * 0.40)
        L.foto(e["foto"], 0, 0, w, alto_f)
        y0 = alto_f + m
    pie = 34 + m + 150
    disponible = h - y0 - pie
    texto = "“" + e["cita"] + "”"
    for px in range(118, 44, -2):
        ls = envolver(texto, "serif", 400, px, ancho)
        if len(ls) * px * 1.14 <= disponible:
            break
    y = y0 + px * 0.82
    y = L.texto(ls, m, y, "serif", 400, px, TINTA, 1.14, tracking=-0.4)
    y += 96
    L.texto([e["autor"]], m, y, "sans", 600, 32, TINTA)
    if e.get("rol"):
        L.texto([e["rol"]], m, y + 42, "sans", 400, 28, MUTED)
    L.logo("claudetec.svg", m, h - m - 34, 230)
    return L

def evento(e, w, h):
    """Foto a sangre arriba (toca tres bordes) con el logo del grupo en una pestaña
    crema encima: el logo queda arriba y es el más grande, como pide el Tec. Abajo,
    titular serif, bajada y datos con filetes. En story la foto también cubre la
    zona segura superior y una segunda franja de foto llena la inferior."""
    L = Lienzo(w, h, CREMA)
    m = margen(w)
    ancho = w - 2 * m
    story = h > 1600
    top = 250 if story else 0
    abajo = 320 if story else 0
    tmax = 112 if story else 88
    dpx = 34 if story else 30
    px, ls = ajustar(e["titular"], "serif", 600, ancho, 3, tmax, 58)
    bl = envolver(e.get("bajada", ""), "sans", 400, dpx, ancho) if e.get("bajada") else []
    filas = [(et, envolver(v, "sans", 600, dpx, ancho * 0.66)) for et, v in e["datos"]]
    alto_txt = (m * 0.95 + px * 0.75 + px * 1.04 * (len(ls) - 1) + (dpx * 1.9 + dpx * 1.35 * (len(bl) - 1) if bl else 0)
                + 46 + sum(dpx * 1.7 + dpx * 1.32 * len(vl) + 18 for _, vl in filas) + m * 0.8)
    alto_foto = round(h - abajo - alto_txt)
    L.foto(e["foto"], 0, 0, w, alto_foto)
    if story:
        L.foto(e.get("foto2", e["foto"]), 0, h - abajo, w, abajo)
    # pestaña con el logo
    cab = round(m * 1.9)
    ancho_tab = m + 300 + m * 0.7
    L.rect(0, top, ancho_tab, cab, CREMA)
    L.logo("claudetec.svg", m, top + (cab - 46) / 2, 300)
    if e.get("life"):
        ruta = e["life"] if os.path.isabs(e["life"]) else os.path.join(RAIZ, e["life"])
        with open(ruta, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode()
        L.rect(w - m - 190 - m * 0.7, top, 190 + m * 1.7, cab, CREMA)
        L.capas.append(f'<image x="{w - m - 190}" y="{top + (cab - 60) / 2}" width="190" height="60" '
                       f'preserveAspectRatio="xMaxYMid meet" href="data:image/png;base64,{b64}"/>')
    y = alto_foto + m * 0.95
    y = L.texto(ls, m, y + px * 0.75, "serif", 600, px, TINTA, 1.04, tracking=-0.5)
    if bl:
        y = L.texto(bl, m, y + dpx * 1.9, "sans", 400, dpx, MUTED, 1.35)
    y += 46
    for et, vl in filas:
        L.linea(m, y, w - m, y, LINEA, 1.5)
        L.texto([et], m, y + dpx * 1.7, "sans", 400, dpx - 2, MUTED)
        L.texto(vl, m + ancho * 0.32, y + dpx * 1.7, "sans", 600, dpx, TINTA, 1.32)
        y += dpx * 1.7 + dpx * 1.32 * len(vl) + 18
    L.linea(m, y, w - m, y, LINEA, 1.5)
    return L

def cierre(e, w, h):
    """Foto a sangre arriba; abajo, oscuro con el logo claro, una frase serif y el contacto.
    El aviso de grupo independiente va aquí y solo aquí."""
    L = Lienzo(w, h, TINTA)
    m = margen(w)
    px, ls = ajustar(e["frase"], "serif", 500, w - 2 * m, 2, 92, 60)
    al = envolver(e.get("aviso", ""), "sans", 400, 22, w - 2 * m) if e.get("aviso") else []
    alto_bloque = m + 56 + 70 + px * 1.06 * len(ls) + 60 + 40 + (22 * 1.3 * len(al) + 40 if al else 0) + m
    corte = round(h - alto_bloque)
    if e.get("foto"):
        L.foto(e["foto"], 0, 0, w, corte)
    y = corte + m
    L.logo("claudetec--claro.svg", m, y, 330)
    y = L.texto(ls, m, y + 56 + 70 + px * 0.6, "serif", 500, px, CREMA, 1.06, tracking=-0.4)
    L.texto([e["contacto"]], m, y + 70, "sans", 500, 32, MUTED_OSC)
    if al:
        L.texto(al, m, h - m - 22 * 1.3 * (len(al) - 1), "sans", 400, 22, "#7b7972", 1.3)
    return L

PLANTILLAS = {"portada": portada, "ficha": ficha, "dato": dato, "cita": cita, "evento": evento, "cierre": cierre}


def componer(encargo, salida):
    import resvg_py
    w, h = FORMATOS[encargo.get("formato", "post")]
    L = PLANTILLAS[encargo["tipo"]](encargo, w, h)
    svg = L.svg()
    base = os.path.splitext(salida)[0]
    with open(base + ".svg", "w", encoding="utf-8") as fh:
        fh.write(svg)
    # Ojo: skip_system_fonts=True deja el texto en blanco en resvg-py; se cargan por carpeta.
    png = resvg_py.svg_to_bytes(svg_string=svg, font_dirs=[F])
    with open(salida, "wb") as fh:
        fh.write(bytes(png))
    return salida


if __name__ == "__main__":
    enc = json.load(open(sys.argv[1], encoding="utf-8"))
    print(componer(enc, sys.argv[2]))
