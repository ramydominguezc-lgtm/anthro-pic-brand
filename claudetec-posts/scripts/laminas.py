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
from contextlib import contextmanager
from html import escape
from PIL import ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from componer import (RAIZ, F, CREMA, TINTA, MUTED, LINEA, SALVIA, NARANJA, FORMATOS,
                      Lienzo, margen)
from movimiento import EASE, SUAVE, FUNDIDO_FINAL, clamp, prog, largo_trazo, tramo_en_x
import medios
from medios import es_video
import pixelanim

# ---------------------------------------------------------------- tokens

FONDOS = {                      # medidos en los carruseles de Claude (tanda2.md)
    "greige": "#e3dad0",        # Notion skills
    "arcilla": "#ebc9b9",       # Elegir modelo
    "lavanda": "#cdcada",
    "salvia": "#bcd3cb",
    "marfil": "#f8f6f1",
    "azul": "#c5d3de",
    "crema": CREMA,
    "figura": "#e8e5dc",        # marco greige de las figuras de anthropic.com (2026)
    "melocoton": "#fae1b9",     # fondo del grafo de atribución (interpretabilidad)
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


_FOTOS = {}


def _foto_recortada(ruta, w, h, foco, z, cx, cy, im=None, borroso=0):
    """La foto como la pinta preserveAspectRatio="<foco> slice" en un hueco de w x h, acercada
    z veces alrededor de (cx, cy) del hueco. Devuelve un JPEG en base64 del tamaño del hueco.
    `im` (un cuadro de video) reemplaza al archivo; `borroso` desenfoca (fondo de video)."""
    import io
    from PIL import Image, ImageFilter
    if im is None:
        if ruta not in _FOTOS:
            _FOTOS[ruta] = Image.open(ruta).convert("RGB")
        im = _FOTOS[ruta]
    iw, ih = im.size
    W, H = max(1, round(w)), max(1, round(h))
    k = max(W / iw, H / ih)
    ax = {"xMin": 0, "xMid": 0.5, "xMax": 1}[foco[:4]]
    ay = {"YMin": 0, "YMid": 0.5, "YMax": 1}[foco[4:8]]
    ox, oy = (W - iw * k) * ax, (H - ih * k) * ay
    caja = ((cx - cx / z - ox) / k, (cy - cy / z - oy) / k,
            (cx + (W - cx) / z - ox) / k, (cy + (H - cy) / z - oy) / k)
    caja = (max(0.0, caja[0]), max(0.0, caja[1]), min(float(iw), caja[2]), min(float(ih), caja[3]))
    out = im.resize((W, H), Image.BICUBIC, box=caja)
    if borroso:
        out = out.filter(ImageFilter.GaussianBlur(borroso))
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


class Fijo(str):
    """Capa que no se anima ni se funde (se escribe igual que un str normal)."""


class Lam(Lienzo):
    """Lienzo con texto rico, sombras, desenfoque, iconos y trazos a mano."""

    def __init__(self, w, h, fondo, t=None, total=None):
        super().__init__(w, h, fondo)
        # Movimiento: t es el segundo del clip; None = lámina fija (el estado final).
        # Con t=None ninguna de las ayudas de movimiento cambia el SVG.
        self.t, self.total = t, total
        self.fin_anim = 0.0          # cuándo termina la última entrada
        self.ultimo = 0.0            # fin de la última entrada que se marcó
        self.fondo_n = 1             # capas de fondo: no se animan ni se funden al final
        self._pal = None             # aparición palabra por palabra en curso
        self._uid = 0
        self.fondo_movil = False     # fondo de video: no se puede rasterizar una sola vez
        # Para colocar a Clawd: cantos de tarjetas o fotos donde se puede parar (x1, x2, y),
        # del principal al secundario, y la píldora de fecha (x, y, w, h).
        self.repisas = []
        self.fecha = None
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
                op = self._op_palabra()
                fo = f' fill-opacity="{op:.3f}"' if op < 1 else ""
                partes.append(f'<tspan font-weight="{peso_neg if n else peso}"{fo}>{t}</tspan>')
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

    def foto_bloque(self, ruta, x, y, w, h, rx=0, desenfoque=False, sombra=False, foco="xMidYMid",
                    inicio=0.0, acercar=0.035, t_medio=None):
        """Foto o video recortado a un hueco con esquinas redondas. Un video (.mp4, .mov, .webm)
        sale en la lámina fija como su cuadro de `inicio` + 1 s y en la animada corre en su
        lugar desde `inicio`. `t_medio`: segundo de la lámina en que el video empieza a correr
        (por defecto 0; un mosaico puede arrancar cada pieza cuando aparece)."""
        if pixelanim.es_animacion(ruta):
            return self.anim_bloque(ruta, x, y, w, h, rx=rx, sombra=sombra, foco=foco, t_medio=t_medio)
        ruta = medios.ruta_abs(ruta)
        video = es_video(ruta)
        if video:
            b64, tipo = medios.poster_b64(ruta, float(inicio or 0)), "jpeg"
        else:
            b64 = base64.b64encode(open(ruta, "rb").read()).decode()
            tipo = "png" if ruta.lower().endswith(".png") else "jpeg"
        cid = f"k{len(self.capas)}" if self.t is None else self._id("k")
        if sombra:
            self.caja(x, y, w, h, fill="#000", rx=rx, sombra="sombra" if sombra is True else sombra)
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>')
        filtro = ' filter="url(#borroso)"' if desenfoque else ""
        pad = 60 if desenfoque else 0
        if self.t is not None and self.total and (video or not desenfoque):
            # acercamiento lento de 3.5 % durante todo el clip (la lámina fija es el cuadro 0).
            # El recorte y la escala se hacen aquí con PIL al tamaño exacto del hueco: resvg
            # tarda ~1 s por cuadro si tiene que escalar la foto él mismo.
            im = None
            if video:
                # el video ya se mueve: no se acerca; el fondo de video se desenfoca aquí, por cuadro
                im = medios.cuadro_en(ruta, self.t - (t_medio or 0.0), float(inicio or 0))
                z = 1.0
            else:
                z = 1 + acercar * clamp(self.t / self.total)
            if desenfoque:
                self.fondo_movil = True
                b64 = _foto_recortada(ruta, w + 2 * pad, h + 2 * pad, foco, 1.0, (w + 2 * pad) / 2,
                                      (h + 2 * pad) / 2, im=im, borroso=22)
                self.capas.append(f'<g clip-path="url(#{cid})"><image x="{x - pad}" y="{y - pad}" '
                                  f'width="{w + 2 * pad}" height="{h + 2 * pad}" href="data:image/jpeg;base64,{b64}"/></g>')
                return
            # el acercamiento se centra en lo que se ve del hueco (puede salirse por cualquier borde)
            cx = (max(0, -x) + min(w, self.w - x)) / 2
            cy = (max(0, -y) + min(h, self.h - y)) / 2
            b64 = _foto_recortada(ruta, w, h, foco, z, cx, cy, im=im)
            self.capas.append(f'<g clip-path="url(#{cid})"><image x="{x}" y="{y}" width="{w}" height="{h}" '
                              f'href="data:image/jpeg;base64,{b64}"/></g>')
            return
        self.capas.append(f'<g clip-path="url(#{cid})"><image x="{x - pad}" y="{y - pad}" width="{w + 2 * pad}" '
                          f'height="{h + 2 * pad}" preserveAspectRatio="{foco} slice"{filtro} '
                          f'href="data:image/{tipo};base64,{b64}"/></g>')

    def pixel(self, ruta, x, y, escala, idx, recorte=None, fondo=None, ventana=None, w=None, h=None, solo_svg=False):
        """Un cuadro de una animación de pixel art, subido por un entero con vecino más cercano y puesto
        en píxeles enteros (nunca sale borroso). `ventana` (px ya escalados) recorta para cubrir un hueco."""
        an = pixelanim.cargar(ruta)
        cw, ch = pixelanim.medidas(ruta, recorte)
        w = w or cw * escala
        h = h or ch * escala
        b64 = pixelanim.png_b64(ruta, idx, int(escala), tuple(recorte) if recorte else None, fondo,
                                tuple(int(v) for v in ventana) if ventana else None)
        im = (f'<image x="{round(x)}" y="{round(y)}" width="{int(w)}" height="{int(h)}" '
              f'image-rendering="optimizeSpeed" href="data:image/png;base64,{b64}"/>')
        if solo_svg:
            return im
        self.capas.append(im)
        return an

    def anim_bloque(self, ruta, x, y, w, h, rx=0, sombra=False, foco="xMidYMid", t_medio=None,
                    fondo="#faf9f5", recorte=None, desde=None, cuadro=None):
        """Animación de pixel art en el hueco de una foto: a la escala entera más grande que cabe (nunca se
        recorta un icono a la mitad), sobre `fondo` que llena el hueco; `foco` la alinea. En la lámina fija sale
        su cuadro representativo y en la animada corre en bucle a su ritmo desde `t_medio`."""
        an = pixelanim.cargar(ruta)
        x, y, w, h = round(x), round(y), round(w), round(h)
        s = pixelanim.escala_que_cabe(ruta, w, h, recorte)
        cw, ch = pixelanim.medidas(ruta, recorte)
        sw, sh = cw * s, ch * s
        ox = 0 if "xMin" in foco else (w - sw if "xMax" in foco else (w - sw) // 2)
        oy = 0 if "YMin" in foco else (h - sh if "YMax" in foco else (h - sh) // 2)
        if sombra:
            self.caja(x, y, w, h, fill="#000", rx=rx, sombra="sombra" if sombra is True else sombra)
        idx = (cuadro if cuadro is not None else an.representativo) if self.t is None \
            else an.cuadro_en(self.t - (t_medio or 0.0), desde)
        cid = f"k{len(self.capas)}" if self.t is None else self._id("k")
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>')
        self.capas.append(f'<g clip-path="url(#{cid})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fondo}"/>'
                          + self.pixel(ruta, x + ox, y + oy, s, idx, recorte, None, solo_svg=True) + "</g>")

    def svg(self):
        capas = self.capas
        if self.t is not None and self.total:
            # fundido final: todo menos el fondo y lo fijo (logos, bloque LiFE) vuelve al fondo vacío
            f = 1 - prog(self.t, self.total - FUNDIDO_FINAL, FUNDIDO_FINAL, SUAVE)
            if f < 1:
                capas, tramo = list(self.capas[:self.fondo_n]), []
                def vacia():
                    if tramo and f > 0:
                        capas.append(f'<g opacity="{f:.3f}">' + "".join(tramo) + "</g>")
                    tramo.clear()
                for c in self.capas[self.fondo_n:]:
                    if isinstance(c, Fijo):
                        vacia(); capas.append(c)
                    else:
                        tramo.append(c)
                vacia()
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}"><defs>' + "".join(self.defs) + "</defs>"
                + "".join(capas) + "</svg>")

    # ------------------------------------------------------------ movimiento
    # Todas estas ayudas devuelven el SVG de siempre cuando t es None: la lámina fija
    # no cambia ni un byte. Con t, envuelven las capas que se agregan dentro del bloque.

    def _id(self, pre):
        self._uid += 1
        return f"{pre}{self._uid}"

    def _marca(self, fin):
        self.fin_anim = max(self.fin_anim, fin)
        self.ultimo = fin

    def _op_palabra(self):
        if self._pal is None:
            return 1.0
        ini, por, dur, k = self._pal
        self._pal[3] += 1
        return prog(self.t, ini + k * por, dur) if self.t is not None else 1.0

    @contextmanager
    def palabras(self, ini, por=0.09, dur=0.35):
        """El texto rico pintado dentro aparece palabra por palabra (opacidad por tspan,
        sin mover nada: la posición final es la de la lámina fija)."""
        self._pal = [ini, por, dur, 0]
        try:
            yield
        finally:
            n = self._pal[3]
            self._pal = None
            self._marca(ini + max(0, n - 1) * por + dur)

    @contextmanager
    def entra(self, ini, dur=0.5, modo="sube", dy=14, dx=0, centro=None, caja=None, eje="x", opaco=1.0):
        """Entrada de lo que se pinta dentro del bloque. Modos:
        fade, sube (dx/dy + fundido; dy negativo = cae desde arriba), escala (0.96 -> 1
        alrededor de `centro`), dibuja (paths sin relleno y líneas se trazan en orden, con
        stroke-dasharray), barre (máscara que crece sobre `caja` a lo largo de `eje`: x, y).
        `opaco` > 1 hace que un objeto sólido (tarjeta, carpeta, foto) llegue a opacidad
        plena antes de terminar de moverse, para que no se vea translúcido."""
        self._marca(ini + dur)
        if self.t is None:
            yield
            return
        k0 = len(self.capas)
        yield
        p = prog(self.t, ini, dur, SUAVE if modo in ("dibuja", "barre") else EASE)
        if p >= 1:
            return
        trozo = self.capas[k0:]
        del self.capas[k0:]
        if p <= 0:
            return
        if modo == "dibuja":
            self.capas.extend(self._dibuja(trozo, p))
            return
        cuerpo = "".join(trozo)
        if modo == "barre":
            x, y, w, h = caja
            cid = self._id("m")
            r = (x, y, w * p, h) if eje == "x" else (x, y, w, h * p)
            self.defs.append(f'<clipPath id="{cid}"><rect x="{r[0]:.1f}" y="{r[1]:.1f}" width="{r[2]:.1f}" '
                             f'height="{r[3]:.1f}"/></clipPath>')
            self.capas.append(f'<g clip-path="url(#{cid})">{cuerpo}</g>')
            return
        tr = ""
        if modo == "sube":
            tr = f' transform="translate({dx * (1 - p):.2f} {dy * (1 - p):.2f})"'
        elif modo == "escala":
            s = 0.96 + 0.04 * p
            cx, cy = centro
            tr = f' transform="translate({cx:.1f} {cy:.1f}) scale({s:.4f}) translate({-cx:.1f} {-cy:.1f})"'
        self.capas.append(f'<g opacity="{clamp(p * opaco):.3f}"{tr}>{cuerpo}</g>')

    def _dibuja(self, trozo, p):
        largos = []
        for c in trozo:
            if c.startswith("<path") and 'fill="none"' in c and "transform=" not in c:
                largos.append(largo_trazo(re.search(r' d="([^"]+)"', c).group(1)))
            elif c.startswith("<line"):
                v = [float(re.search(rf' {a}="([-\d.]+)"', c).group(1)) for a in ("x1", "y1", "x2", "y2")]
                largos.append(math.hypot(v[2] - v[0], v[3] - v[1]))
            else:
                largos.append(0.0)
        total = sum(largos) or 1.0
        avance, acum, out = p * total, 0.0, []
        for c, lg in zip(trozo, largos):
            if lg == 0:
                out.append(f'<g opacity="{p:.3f}">{c}</g>')
                continue
            q = clamp((avance - acum) / lg)
            acum += lg
            if q <= 0:
                continue
            if q >= 1:
                out.append(c)
            elif c.startswith("<path"):
                out.append(c.replace("<path ", f'<path stroke-dasharray="{lg * q:.1f} {lg * 2 + 20:.1f}" ', 1))
            else:
                v = {a: float(re.search(rf' {a}="([-\d.]+)"', c).group(1)) for a in ("x1", "y1", "x2", "y2")}
                c = re.sub(r' x2="[-\d.]+"', f' x2="{v["x1"] + (v["x2"] - v["x1"]) * q:.1f}"', c)
                c = re.sub(r' y2="[-\d.]+"', f' y2="{v["y1"] + (v["y2"] - v["y1"]) * q:.1f}"', c)
                out.append(c)
        return out

    @contextmanager
    def fijo(self):
        """Lo pintado dentro no se anima ni se funde al final (logo del grupo, bloque LiFE)."""
        k0 = len(self.capas)
        yield
        for j in range(k0, len(self.capas)):
            self.capas[j] = Fijo(self.capas[j])

    @contextmanager
    def mueve(self, dx=0.0, dy=0.0):
        """Desplaza lo pintado dentro (para levantar una tarjeta al hacer clic)."""
        if self.t is None or (abs(dx) < 0.05 and abs(dy) < 0.05):
            yield
            return
        k0 = len(self.capas)
        yield
        cuerpo = "".join(self.capas[k0:])
        del self.capas[k0:]
        self.capas.append(f'<g transform="translate({dx:.2f} {dy:.2f})">{cuerpo}</g>')

    def pulso(self, t0, sube=0.08, baja=0.5):
        """0 -> 1 -> 0 alrededor de un clic: para que el objetivo reaccione y vuelva a su estado."""
        if self.t is None or self.t < t0:
            return 0.0
        if self.t < t0 + sube:
            return (self.t - t0) / sube
        return 1 - prog(self.t, t0 + sube, baja, EASE)

    def cursor(self, x, y, s, llega, sale=False, desde=None, viaje=0.8):
        """Cursor grande que entra desde fuera por una curva suave, se detiene en (x, y)
        (esquina del icono, como icono('cursor')), hace clic y, si `sale`, se desvanece.
        Devuelve el segundo del clic."""
        clic = llega + 0.12
        self._marca(clic + (0.9 if sale else 0.5))
        if self.t is None:
            if not sale:
                self.icono("cursor", x, y, s)
            return clic
        t, k = self.t, s / 30
        tx, ty = x + 3 * k, y + 2 * k                         # punta del cursor
        ox, oy = desde or (self.w + 70, ty + 330)
        p = prog(t, llega - viaje, viaje, SUAVE)
        if p <= 0:
            return clic
        cx, cy = tx + (ox - tx) * 0.45, oy + 10               # control: llega de lado y sube
        px = (1 - p) ** 2 * ox + 2 * (1 - p) * p * cx + p * p * tx
        py = (1 - p) ** 2 * oy + 2 * (1 - p) * p * cy + p * p * ty
        op = 1.0
        if sale:
            op = 1 - prog(t, clic + 0.55, 0.35, EASE)
            if op <= 0:
                return clic
        # anillo del clic: crece y se desvanece
        e = prog(t, clic, 0.55, EASE)
        if 0 < e < 1:
            self.capas.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="{8 + 34 * e:.1f}" fill="none" '
                              f'stroke="{TINTA}" stroke-width="2.5" stroke-opacity="{0.55 * (1 - e) * op:.3f}"/>')
        # encogimiento del clic: 1 -> 0.9 -> 1
        c = 1.0
        if clic <= t < clic + 0.1:
            c = 1 - 0.1 * EASE((t - clic) / 0.1)
        elif clic + 0.1 <= t < clic + 0.26:
            c = 0.9 + 0.1 * EASE((t - clic - 0.1) / 0.16)
        kk = k * c
        X, Y = px - 3 * kk, py - 2 * kk
        if abs(X - x) < 0.05 and abs(Y - y) < 0.05 and c == 1 and op == 1:
            self.icono("cursor", x, y, s)                     # ya quieto: igual que la lámina fija
            return clic
        o = f' opacity="{op:.3f}"' if op < 1 else ""
        self.capas.append(f'<path transform="translate({X:.1f},{Y:.1f}) scale({kk:.3f})"{o} '
                          f'd="M3 2 L3 26 L9.5 20 L14 29 L18 27 L13.6 18.2 L22 18.2 Z" fill="{TINTA}" '
                          f'stroke="{BLANCO}" stroke-width="1.8" stroke-linejoin="round"/>')
        return clic

    def tecleo(self, n, ini, cps=None):
        """Cuántos caracteres de n se ven en t, y si el cursor de bloque está encendido.
        Escribe a ~45 caracteres por segundo, sin pasar de 1.1 s."""
        cps = cps or max(45.0, n / 1.1)
        fin = ini + n / cps
        self._marca(fin + 0.5)
        if self.t is None:
            return n, False, fin
        vis = int(clamp((self.t - ini) * cps, 0, n))
        if self.t < ini:
            enc = ((self.t - ini) % 1.0) < 0.5 if self.t > ini - 0.6 else False
        elif self.t < fin:
            enc = True                                         # fijo mientras escribe
        else:
            enc = self.t < fin + 0.5 and ((self.t - fin) % 1.0) < 0.5
        return vis, enc, fin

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

    def puntos(self, x, y, nivel, total=4, r=13, sep=8, color=TINTA, anim=None):
        """Puntos de nivel. anim=(inicio, paso): con movimiento, se rellenan uno por uno."""
        for i in range(total):
            cx = x + r + i * (2 * r + sep)
            fill = color if i < nivel else "none"
            op = ""
            if anim and i < nivel:
                q = prog(self.t, anim[0] + i * anim[1], 0.22)
                self._marca(anim[0] + i * anim[1] + 0.22)
                if q <= 0:
                    fill = "none"
                elif q < 1:
                    op = f' fill-opacity="{q:.3f}"'
            self.capas.append(f'<circle cx="{cx}" cy="{y}" r="{r}" fill="{fill}"{op} stroke="{color}" stroke-width="2.4"/>')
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


def _recorta_lineas(lineas, vis):
    """Las líneas (de palabras) hasta el carácter `vis`, contando un espacio entre palabras y líneas."""
    out, quedan = [], vis
    for ln in lineas:
        nueva = []
        for j, (p, n) in enumerate(ln):
            if j:
                quedan -= 1
            if quedan <= 0:
                break
            nueva.append((p[:quedan], n))
            quedan -= len(p)
        out.append(nueva)
        if quedan <= 0:
            break
        quedan -= 1
    return out


def tarjeta_prompt_blanca(L, x, y, w, texto, escribe=None, presion=0.0):
    """Caja de prompt blanca con botón naranja de enviar (portada Notion skills).
    Con movimiento: el texto se escribe desde `escribe` con un cursor de texto, y el botón se
    oscurece un instante con `presion` (0 a 1) cuando el cursor hace clic."""
    lns = envolver_rico(texto, "sans", 30, w - 140)
    h = 64 + 40 * len(lns) + 30
    L.caja(x, y, w, h, rx=22)
    vis, enc = None, False
    if escribe is not None:
        n = sum(len(p) for ln in lns for p, _ in ln) + sum(max(0, len(ln) - 1) for ln in lns) + len(lns) - 1
        vis, enc, _ = L.tecleo(n, escribe)
        if vis >= n:
            vis = None
    if vis is None:
        L.rico(lns, x + 36, y + 64, "sans", 30, TINTA, 1.33, tracking=0)
    else:
        parcial = _recorta_lineas(lns, vis)
        L.rico(parcial, x + 36, y + 64, "sans", 30, TINTA, 1.33, tracking=0)
    if enc:
        ult = parcial[-1] if vis is not None else lns[-1]
        cx = x + 36 + ancho_linea(ult, "sans", 30, 400, 600) + 3
        cy = y + 64 + (len(parcial) - 1 if vis is not None else len(lns) - 1) * 40
        L.rect(round(cx, 1), round(cy - 26, 1), 3, 32, TINTA)
    L.caja(x + w - 76, y + h - 76, 48, 48, fill=NARANJA, rx=12, sombra=None)
    L.icono("flecha-arriba", x + w - 67, y + h - 67, 30, BLANCO, 3)
    if presion > 0:
        L.caja(x + w - 76, y + h - 76, 48, 48, fill=TINTA, rx=12, sombra=None, opacidad=round(0.22 * presion, 3))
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


def tarjeta_prompt_mono(L, x, y, w, texto, etiqueta="Prompt", escribe=None):
    """Prompt en monoespaciada sobre tinta, con la etiqueta en naranja (de otras cuentas).
    Con movimiento: se escribe desde `escribe` con cursor de bloque que parpadea (0.5/0.5 s)."""
    px = 30
    lns = _lineas_mono(texto, w, px)
    h = 100 + px * 1.55 * len(lns) + 34
    L.caja(x, y, w, h, fill=TINTA, rx=22)
    L.plano(etiqueta, x + 42, y + 62, "mono", 500, 22, NARANJA)
    vis, enc = sum(len(ln) for ln in lns) + len(lns) - 1, False
    if escribe is not None:
        vis, enc, _ = L.tecleo(vis, escribe)
    quedan, cur = vis, (0, 0)
    for i, ln in enumerate(lns):
        if quedan <= 0 and i:
            break
        parte = ln[:max(0, quedan)]
        if parte or escribe is None or L.t is None:
            L.plano(parte, x + 42, y + 116 + i * px * 1.55, "mono", 400, px, CREMA)
        cur = (i, len(parte))
        quedan -= len(ln) + 1
    if enc:
        cw = ancho("M", "mono", 400, px)
        L.rect(round(x + 42 + cur[1] * cw + 2, 1), round(y + 116 + cur[0] * px * 1.55 - 25, 1), round(cw, 1), 32, CREMA)
    return h


def _mezcla(c1, c2, q):
    a = [int(c1[k:k + 2], 16) for k in (1, 3, 5)]
    b = [int(c2[k:k + 2], 16) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(u + (v - u) * q):02x}" for u, v in zip(a, b))


def lista_ui(L, x, y, w, encabezado, filas, sub=None, alto_min=0, anim=None):
    """Panel tipo app con filas e interruptores; se pinta y se deja salir por el borde.
    anim=inicio: las filas aparecen en orden y cada interruptor se enciende después."""
    h = max(150 + 118 * len(filas) + 40, alto_min)
    L.caja(x, y, w, h, rx=26)
    a0 = anim if anim is not None else 0.0
    with L.entra(a0 + 0.15, 0.45, "fade"):
        L.plano(encabezado, x + 44, y + 70, "sans", 600, 29, TINTA)
        if sub:
            L.plano(sub, x + 44, y + 108, "sans", 400, 22, GRIS_UI)
    yy = y + 150
    for r, f in enumerate(filas):
        tit, desc = (f[0], f[1]) if isinstance(f, list) else (f, "")
        tf = a0 + 0.35 + r * 0.18
        with L.entra(tf, 0.45, "sube", dy=12):
            L.linea(x + 44, yy, x + w - 44, yy, "#ece9e2", 1.5)
            L.plano(tit, x + 44, yy + 50, "mono", 500, 24, TINTA)
            if desc:
                L.plano(desc, x + 44, yy + 86, "sans", 400, 21, GRIS_UI)
            tx = x + w - 120
            q = prog(L.t, tf + 0.3, 0.32) if anim is not None else 1.0
            L._marca(tf + 0.62)
            if q >= 1:
                L.caja(tx, yy + 38, 64, 36, fill=TINTA, rx=18, sombra=None)
                L.capas.append(f'<circle cx="{tx + 46}" cy="{yy + 56}" r="13" fill="{BLANCO}"/>')
            else:   # interruptor apagado que se enciende: la perilla corre y el fondo se oscurece
                L.caja(tx, yy + 38, 64, 36, fill=_mezcla("#d6d2c8", TINTA, q), rx=18, sombra=None)
                L.capas.append(f'<circle cx="{tx + 18 + 28 * q:.1f}" cy="{yy + 56}" r="13" fill="{BLANCO}"/>')
        yy += 118
    return h


# ---------------------------------------------------------------- tipos de lámina
# Cada función recibe (L, lam, ctx) y pinta sobre L. ctx trae w, h, m, índice, total y colores.
# Con movimiento (L.t no es None) cada pieza entra en orden: titular palabra por palabra,
# luego el objeto, luego los detalles; ~3 s de entradas y después quieto. Los logos y el
# bloque LiFE van fijos desde el cuadro 0.

def _titulo(L, ctx, texto, y, ancla="middle", max_lineas=3, px_max=86, px_min=54, color=TINTA, ancho_max=None):
    w, m = ctx["w"], ctx["m"]
    am = ancho_max or (w - 2 * m)
    px, ls = ajustar_rico(texto, "serif", am, max_lineas, px_max, px_min)
    x = w / 2 if ancla == "middle" else m
    yb = L.rico(ls, x, y + px * 0.8, "serif", px, color, 1.08, ancla=ancla, tracking=-1.2)
    return yb + px * 0.3, px


def _ini(lam, k=None):
    """`inicio_video` de la lámina (un número, o una lista para los medios de un collage)."""
    v = lam.get("inicio_video", 0) or 0
    if isinstance(v, list):
        v = v[k] if k is not None and k < len(v) else 0
    return float(v)


def l_portada(L, lam, ctx):
    """Titular serif centrado con la palabra clave en negrita; debajo, la demostración
    (tarjeta de prompt con pasos, o notificaciones flotando); flecha a mano para deslizar."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    claro = not ctx["sobre_foto"]
    color = TINTA if claro else BLANCO
    foto = lam.get("foto")
    y = h * 0.11
    logo_arriba = ctx.get("life") or (foto and lam.get("logo", True))
    if logo_arriba:
        # con bloque LiFE (o con foto abajo), el logo del grupo va arriba; con LiFE es el más
        # grande (regla de marca)
        with L.fijo():
            L.logo("claudetec.svg" if claro else "claudetec--claro.svg", m, m * 0.75,
                   270 if ctx.get("life") else 210)
        y = h * 0.15
    if lam.get("serie"):
        sw_ = ancho(lam["serie"], "sans", 500, 22) + 34
        with L.entra(0.0, 0.45, "fade"):
            L.pildora(lam["serie"], (w - m - sw_) if logo_arriba else m, m * 0.7, 22, stroke=color, color=color)
        y = max(y, h * 0.14)
    cw = w - 2 * m - 80
    if foto:
        # tarjeta de foto o video bajo el titular que se sale por abajo (~50 % del alto); el prompt
        # o las notificaciones montan sobre su canto superior
        fy = round(h * (0.50 if (lam.get("prompt") or lam.get("notificaciones")) else 0.47))
        # con bloque LiFE la foto termina arriba de su franja (el bloque nunca va sobre la foto)
        f_alto = (h - m * 0.85 - 32 - 40 - fy) if ctx.get("life") else (h - fy + 40)
        hh_p = 64 + 40 * len(envolver_rico(lam["prompt"], "sans", 30, cw - 140)) + 30 if lam.get("prompt") else 0
        limite = fy - (round(hh_p * 0.45) + 50 if hh_p else (130 if lam.get("notificaciones") else 60))
        bl = envolver_rico(lam["bajada"], "sans", 30, w - 3 * m) if lam.get("bajada") else []
        alto_b = (40 + 30 * 1.3 * (len(bl) - 1) + 20) if bl else 0
        px_t = 54
        for cand in range(92, 53, -2):
            pc, lc = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 3, cand, cand)
            if len(lc) <= 3 and pc * 1.08 * len(lc) + alto_b <= limite - y - 20:
                px_t = cand
                break
        pc, lc = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 3, px_t, px_t)
        y += max(0, (limite - y - pc * 1.08 * len(lc) - alto_b) * 0.4)
        px_max = px_t
    else:
        px_max = 92
        if lam.get("prompt") and not lam.get("pasos"):
            y = h * 0.27
    with L.palabras(0.15):
        y, px = _titulo(L, ctx, lam["titulo"], y, color=color, px_max=px_max, px_min=min(54, px_max))
    t1 = L.ultimo
    if lam.get("bajada"):
        ls = envolver_rico(lam["bajada"], "sans", 30, w - 3 * m)
        with L.entra(t1 - 0.15, 0.5, "sube"):
            y = L.rico(ls, w / 2, y + 40, "sans", 30, color if not claro else MUTED, 1.3, ancla="middle", tracking=0) + 20
        t1 = L.ultimo
    y += 50
    if foto:
        with L.entra(t1 - 0.6, 0.7, "sube", dy=70, opaco=2.5):
            L.foto_bloque(foto, m, fy, w - 2 * m, f_alto, rx=30, sombra=True,
                          foco=lam.get("foco", "xMidYMid"), inicio=_ini(lam))
        L.repisas.append((m, w - m, fy))
        if lam.get("prompt"):
            y = fy - round(hh_p * 0.45)
        elif lam.get("notificaciones"):
            y = fy - 80
    fin_bucle = None
    if lam.get("prompt"):
        # la tarjeta sube, el prompt se escribe, el cursor entra y hace clic en enviar
        tc = t1 - 0.45
        n_car = len(" ".join(lam["prompt"].split()))
        llega = tc + 0.3 + n_car / max(45.0, n_car / 1.1) + 0.1
        clic = llega + 0.12
        x_card = (w - cw) / 2
        with L.entra(tc, 0.55, "sube", dy=24, opaco=2.5):
            hh = tarjeta_prompt_blanca(L, x_card, y, cw, lam["prompt"], escribe=tc + 0.3, presion=L.pulso(clic))
        L.repisas.insert(0, (x_card, x_card + cw, y))
        k = 64 / 30
        L.cursor(x_card + cw - 52 - 3 * k, y + hh - 52 - 2 * k, 64, llega, sale=True)
        y += hh
        t2 = clic + 0.15
        if lam.get("respuesta"):
            rl = envolver_rico(lam["respuesta"], "sans", 28, cw - 160)
            rh = 66 + 38 * len(rl)
            y += 40
            with L.entra(t2, 0.45, "escala", centro=(w / 2 + 35, y + rh / 2)):
                L.caja((w - cw) / 2 + 70, y, cw - 70, rh, rx=22, sombra="sombra2", opacidad=0.94)
                L.logo("claude-glyph.svg", (w - cw) / 2 + 106, y + 28, 38)
                L.rico(rl, (w - cw) / 2 + 166, y + 58, "sans", 28, TINTA, 1.36, tracking=0)
            t2 += 0.3
            y += rh
        pasos = lam.get("pasos", [])
        if pasos:
            with L.entra(t2, 0.3, "dibuja"):
                L.linea(w / 2, y + 22, w / 2, y + 62, TINTA, 2.5)
            y += 84
            for k_, p in enumerate(pasos):
                with L.entra(t2 + 0.15 + k_ * 0.2, 0.45, "sube", dy=16, opaco=2):
                    L.caja((w - cw) / 2, y, cw, 84, rx=18, sombra="sombra2", opacidad=0.92)
                    L.icono("check", (w - cw) / 2 + 30, y + 26, 32, MUTED, 2.6)
                    L.plano(p, (w - cw) / 2 + 84, y + 52, "sans", 400, 25, MUTED)
                y += 100
    elif lam.get("carpetas"):
        # montón de carpetas con pestañas, cada una un poco girada (portada de 'Elegir modelo');
        # con movimiento caen una por una sobre el montón y el cursor hace clic en la de enfrente
        cw2, ch2 = w * 0.62, h * 0.30
        base_y = max(y + 60, h * 0.42)
        n = len(lam["carpetas"])
        tc = t1 - 0.25
        llega = tc + (n - 1) * 0.2 + 0.55 + 0.1
        clic = llega + 0.12
        barajar = lam.get("bucle") == "barajar"
        if barajar:
            fin_bucle = clic + 0.2 + 0.75 * n          # se marca al final, después de la flecha
        if barajar and L.t is not None and L.t >= clic + 0.2:
            _barajar(L, lam["carpetas"], cw2, ch2, base_y, clic + 0.2)
        else:
            for k, nc in enumerate(reversed(lam["carpetas"])):
                nom, col = nc[0], nc[1]
                cuerpo = (nom, nc[2] if len(nc) > 2 else None)
                ang = [-6, 4, -3, 0][k % 4] if k < n - 1 else 0
                dy = (n - 1 - k) * 58
                with L.entra(tc + k * 0.2, 0.55, "sube", dy=-80, opaco=3):
                    with L.mueve(0, -9 * L.pulso(clic) if k == n - 1 else 0):
                        L.capas.append(f'<g transform="rotate({ang} {w / 2} {base_y + ch2 / 2})">')
                        _carpeta(L, (w - cw2) / 2, base_y + dy - (n - 1) * 46 + 40, cw2, ch2, CARPETAS.get(col, col), nom, cuerpo)
                        L.capas.append("</g>")
        L.cursor(w / 2 + cw2 * 0.28, base_y + ch2 * 0.75, 64, llega)
    elif lam.get("notificaciones"):
        # se apilan una tras otra
        xs = lam.get("notif_x") or [w * 0.42, -60, w * 0.50]     # notif_x: x de cada tarjeta (opcional)
        for i, nt in enumerate(lam["notificaciones"]):
            tit, txt = nt[0], nt[1]
            x = xs[i % len(xs)]
            with L.entra(t1 - 0.15 + i * 0.25, 0.55, "sube", dy=36, opaco=2.5):
                tarjeta_notif(L, x, y + i * 150, 600, tit, txt, hora=nt[2] if len(nt) > 2 else None, opacidad=0.9)
    if lam.get("flecha", not foto):
        with L.entra(max(L.fin_anim - 0.5, 0.9), 0.6, "dibuja"):
            L.flecha_mano(w / 2 - 75, h - m * 1.25, 150, BLANCO if foto else color)
    if fin_bucle:
        L._marca(fin_bucle)
    if lam.get("logo", True) and not logo_arriba:
        with L.fijo():
            L.logo("claudetec.svg" if claro else "claudetec--claro.svg", m, h - m * 1.25 - 14, 190)


def _barajar(L, carpetas, cw2, ch2, base_y, t0, dur=0.75):
    """Carpetas que se barajan (portada animada de 'Elegir modelo'): la de enfrente sale a la
    derecha, vuelve a entrar detrás del montón y las demás avanzan un lugar. Se baraja una vez
    por carpeta, así que al final el orden es el de la lámina fija y el bucle no corta."""
    w = L.w
    n = len(carpetas)
    orden = list(reversed(carpetas))                 # 0 = la de atrás, n-1 = la de enfrente
    ang = lambda j: ([-6, 4, -3, 0][j % 4] if j < n - 1 else 0)
    yy = lambda j: base_y + (n - 1 - j) * 58 - (n - 1) * 46 + 40
    paso = min(n, int((L.t - t0) // dur))
    f = (L.t - t0 - paso * dur) / dur if paso < n else 0.0
    orden = orden[n - paso:] + orden[:n - paso] if paso else orden   # cada barajada: la de enfrente pasa atrás

    def pinta(nc, ang_, y_, dx):
        nom, col = nc[0], nc[1]
        L.capas.append(f'<g transform="translate({dx:.1f} 0) rotate({ang_:.2f} {w / 2} {base_y + ch2 / 2})">')
        _carpeta(L, (w - cw2) / 2, y_, cw2, ch2, CARPETAS.get(col, col), nom, (nom, nc[2] if len(nc) > 2 else None))
        L.capas.append("</g>")

    if paso >= n or f <= 0:
        for j, nc in enumerate(orden):
            pinta(nc, ang(j), yy(j), 0)
        return
    sale = SUAVE(min(1, f / 0.5))                    # 0 -> 1: la de enfrente sale a la derecha
    vuelve = SUAVE(clamp((f - 0.5) / 0.5))           # 0 -> 1: entra por detrás a su lugar
    avanza = SUAVE(clamp((f - 0.25) / 0.75))         # las demás suben un lugar
    frente, resto = orden[-1], orden[:-1]
    lejos = w * 0.78
    if f >= 0.5:                                     # ya va por detrás: se pinta primero
        pinta(frente, ang(n - 1) + (ang(0) - ang(n - 1)) * vuelve, yy(n - 1) + (yy(0) - yy(n - 1)) * vuelve,
              lejos * (1 - vuelve))
    for j, nc in enumerate(resto):
        pinta(nc, ang(j) + (ang(j + 1) - ang(j)) * avanza, yy(j) + (yy(j + 1) - yy(j)) * avanza, 0)
    if f < 0.5:
        pinta(frente, ang(n - 1) + 3 * sale, yy(n - 1), lejos * sale)


def l_paso(L, lam, ctx):
    """Una idea por lámina. El titular alterna arriba y abajo según el número de lámina;
    el objeto (UI, prompt, notificación o foto) ocupa el otro lado y se sale por el borde."""
    w, h, m, i = ctx["w"], ctx["h"], ctx["m"], ctx["i"]
    arriba = lam.get("texto_arriba", i % 2 == 1)
    if lam.get("foto"):                       # media lámina de foto (guía de Claude Duet)
        corte = round(h * 0.54)
        with L.entra(0.0, 0.6, "fade"):
            L.foto_bloque(lam["foto"], 0, 0, w, corte, foco=lam.get("foco", "xMidYMid"), inicio=_ini(lam))
        if lam.get("pildora"):
            tw = ancho(lam["pildora"], "sans", 600, 26) + 56
            with L.entra(0.55, 0.45, "escala", centro=(w / 2, corte * 0.47 + 28)):
                L.caja((w - tw) / 2, corte * 0.47, tw, 56, rx=28, sombra="sombra2")
                L.plano(lam["pildora"], w / 2, corte * 0.47 + 37, "sans", 600, 26, TINTA, ancla="middle")
        if lam.get("pie_foto"):
            with L.entra(0.7, 0.5, "fade"):
                L.plano(lam["pie_foto"], w / 2, corte - 40, "serif-it", 400, 34, BLANCO, ancla="middle")
        with L.entra(0.0, 0.6, "fade"):
            L.rect(0, corte, w, h - corte, CREMA)
        px_t, ls_t = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 2, 64, 46)
        bloque = px_t * 1.08 * len(ls_t) + (60 + 118 if lam.get("notificacion") else 0)
        y_t = corte + max(70, (h - corte - bloque) / 2 - 10)
        with L.palabras(0.35):
            yb, _ = _titulo(L, ctx, lam["titulo"], y_t, max_lineas=2, px_max=64, px_min=46)
        if lam.get("notificacion"):
            tit, txt = lam["notificacion"]
            with L.entra(L.ultimo - 0.1, 0.55, "sube", dy=30, opaco=2.5):
                tarjeta_notif(L, m, yb + 60, w - 2 * m, tit, txt, hora=lam.get("hora"))
        return
    if arriba:
        with L.palabras(0.15):
            yb, px = _titulo(L, ctx, lam["titulo"], m * 1.3, max_lineas=3, px_max=68, px_min=48)
        t1 = L.ultimo
        if lam.get("texto"):
            ls = envolver_rico(lam["texto"], "sans", 29, w - 2.6 * m)
            with L.entra(t1 - 0.15, 0.5, "sube"):
                yb = L.rico(ls, w / 2, yb + 34, "sans", 29, MUTED, 1.35, ancla="middle", tracking=0) + 10
        y0 = yb + 70
        _objeto(L, lam, ctx, y0, sale="abajo", t0=t1 - 0.1)
    else:
        # objeto arriba, se sale por el borde superior o derecho; texto abajo
        px, ls = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 3, 68, 48)
        alto_txt = px * 1.08 * len(ls)
        tl = envolver_rico(lam.get("texto", ""), "sans", 29, w - 2.6 * m) if lam.get("texto") else []
        alto_txt += (29 * 1.35 * len(tl) + 34) if tl else 0
        y_txt = h - m * 1.3 - alto_txt
        n_pal = sum(len(ln) for ln in ls)
        t1 = 0.15 + max(0, n_pal - 1) * 0.09 + 0.35       # el titular va primero aunque se pinte después
        _objeto(L, lam, ctx, None, sale="arriba", limite=y_txt - 70, t0=t1 - 0.2)
        with L.palabras(0.15):
            yb = L.rico(ls, w / 2, y_txt + px * 0.8, "serif", px, TINTA, 1.08, ancla="middle", tracking=-1.2)
        if tl:
            with L.entra(t1 - 0.15, 0.5, "sube"):
                L.rico(tl, w / 2, yb + px * 0.3 + 34 + 29, "sans", 29, MUTED, 1.35, ancla="middle", tracking=0)


def _objeto(L, lam, ctx, y0, sale="abajo", limite=None, t0=0.8):
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    if lam.get("ui"):
        ui = lam["ui"]
        alto = 150 + 118 * len(ui["filas"]) + 40
        x = m * 1.4
        y = y0 if sale == "abajo" else limite - alto
        if sale == "arriba" and y > -40:
            y = min(y, -30)  # siempre corta por arriba: se nota que sigue
            x = m * 1.4
        with L.entra(t0, 0.6, "sube", dy=60 if sale == "abajo" else -60, opaco=2.5):
            lista_ui(L, x, y, w - x + 60, ui["encabezado"], ui["filas"], ui.get("sub"),
                     alto_min=(h + 80 - y) if sale == "abajo" else 0, anim=t0 if L.t is not None else None)
        if lam.get("flecha"):
            with L.entra(t0 + 0.35 + len(ui["filas"]) * 0.18 + 0.2, 0.6, "dibuja"):
                L.flecha_curva(x - 40, (y + alto * 0.55) if sale == "abajo" else limite - 20,
                               x + 26, (y + 150 + 50) if sale == "abajo" else y + alto - 90, giro=-1)
    elif lam.get("prompt"):
        cw = w - 2 * m
        if sale == "abajo":
            with L.entra(t0, 0.55, "sube", dy=30, opaco=2.5):
                hh = tarjeta_prompt_mono(L, m, y0, cw, lam["prompt"], lam.get("rotulo", "Prompt"), escribe=t0 + 0.4)
        else:
            hh = alto_prompt_mono(cw, lam["prompt"])
            extra = (110 + 40 * len(envolver_rico(lam["respuesta"], "sans", 30, cw - 150))) if lam.get("respuesta") else 0
            y = max(m * 1.4, (m * 1.4 + limite - hh - extra) * 0.35)
            with L.entra(t0, 0.55, "sube", dy=-30, opaco=2.5):
                tarjeta_prompt_mono(L, m, y, cw, lam["prompt"], lam.get("rotulo", "Prompt"), escribe=t0 + 0.4)
            t2 = L.ultimo                                     # fin de la escritura (+0.5)
            if lam.get("respuesta"):
                yr = y + hh + 40
                rl = envolver_rico(lam["respuesta"], "sans", 30, cw - 150)
                rh = 70 + 40 * len(rl)
                with L.entra(t2 - 0.2, 0.45, "escala", centro=(m + 30 + cw / 2, yr + rh / 2)):
                    L.caja(m + 60, yr, cw - 60, rh, rx=22)
                    L.logo("claude-glyph.svg", m + 100, yr + 30, 40)
                    L.rico(rl, m + 160, yr + 62, "sans", 30, TINTA, 1.33, tracking=0)
                t2 = L.ultimo
                y, hh = yr, rh
            if lam.get("flecha", True) and limite - (y + hh) > 160:
                with L.entra(t2, 0.6, "dibuja"):
                    L.flecha_curva(w * 0.62, y + hh + 30, w * 0.52, limite + 10, giro=1)
    elif lam.get("notificaciones"):
        n = len(lam["notificaciones"])
        ini, fin = (y0, h - m * 0.9) if sale == "abajo" else (m * 1.2, limite)
        paso_v = max(140, min(230, (fin - ini - 118) / max(1, n - 1))) if n > 1 else 0
        y = ini + max(0, (fin - ini - 118 - paso_v * (n - 1)) / 2)
        for k, (tit, txt) in enumerate(lam["notificaciones"]):
            x = [m * 0.6, w * 0.30, -50][k % 3]
            with L.entra(t0 + k * 0.25, 0.55, "sube", dy=36, opaco=2.5):
                tarjeta_notif(L, x, y + k * paso_v, 760, tit, txt, hora=None)
    elif lam.get("captura"):
        # foto o captura que se sale por la esquina inferior derecha con esquinas redondas
        x = m * 1.6
        y = y0 if sale == "abajo" else m
        with L.entra(t0, 0.7, "sube", dy=70, opaco=2.5):
            vw, vh = (w - x + 40, h - y + 40) if es_video(lam["captura"]) else (w, h)
            L.foto_bloque(lam["captura"], x, y, vw, vh, rx=28, sombra=True, foco=lam.get("foco", "xMidYMid"),
                          inicio=_ini(lam))


def l_pasos(L, lam, ctx):
    """'Empieza en 3 pasos': tarjeta de enlace que se sale por la derecha, cursor encima,
    lista numerada debajo, todo a la izquierda (última lámina de Notion skills). El espacio
    que sobra se reparte entre bloques en vez de quedar abajo. Con `estilo` (demo, nodos,
    diagonal, tareas, tarjetas) la lista sale con los estilos de los reels (laminas_listas.py)."""
    if lam.get("estilo"):
        import laminas_listas
        return laminas_listas.pasos_estilo(L, lam, ctx)
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    x_txt = m + 88
    # 44 px si cada paso cabe en dos renglones; si no, 40 (como antes de la ronda 7)
    pxl = 44 if all(len(envolver_rico(p, "sans", 44, w - m - x_txt)) <= 2 for p in lam["pasos"]) else 40
    items = [envolver_rico(p, "sans", pxl, w - m - x_txt) for p in lam["pasos"]]
    alto_lista = sum(pxl * 1.35 * len(i) + 30 for i in items) + 20 * len(items)
    px_t, ls_t = ajustar_rico(lam["titulo"], "serif", w - 2 * m, 2, 88, 58)
    alto_t = px_t * 1.08 * len(ls_t)
    fin = h - m * 1.9
    libre = fin - m * 1.4 - alto_t - 170 - alto_lista
    gap = max(90, min(190, libre / 3))
    y = m * 1.4 + gap * 0.5
    with L.palabras(0.15):
        yb = L.rico(ls_t, m, y + px_t * 0.8, "serif", px_t, TINTA, 1.08, tracking=-1.2)
    tc = L.ultimo - 0.15
    llega = tc + 0.6 + 0.35
    clic = llega + 0.12
    y = yb + px_t * 0.3 + gap
    # la tarjeta de enlace entra desde la derecha; el cursor llega, hace clic y la tarjeta se levanta
    with L.entra(tc, 0.6, "sube", dx=90, dy=0, opaco=2.5):
        with L.mueve(0, -7 * L.pulso(clic)):
            L.caja(m, y, w, 170, rx=32)
            L.icono("globo", m + 52, y + 57, 56, TINTA, 2.6)
            L.plano(lam["enlace"], m + 140, y + 102, "sans", 500, 46, TINTA)
    cx = m + 140 + ancho(lam["enlace"], "sans", 500, 46) + 40
    L.cursor(min(cx, w - 90), y + 90, 76, llega)
    y += 170 + gap + pxl
    # lista como índice (01 02 03 en mono gris con un filete arriba de cada paso), no «1. 2. 3.»:
    # así numeran los índices de anthropic.com y se lee como pasos, no como un documento de Word
    for k, ls in enumerate(items, 1):
        ti = clic + 0.1 + (k - 1) * 0.22
        y_fil = y - pxl * 0.85 - 22
        with L.entra(ti - 0.05, 0.4, "dibuja"):
            # filete en tinta translúcida: el gris claro de LINEA se pierde en lavanda o greige
            L.capas.append(f'<line x1="{m}" y1="{y_fil:.1f}" x2="{w - m}" y2="{y_fil:.1f}" stroke="{TINTA}" '
                           f'stroke-opacity="0.22" stroke-width="1.5"/>')
        with L.entra(ti, 0.5, "sube", dy=16):
            L.plano(f"{k:02d}", m, y - 4, "mono", 400, round(pxl * 0.72), MUTED)
            y = L.rico(ls, x_txt, y, "sans", pxl, TINTA, 1.35, tracking=0) + pxl * 1.35 + 50
    with L.fijo():
        if ctx.get("life"):
            L.logo("claudetec.svg", m, m * 0.6, 270)
        elif lam.get("logo", True):
            L.logo("claudetec.svg", m, h - m - 30, 230)


def _carpeta(L, x, y, w, h, color, pestana, cuerpo=None):
    """Carpeta de archivo con pestaña y trazo de tinta (Elegir modelo). Con `cuerpo`
    (nombre, subtítulo) la carpeta lleva su nombre en serif y una línea sans, como en la
    portada de Claude: una carpeta vacía se ve sin terminar."""
    tw = max(200, ancho(pestana, "sans", 500, 24) + 120)
    d = (f"M{x} {y + 46} L{x + 28} {y + 46} L{x + 28} {y + 10} Q{x + 28} {y} {x + 38} {y} "
         f"L{x + 28 + tw} {y} Q{x + 38 + tw} {y} {x + 38 + tw} {y + 10} L{x + 38 + tw} {y + 46} "
         f"L{x + w} {y + 46} L{x + w} {y + h} L{x} {y + h} Z")
    L.camino(d, TINTA, 3, fill=color)
    L.plano(pestana, x + 56, y + 33, "sans", 500, 24, TINTA)
    for k in range(3):
        L.rect(x + tw - 20 + k * 12, y + 12, 6, 24, TINTA)
    if cuerpo:
        nombre, sub = cuerpo
        px = 78
        while px > 40 and ancho(nombre, "serif", 400, px) > w - 90:
            px -= 4
        L.plano(nombre, x + 44, y + 46 + 40 + px * 0.85, "serif", 400, px, TINTA, tracking=-1.5)
        y_sub = y + 46 + 40 + px * 0.85 + 56
        if sub:
            ls = envolver_rico(sub, "sans", 26, w - 90)[:2]
            L.rico(ls, x + 44, y_sub, "sans", 26, TINTA, 1.3, tracking=0)
        else:
            # sin subtítulo: renglones tenues, como la vista previa de un documento
            for k, frac in enumerate((0.78, 0.64, 0.42)):
                yy = y_sub - 14 + k * 34
                if yy + 14 < y + h - 24:
                    L.capas.append(f'<rect x="{x + 44}" y="{yy:.1f}" width="{(w - 88) * frac:.1f}" height="12" '
                                   f'rx="6" fill="{TINTA}" fill-opacity="0.13"/>')
    return y + 46


def l_nivel(L, lam, ctx):
    """Una opción por lámina dentro de una carpeta: para qué sirve, puntos de nivel y 'Ideal para'.
    La carpeta se ajusta a lo que lleva y queda centrada, como en 'Elegir modelo'.
    Con movimiento la carpeta entra deslizándose y luego se llena: puntos uno por uno, nombre, lista."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    x, cw = m * 0.8, w - 1.6 * m
    tl = envolver_rico(lam["texto"], "sans", 36, cw - 112)
    items = [envolver_rico(it, "sans", 34, cw - 160) for it in lam["lista"]]
    alto = 46 + 100 + 190 + 36 * 1.32 * len(tl) + 120 + 64 + sum(34 * 1.3 * len(i) + 14 for i in items) + 70
    y = max(m * 0.8, (h - alto) / 2)
    with L.entra(0.05, 0.65, "sube", dx=110, dy=0, opaco=2.5):
        yi = _carpeta(L, x, y, cw, alto, CARPETAS.get(lam.get("color", "marfil"), lam.get("color")), lam["pestana"])
    p = x + 56
    with L.entra(0.5, 0.45, "fade"):
        L.plano(lam["para"], p, yi + 90, "sans", 500, 32, TINTA)
    L.puntos(x + cw - 56 - (4 * 36 - 8), yi + 80, lam.get("nivel", 2), r=14, anim=(0.7, 0.14))
    with L.entra(0.6, 0.55, "sube", dy=18):
        L.plano(lam["nombre"], p, yi + 260, "serif", 400, 140, TINTA, tracking=-2.5)
    with L.entra(0.85, 0.5, "sube"):
        yy = L.rico(tl, p, yi + 350, "sans", 36, TINTA, 1.32, tracking=0)
    yy += 120
    with L.entra(1.1, 0.45, "fade"):
        L.plano(lam.get("etiqueta_lista", "Ideal para"), p, yy, "sans", 600, 34, TINTA)
    yy += 64
    for k, ls in enumerate(items):
        with L.entra(1.2 + k * 0.15, 0.45, "sube"):
            L.capas.append(f'<circle cx="{p + 12}" cy="{yy - 11}" r="7" fill="{TINTA}"/>')
            yy = L.rico(ls, p + 42, yy, "sans", 34, TINTA, 1.3, tracking=0) + 34 * 1.3 + 14


def l_tabla(L, lam, ctx):
    """Tabla resumen. Con 'carpeta' va dentro de una carpeta; la columna o fila 'resaltar'
    se tiñe de salvia a todo lo alto, como la columna de Claude en las tablas de modelos.
    Con movimiento: el resalte barre, cada filete se dibuja de izquierda a derecha y la fila aparece."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    filas = lam["filas"]
    n_col = len(filas[0])
    t1 = 0.15
    if lam.get("carpeta"):
        x, y = m * 0.8, h * 0.10
        cw, ch = w - 1.6 * m, h * 0.80
        with L.entra(0.0, 0.6, "sube", dx=110, dy=0, opaco=2.5):
            y = _carpeta(L, x, y, cw, ch, CARPETAS.get(lam.get("color", "marfil")), lam["carpeta"])
        x0, x1 = x + 40, x + cw - 40
        with L.palabras(0.4):
            yb, _ = _titulo(L, {**ctx, "m": 0}, lam["titulo"], y + 40, max_lineas=2, px_max=62, px_min=44,
                            ancho_max=cw - 100)
    else:
        x0, x1 = m, w - m
        with L.palabras(0.15):
            yb, _ = _titulo(L, ctx, lam["titulo"], h * 0.09, ancla="start", max_lineas=3, px_max=70, px_min=48)
    t1 = L.ultimo - 0.2
    y = yb + 60
    anchos = lam.get("anchos") or [1 / n_col] * n_col
    xs = [x0]
    for a in anchos:
        xs.append(xs[-1] + a * (x1 - x0))
    alto_fila = lam.get("alto_fila") or (150 if len(filas) <= 5 else 120)
    # Con pocas filas (2 o 3 de datos) la tabla quedaba con letra chica, filas de 230 px casi
    # vacías y un cuarto de lámina sin nada abajo (ronda 8). Ahora el encabezado es más bajo,
    # la letra crece un escalón y las filas de datos se reparten todo el alto disponible.
    n_datos = len(filas) - 1
    k = 1.0 if lam.get("carpeta") else (1.3 if n_datos <= 3 else 1.12 if n_datos == 4 else 1.0)
    alto_cab = alto_fila
    if not lam.get("carpeta") and "alto_fila" not in lam:
        if n_datos <= 4:
            alto_cab = 110
            alto_fila = max(alto_fila, min(320, (h - m * 2.4 - y - alto_cab) / max(1, n_datos)))
        else:
            alto_fila = max(alto_fila, min(230, (h - m * 2.2 - y) / len(filas)))
            alto_cab = alto_fila
    alturas = [alto_cab] + [alto_fila] * n_datos
    ys = [y]
    for a in alturas:
        ys.append(ys[-1] + a)
    alto_tabla = ys[-1] - y
    t_fila = lambda r: t1 + r * 0.13
    t_fin = t_fila(len(filas))
    rc = lam.get("resaltar_columna")
    if rc is not None:
        with L.entra(t_fin - 0.1, 0.6, "barre", caja=(xs[rc], y, xs[rc + 1] - xs[rc], alto_tabla), eje="y"):
            L.rect(xs[rc], y, xs[rc + 1] - xs[rc], alto_tabla, SALVIA)
    rf = lam.get("resaltar_fila")
    if rf is not None:
        with L.entra(t_fin - 0.1, 0.6, "barre", caja=(x0, ys[rf], x1 - x0, alturas[rf])):
            L.rect(x0, ys[rf], x1 - x0, alturas[rf], SALVIA)
    for r, fila in enumerate(filas):
        yy, af = ys[r], alturas[r]
        if r > 0:
            with L.entra(t_fila(r) - 0.05, 0.5, "dibuja"):
                L.linea(x0, yy, x1, yy, TINTA if lam.get("carpeta") else LINEA, 2)
        with L.entra(t_fila(r), 0.45, "sube", dy=10):
            for c, celda in enumerate(fila):
                cab = r == 0
                fam, peso, px = ("sans", 600, 27) if cab else (("serif", 500, 44) if c == 0 else ("sans", 400, 31))
                if not cab:
                    px = round(px * k)
                    # que la letra crecida no parta la celda en más de dos renglones
                    while px > 30 and len(envolver_rico(str(celda), fam, px, xs[c + 1] - xs[c] - 36, peso)) > 2:
                        px -= 2
                ls = envolver_rico(str(celda), fam, px, xs[c + 1] - xs[c] - 36, peso)[:3]
                lh = px * 1.25
                ty = yy + af / 2 - lh * (len(ls) - 1) / 2 + px * 0.35
                L.rico(ls, xs[c] + 18, ty, fam, px, TINTA if not cab else MUTED, 1.25, peso=peso, tracking=0)
    for c in range(1, n_col):
        with L.entra(t1 + 0.1, 0.8, "dibuja"):
            L.linea(xs[c], y + (0 if lam.get("carpeta") else 0), xs[c], y + alto_tabla,
                    TINTA if lam.get("carpeta") else LINEA, 2)
    if lam.get("fuente"):
        with L.entra(t_fin + 0.3, 0.45, "fade"):
            L.plano(lam["fuente"], x0, min(h - m * 0.9, y + alto_tabla + 60), "sans", 400, 22, MUTED)


def l_resultado(L, lam, ctx):
    """Datos como resultado tangible: el titular dice la conclusión y cada opción muestra
    'N de M' en serif y M puntos con N rellenos. La opción propia va en salvia con contorno.
    Con movimiento: cada tarjeta sube y sus puntos se rellenan uno por uno, rápido (~1 s)."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    with L.palabras(0.15):
        yb, _ = _titulo(L, ctx, lam["titulo"], h * 0.085, ancla="start", max_lineas=3, px_max=70, px_min=50)
    t1 = L.ultimo
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 28, w - 2 * m)
        with L.entra(t1 - 0.2, 0.5, "sube"):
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
    for j, op in enumerate(ops):
        ch = alto_op(op)
        propia = op.get("propia")
        to = t1 - 0.15 + j * 0.3
        n, tot = op["valor"], op["de"]
        dt = min(0.06, 0.9 / max(1, n))
        with L.entra(to, 0.5, "sube", dy=20, opaco=2):
            L.caja(m, y, w - 2 * m, ch, fill=SALVIA if propia else BLANCO, rx=24,
                   sombra=None if propia else "sombra2", stroke=TINTA if propia else None, sw=2.5)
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
                fo = ""
                if k < n:
                    q = prog(L.t, to + 0.35 + k * dt, 0.12)
                    L._marca(to + 0.35 + k * dt + 0.12)
                    if q <= 0:
                        fill = "none"
                    elif q < 1:
                        fo = f' fill-opacity="{q:.3f}"'
                L.capas.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{fo} stroke="{TINTA}" stroke-width="2"/>')
            if op.get("nota"):
                L.plano(op["nota"], m + 40, yy + filas * (2 * r + sep) + 26, "sans", 400, 23, MUTED)
        y += ch + 34
    if lam.get("fuente"):
        with L.entra(L.fin_anim - 0.3, 0.45, "fade"):
            L.plano(lam["fuente"], m, h - m * 0.9, "sans", 400, 22, MUTED)


def l_practica(L, lam, ctx):
    """Buena práctica: el ejemplo malo tachado y gris; debajo, 'Mejor así' en tarjeta de prompt.
    Los bloques se reparten en el alto para no dejar media lámina vacía.
    Con movimiento: la tachadura naranja cruza el ejemplo malo y luego se escribe el bueno."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    with L.palabras(0.15):
        yb, _ = _titulo(L, ctx, lam["titulo"], h * 0.09, ancla="start", max_lineas=2, px_max=74, px_min=52)
    t1 = L.ultimo
    ls = envolver_rico(lam["mal"], "sans", 34, w - 2 * m - 110)
    ch = 70 + 46 * len(ls)
    hh = alto_prompt_mono(w - 2 * m, lam["bien"])
    pq = envolver_rico(lam["por_que"], "serif", 42, w - 2 * m) if lam.get("por_que") else []
    contenido = 30 + 30 + ch + 30 + 30 + hh + (42 * 1.22 * len(pq) + 20 if pq else 0)
    libre = h - m * 1.6 - (yb + 40) - contenido
    gap = max(60, min(240, libre / (3 if pq else 2)))
    y = yb + gap
    tm = t1 - 0.35
    with L.entra(tm, 0.45, "fade"):
        L.plano(lam.get("etiqueta_mal", "Así no"), m, y, "sans", 600, 28, MUTED)
    y += 30
    with L.entra(tm + 0.1, 0.5, "sube", dy=16, opaco=2):
        L.caja(m, y, w - 2 * m, ch, fill=BLANCO, rx=22, sombra=None, opacidad=0.55)
        yy = y + 35 + 34
        for j, ln in enumerate(ls):
            L.rico([ln], m + 42, yy, "sans", 34, GRIS_UI, tracking=0)
            wl = ancho_linea(ln, "sans", 34)
            with L.entra(tm + 0.45 + j * 0.2, 0.35, "dibuja"):
                L.linea(m + 40, yy - 11, m + 44 + wl, yy - 11, NARANJA, 2.8)
            yy += 46
    tx = tm + 0.45 + len(ls) * 0.2 + 0.05
    with L.entra(tx, 0.4, "escala", centro=(w - m - 53, y + ch / 2)):
        L.icono("x", w - m - 70, y + (ch - 34) / 2, 34, NARANJA, 3)
    y += ch + gap
    tb = tx + 0.1
    with L.entra(tb, 0.45, "fade"):
        L.plano(lam.get("etiqueta_bien", "Mejor así"), m, y, "sans", 600, 28, TINTA)
    y += 30
    with L.entra(tb + 0.05, 0.55, "sube", dy=24, opaco=2.5):
        tarjeta_prompt_mono(L, m, y, w - 2 * m, lam["bien"], lam.get("rotulo", "Prompt"), escribe=tb + 0.35)
    if pq:
        with L.entra(L.ultimo - 0.45, 0.5, "sube"):
            L.rico(pq, m, y + hh + gap + 20, "serif", 42, TINTA, 1.22, tracking=-0.4)


def l_convocatoria(L, lam, ctx):
    """Convocatoria: pestaña de estado, pregunta de elegibilidad, titular serif, píldoras
    con fecha y lugar, y una foto que se sale por la esquina inferior derecha."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    y = m
    # pestaña de estado
    est = lam.get("estado")
    if ctx.get("life"):
        with L.fijo():
            L.logo("claudetec.svg", m, y + 8, 270)
    if est:
        tw = ancho(est, "sans", 500, 24) + 74
        xe = (w - m - tw) if ctx.get("life") else m
        with L.entra(0.0, 0.45, "fade"):
            L.caja(xe, y, tw, 52, fill=BLANCO, rx=26, sombra=None)
            L.capas.append(f'<circle cx="{xe + 30}" cy="{y + 26}" r="8" fill="{ESTADO}"/>')
            L.plano(est, xe + 50, y + 34, "sans", 500, 24, TINTA)
    y += 140
    t0 = 0.15
    # Clawd junto a la fecha: el texto deja libre una columna a la derecha para que quepa de pie
    reserva = _reserva_clawd(lam, w)
    if lam.get("pregunta"):
        ls = envolver_rico(lam["pregunta"], "serif-it", 40, w - 2 * m - reserva)
        with L.palabras(0.15, por=0.07):
            y = L.rico(ls, m, y, "serif-it", 40, MUTED, 1.2, tracking=-0.3) + 40
        t0 = L.ultimo - 0.15
    with L.palabras(t0):
        yb, px = _titulo(L, ctx, lam["titulo"], y - 20, ancla="start", max_lineas=3, px_max=98, px_min=62,
                         ancho_max=(w - 2 * m - reserva) if reserva else None)
    t1 = L.ultimo
    y = yb + 26
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 30, min(w * 0.78 - m, w - 2 * m - reserva))
        with L.entra(t1 - 0.15, 0.5, "sube"):
            y = L.rico(ls, m, y + 30, "sans", 30, TINTA, 1.35, tracking=0) + 20
    y += 34
    x = m
    for k, (ic, txt) in enumerate(lam.get("datos", [])):
        pw = ancho(txt, "sans", 500, 24) + 2 * 18 + 25 + 11
        if x + pw > w - m - reserva:
            x = m; y += 66
        with L.entra(t1 + 0.05 + k * 0.12, 0.45, "sube", dy=10):
            pw = L.pildora(txt, x, y, 24, icono=ic)
        if ic == "calendario" or L.fecha is None:
            L.fecha = (x, y, pw, 48)
        x += pw + 14
    y += 66
    if lam.get("foto"):
        fy = max(y + 50, h * 0.56)
        with L.entra(t1 - 0.3, 0.7, "sube", dy=70, opaco=2.5):
            L.foto_bloque(lam["foto"], w * 0.40, fy, w * 0.66, h - fy + 40, rx=30, sombra=True,
                          foco=lam.get("foco", "xMidYMax"), inicio=_ini(lam))
        L.repisas.append((w * 0.40, w, fy))
    if lam.get("logo", True) and not ctx.get("life"):
        with L.fijo():
            L.logo("claudetec.svg", m, h - m - 30, 210)
    if lam.get("pie"):
        with L.entra(L.fin_anim - 0.1, 0.45, "fade"):
            L.plano(lam["pie"], m, h - m - (110 if ctx.get("life") else 66), "sans", 500, 24, TINTA)


def l_evento(L, lam, ctx):
    """Evento: titular serif grande a la izquierda, subtítulo serif, píldora de fecha con
    calendario; agenda en mono con líneas guía; captura o foto que sangra por una esquina."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    con_foto = bool(lam.get("foto"))
    reserva = _reserva_clawd(lam, w)          # columna libre a la derecha para Clawd junto a la fecha
    with L.palabras(0.15):
        yb, px = _titulo(L, ctx, lam["titulo"], m * 1.6, ancla="start", max_lineas=3, px_max=104, px_min=64,
                         ancho_max=w - 2 * m - max(120, reserva))
    t1 = L.ultimo
    y = yb + 10
    if lam.get("subtitulo"):
        ls = envolver_rico(lam["subtitulo"], "serif", 40, w - 2 * m - max(80, reserva))
        with L.entra(t1 - 0.2, 0.5, "sube"):
            y = L.rico(ls, m, y + 48, "serif", 40, MUTED, 1.2, tracking=-0.4) + 20
    y += 40
    x = m
    for k, (ic, txt) in enumerate(lam.get("datos", [])):
        pw = ancho(txt, "sans", 500, 25) + 2 * 19 + 26 + 11
        if x + pw > w - m - reserva:
            x = m; y += 68
        with L.entra(t1 + k * 0.12, 0.45, "sube", dy=10):
            pw = L.pildora(txt, x, y, 25, icono=ic)
        if ic == "calendario" or L.fecha is None:
            L.fecha = (x, y, pw, 50)
        x += pw + 14
    agenda = lam.get("agenda", [])
    if agenda:
        pxa = 27 if con_foto else 31
        fin = h * 0.58 if con_foto else h - m * 1.4
        paso = min(100 if con_foto else 140, max(58, (fin - y - 150) / len(agenda)))
        y += 110 if con_foto else 150
        for k, (lugar, cuando) in enumerate(agenda):
            ta = t1 + 0.3 + k * 0.18
            with L.entra(ta, 0.45, "fade"):
                L.plano(lugar, m, y, "mono", 400, pxa, TINTA)
            a = ancho(lugar, "mono", 400, pxa)
            b = ancho(cuando, "mono", 400, pxa)
            with L.entra(ta + 0.1, 0.5, "dibuja"):
                L.linea(m + a + 20, y - 9, w - m - b - 20, y - 9, "#bdb6aa", 2)
            with L.entra(ta + 0.35, 0.4, "fade"):
                L.plano(cuando, w - m, y, "mono", 400, pxa, TINTA, ancla="end")
            y += paso
    if con_foto:
        fy = max(y + 30, h * 0.60)
        fx = (m + 200 + 60) if ctx.get("life") else m * 1.8   # deja libre la esquina del bloque LiFE
        with L.entra(t1 - 0.3, 0.7, "sube", dy=70, opaco=2.5):
            # un video se recorta al pedazo que se ve (sin agrandarlo de más); la foto, como siempre
            vw, vh = (w - fx + 40, h - fy + 40) if es_video(lam["foto"]) else (w, h)
            L.foto_bloque(lam["foto"], fx, fy, vw, vh, rx=30, sombra=True, foco=lam.get("foco", "xMidYMax"),
                          inicio=_ini(lam))
        L.repisas.append((fx, w, fy))
    if lam.get("logo", True):
        with L.fijo():
            L.logo("claudetec.svg", m, m * 0.75, 270 if ctx.get("life") else 190)


def l_texto(L, lam, ctx):
    """Solo información: un párrafo serif grande a la izquierda, con marcatexto detrás de
    2 a 4 palabras (lo que se lleva el lector). Sin foto ni tarjeta. El tamaño se elige para
    que el párrafo ocupe cerca del 60 % del alto: un texto chico en medio de la lámina se ve
    vacío, no limpio. Con movimiento: el párrafo aparece palabra por palabra y luego el
    marcatexto crece de izquierda a derecha detrás de las palabras."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    texto = lam["texto"]
    marca = lam.get("marcar")
    px, ls = 50, balancear(texto, "serif", 50, w - 2 * m)
    for cand in range(100, 49, -2):
        prueba = balancear(texto, "serif", cand, w - 2 * m)
        if cand * 1.16 * len(prueba) <= h * (0.44 if lam.get("clawd") else 0.56):
            px, ls = cand, prueba
            break
    lh = px * 1.16
    total = lh * len(ls)
    y0 = (h - total) / 2 + px * 0.8 - (30 if lam.get("pie") else 0) - (h * 0.08 if lam.get("clawd") else 0)
    n_pal = sum(len(ln) for ln in ls)
    por = min(0.07, 1.7 / max(1, n_pal))
    t_marca = 0.2 + max(0, n_pal - 1) * por + 0.35 - 0.1
    if marca:
        limpia = lambda xs: [re.sub(r"[.,:;]", "", p).lower() for p in xs]
        objetivo = limpia(marca.split())
        # posiciones globales de cada palabra (línea, índice)
        pos = [(i, j) for i, ln in enumerate(ls) for j in range(len(ln))]
        palabras = limpia([p for ln in ls for p, _ in ln])
        for k in range(len(palabras) - len(objetivo) + 1):
            if palabras[k:k + len(objetivo)] == objetivo:
                tramo = pos[k:k + len(objetivo)]
                for q, i in enumerate(sorted(set(t[0] for t in tramo))):
                    js = [t[1] for t in tramo if t[0] == i]
                    ln = ls[i]
                    j0, j1 = js[0], js[-1] + 1
                    xa = m + ancho_linea(ln[:j0], "serif", px) + (ancho(" ", "serif", 400, px) if j0 else 0)
                    wa = ancho_linea(ln[j0:j1], "serif", px)
                    ya = y0 + i * lh - px * 0.62
                    with L.entra(t_marca + q * 0.45, 0.55, "barre", caja=(xa - 8, ya - 2, wa + 18, px * 0.62 + 8)):
                        L.resaltador(xa, ya, wa, px * 0.62)
                break
    with L.palabras(0.2, por=por):
        L.rico(ls, m, y0, "serif", px, TINTA, 1.16, tracking=-0.8)
    if lam.get("pie"):
        with L.entra(t_marca, 0.45, "fade"):
            L.plano(lam["pie"], m, h - m, "sans", 500, 26, MUTED)
    if lam.get("logo") or ctx.get("life"):
        with L.fijo():
            L.logo("claudetec.svg", m, m * 0.8, 270 if ctx.get("life") else 200)


def l_cierre(L, lam, ctx):
    """Cierre: logo arriba, frase serif grande al centro, enlace en tarjeta y el aviso del grupo.
    La frase se agranda hasta ocupar el centro para no dejar una franja vacía."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    claro = not ctx["sobre_foto"]
    color = TINTA if claro else BLANCO
    with L.fijo():
        L.logo("claudetec.svg" if claro else "claudetec--claro.svg", w / 2, m * 1.5, 360, ancla="middle")
    px, ls = 56, balancear(lam["frase"], "serif", 56, w - 2.2 * m)
    for cand in range(124, 55, -2):
        prueba = balancear(lam["frase"], "serif", cand, w - 2.2 * m)
        if len(prueba) <= 4 and cand * 1.08 * len(prueba) <= h * 0.44:
            px, ls = cand, prueba
            break
    bloque = px * 1.08 * len(ls) + (150 if lam.get("enlace") else 0) + (90 if lam.get("datos") else 0)
    y = (h - bloque) / 2 + px * 0.8
    with L.palabras(0.2, por=0.1):
        yb = L.rico(ls, w / 2, y, "serif", px, color, 1.08, ancla="middle", tracking=-1.2)
    t1 = L.ultimo
    if lam.get("enlace"):
        tw = ancho(lam["enlace"], "sans", 500, 34) + 150
        x = (w - tw) / 2
        y = yb + 90
        L.repisas.append((x + 50, x + tw - 50, y))
        with L.entra(t1 - 0.1, 0.5, "escala", centro=(w / 2, y + 50)):
            L.caja(x, y, tw, 100, rx=50)
            L.icono("globo", x + 40, y + 31, 38)
            L.plano(lam["enlace"], x + 100, y + 63, "sans", 500, 34, TINTA)
    if lam.get("datos"):
        # píldoras con contorno bajo el enlace (fecha de cierre, lugar), centradas
        px_d = 26
        anchos = [ancho(t, "sans", 500, px_d) + round(px_d * 1.5) + round(px_d * 1.05) + px_d * 0.45 for _, t in lam["datos"]]
        xd = (w - sum(anchos) - 16 * (len(anchos) - 1)) / 2
        yd = (yb + 90 + 100 + 44) if lam.get("enlace") else yb + 60
        with L.entra(t1 + 0.15, 0.45, "fade"):
            for (ico, t), aw_ in zip(lam["datos"], anchos):
                L.pildora(t, xd, yd, px_d, icono=ico, stroke=color, color=color)
                xd += aw_ + 16
    if lam.get("aviso"):
        with L.entra(t1 + 0.2, 0.5, "fade"):
            if ctx.get("life"):
                # el bloque LiFE ocupa la esquina derecha: el aviso se va a la izquierda
                ls = envolver_rico(lam["aviso"], "sans", 21, w - 2 * m - 340)
                L.rico(ls, m, h - m * 0.85 - 21 * 1.3 * (len(ls) - 1), "sans", 21, color if not claro else MUTED, 1.3,
                       tracking=0)
            else:
                ls = envolver_rico(lam["aviso"], "sans", 22, w - 2.4 * m)
                L.rico(ls, w / 2, h - m - 22 * 1.3 * (len(ls) - 1), "sans", 22, color if not claro else MUTED, 1.3,
                       ancla="middle", tracking=0)


def _foco_k(lam, k):
    focos = lam.get("focos") or []
    return (focos[k] if k < len(focos) and focos[k] else None) or lam.get("foco", "xMidYMid")


def l_collage(L, lam, ctx):
    """Varias fotos o videos en una lámina, con el titular arriba. Disposiciones:
    mosaico (una pieza grande y las demás en columna, se sale por un borde), tira (3 a 4
    piezas altas lado a lado que se salen por izquierda y derecha) y pila (tarjetas de foto
    apiladas como documentos, giradas 3 a 5 grados, la de enfrente derecha).
    Con movimiento: las piezas aparecen escalonadas (0.2 s) y cada una se acerca 3 % despacio;
    en la pila las tarjetas caen una por una sobre el montón."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    disp = lam.get("disposicion", "mosaico")
    if disp not in ("mosaico", "tira", "pila"):
        raise SystemExit(f"collage: disposición «{disp}» desconocida (mosaico, tira o pila).")
    med = list(lam["medios"])[:4]
    n = len(med)
    if n < 2:
        raise SystemExit("collage: necesita de 2 a 4 medios.")
    life = ctx.get("life")
    centrado = disp == "pila"
    y = m * 1.25
    if lam.get("logo") or life:
        ancho_logo = 270 if life else 200
        with L.fijo():
            alto_logo = L.logo("claudetec.svg", m, m * 0.75, ancho_logo)
        y = m * 0.75 + alto_logo + 56
    with L.palabras(0.15):
        yb, px = _titulo(L, ctx, lam["titulo"], y, ancla="middle" if centrado else "start", max_lineas=3,
                         px_max=78, px_min=52)
    t1 = L.ultimo
    if lam.get("texto"):
        ls = envolver_rico(lam["texto"], "sans", 29, w - 2.4 * m)
        with L.entra(t1 - 0.15, 0.5, "sube"):
            yb = L.rico(ls, w / 2 if centrado else m, yb + 34, "sans", 29, MUTED, 1.35,
                        ancla="middle" if centrado else "start", tracking=0) + 10
    y0 = yb + 56
    # abajo: pie y bloque LiFE comparten franja; sin ellos el mosaico se sale por abajo
    cd = _cfg_clawd(lam)
    esquina = bool(cd) and cd.get("posicion", "esquina-inf-der").startswith("esquina")
    franja = bool(lam.get("pie") or life)
    y_pie = h - m * 0.85
    y1 = (y_pie - 32 - 44) if franja else (h - m * 0.9)
    if esquina and cd:
        # Clawd en una esquina de abajo: el collage le deja el hueco
        _, _, ih, _ = _medidas_clawd(cd, w)
        y1 = min(y1, h - m * 0.7 - ih - 24)
    ta = t1 - 0.25
    if disp == "mosaico":
        sale_abajo = not franja and not esquina
        x0, x1 = m, (w - m if sale_abajo else w + 70)
        yf = h + 40 if sale_abajo else y1
        g = 18
        big = (x1 - x0 - g) * (0.56 if n == 2 else 0.58)
        cajas = [(x0, y0, big, yf - y0)]
        resto = n - 1
        hc = (yf - y0 - g * (resto - 1)) / resto
        for k in range(resto):
            cajas.append((x0 + big + g, y0 + k * (hc + g), x1 - x0 - big - g, hc))
        L.repisas.append((x0, x0 + big, y0))
        for k, (x, y, cw, ch) in enumerate(cajas):
            with L.entra(ta + k * 0.2, 0.6, "sube", dy=40, opaco=2.5):
                L.foto_bloque(med[k], round(x, 1), round(y, 1), round(cw, 1), round(ch, 1), rx=24,
                              sombra="sombra2", foco=_foco_k(lam, k), inicio=_ini(lam, k), acercar=0.03)
    elif disp == "tira":
        g = 18
        sangria = 0.075 * w
        tw = (w + 2 * sangria - g * (n - 1)) / n
        th = min(y1 - y0, tw * 2.0)
        yt = y0 + max(0, (y1 - y0 - th) / 2)
        for k in range(n):
            x = -sangria + k * (tw + g)
            with L.entra(ta + k * 0.2, 0.6, "sube", dy=40, opaco=2.5):
                L.foto_bloque(med[k], round(x, 1), round(yt, 1), round(tw, 1), round(th, 1), rx=24,
                              sombra="sombra2", foco=_foco_k(lam, k), inicio=_ini(lam, k), acercar=0.03)
        mid = (n - 1) // 2
        L.repisas.append((-sangria + mid * (tw + g), -sangria + mid * (tw + g) + tw, yt))
        L.repisas.append((-sangria + (n - 1) * (tw + g), w, yt))
    else:   # pila
        if cd and cd["posicion"] == "repisa":
            # Clawd se para en la tarjeta de enfrente: se le deja el alto que sobresale de la pila
            y0 += max(0, _medidas_clawd(cd, w)[3] - 90)
        # Ronda 8: con tarjetas de 0.72 de alto y 40 px de desfase, las de atrás eran una
        # rebaba y quedaba un cuarto de lámina vacío abajo. Ahora la tarjeta crece hacia
        # abajo hasta 0.84 de su ancho y las de atrás se abren en abanico para que se vean.
        cw = w * 0.66
        hueco = y1 - y0
        ch = min(cw * 0.84, hueco - 110)
        if ch < cw * 0.6:
            cw = (hueco - 110) / 0.6
            ch = cw * 0.6
        cx, cy = w / 2, y0 + 50 + (hueco - 50) / 2
        angs = {2: [5, 0], 3: [-6, 5, 0], 4: [5, -6, 3, 0]}[n]
        desp = {2: [(70, -46), (0, 0)], 3: [(-92, -52), (88, -30), (0, 0)],
                4: [(80, -66), (-92, -48), (60, -24), (0, 0)]}[n]
        for k in range(n):                 # 0 = la de atrás; la última va enfrente y derecha
            dx, dy = desp[k]
            x, y = cx - cw / 2 + dx, cy - ch / 2 + dy
            with L.entra(ta + k * 0.22, 0.55, "sube", dy=-90, opaco=3):
                if angs[k]:
                    L.capas.append(f'<g transform="rotate({angs[k]} {cx + dx:.1f} {cy + dy:.1f})">')
                L.foto_bloque(med[k], round(x, 1), round(y, 1), round(cw, 1), round(ch, 1), rx=24,
                              sombra="sombra", foco=_foco_k(lam, k), inicio=_ini(lam, k), acercar=0.03)
                if angs[k]:
                    L.capas.append("</g>")
        L.repisas.append((cx - cw / 2, cx + cw / 2, cy - ch / 2, 70))   # asoman las de atrás
    if lam.get("pie"):
        with L.entra(L.fin_anim - 0.2, 0.45, "fade"):
            if centrado and not life:
                L.plano(lam["pie"], w / 2, y_pie, "sans", 500, 26, MUTED, ancla="middle")
            else:
                L.plano(lam["pie"], m, y_pie, "sans", 500, 26, MUTED)


TIPOS = {"portada": l_portada, "paso": l_paso, "pasos": l_pasos, "nivel": l_nivel, "tabla": l_tabla,
         "resultado": l_resultado, "practica": l_practica, "convocatoria": l_convocatoria,
         "evento": l_evento, "texto": l_texto, "cierre": l_cierre, "collage": l_collage}

_SERIOS = None


def _serios(encargo, lam):
    """Carga laminas_serios.py (tipos de ciencia y tema navidad) la primera vez que se pide.
    Devuelve el módulo, o None si el encargo no lo necesita y todavía no se ha cargado."""
    global _SERIOS
    if lam["tipo"] == "codigo" and "codigo" not in TIPOS:
        import laminas_codigo                       # lámina de prompt o código (diez diseños)
        TIPOS.update(laminas_codigo.TIPOS_CODIGO)
    if (lam["tipo"] == "escena" or lam.get("animacion")) and "escena" not in TIPOS:
        import laminas_animacion                    # animaciones de pixel art (escena y campo `animacion`)
        TIPOS.update(laminas_animacion.TIPOS_ANIMACION)
    if lam["tipo"] == "vacante" and "vacante" not in TIPOS:
        import laminas_convocatoria                 # convocatoria de puestos (cinco diseños)
        TIPOS.update(laminas_convocatoria.TIPOS_VACANTE)
    if _SERIOS is None and (lam["tipo"] not in TIPOS or encargo.get("tema") or lam.get("tema")):
        import laminas_serios
        TIPOS.update(laminas_serios.TIPOS_SERIOS)
        _SERIOS = laminas_serios
    if lam["tipo"] not in TIPOS:
        raise SystemExit(f"Tipo de lámina «{lam['tipo']}» desconocido: {', '.join(TIPOS)}.")
    return _SERIOS


# ---------------------------------------------------------------- bloque LiFE

def bloque_life(L, ruta, ctx, lam):
    """Bloque LiFE (Tec) en la esquina inferior derecha, más chico que el logo del grupo.
    Sobre foto va encima de una placa blanca sólida para que se vea completo y con sus colores.
    El archivo no viene en este repo: se pasa la ruta al PNG (versión negra; sobre fondo
    desenfocado se busca la blanca junto a ella)."""
    from PIL import Image
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    ruta = ruta if os.path.isabs(ruta) else os.path.join(RAIZ, ruta)
    if ctx["sobre_foto"] or ctx.get("oscuro"):
        alt = ruta.replace("negro", "blanco")
        if os.path.exists(alt):
            ruta = alt
    iw, ih = Image.open(ruta).size
    ancho_l = 200   # siempre menor que el logo del grupo (270 cuando hay LiFE)
    alto_l = ancho_l * ih / iw
    x, y = w - m - ancho_l, h - m * 0.85 - alto_l
    if (lam["tipo"] in ("convocatoria", "evento") and lam.get("foto")) or ctx.get("life_izq"):
        # la foto ocupa la esquina derecha: el bloque se pasa a la izquierda, sobre fondo liso,
        # para no tapar a nadie ni necesitar placa (una lámina puede pedirlo con ctx["life_izq"])
        x = m
    b64 = base64.b64encode(open(ruta, "rb").read()).decode()
    L.capas.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{ancho_l}" height="{alto_l:.1f}" '
                   f'href="data:image/png;base64,{b64}"/>')


# ---------------------------------------------------------------- Clawd

TIPOS_CLAWD = ("portada", "convocatoria", "evento", "cierre", "texto", "collage", "vacante")
POSICIONES_CLAWD = ("esquina-inf-der", "esquina-inf-izq", "repisa", "junto-fecha")
_SITIOS_CLAWD = {}


def _cfg_clawd(lam):
    d = lam.get("clawd")
    if not d:
        return None
    if isinstance(d, str):
        d = {"pose": d}
    pose = d.get("pose", "base")
    if pose not in medios.POSES:
        raise SystemExit(f"Pose de Clawd «{pose}» desconocida: {', '.join(medios.POSES)}.")
    pos = d.get("posicion", "esquina-inf-der")
    if pos not in POSICIONES_CLAWD:
        raise SystemExit(f"Posición de Clawd «{pos}» desconocida: {', '.join(POSICIONES_CLAWD)}.")
    return {**d, "pose": pose, "posicion": pos}


def _medidas_sil(sil, f):
    """(factor, ancho, alto, pies) de una silueta de pixel art a f px por celda: pies es el alto hasta
    la última fila pintada (la base de las patas de Clawd, la base de un icono)."""
    import numpy as np
    filas = np.nonzero(sil.any(1))[0]
    return f, sil.shape[1] * f, sil.shape[0] * f, (int(filas[-1]) + 1) * f


def _medidas_clawd(d, w, factor=None):
    """(factor, ancho, alto, pies) de la imagen de Clawd: pies es el alto hasta la base de las patas."""
    f = factor or medios.factor_clawd(d["pose"], d.get("ancho"), w)
    return _medidas_sil(medios.silueta_clawd(d["pose"]), f)


def _reserva_clawd(lam, w):
    """Ancho que el texto deja libre a la derecha cuando Clawd va junto a la fecha."""
    d = _cfg_clawd(lam)
    if not d or d["posicion"] != "junto-fecha":
        return 0
    return _medidas_clawd(d, w)[1] + 40


def _png_de(svg):
    import io
    import numpy as np
    import resvg_py
    from PIL import Image
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg, font_dirs=[F]))
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(np.int16)


def _sitio_clawd(L, lam, ctx, d):
    return _sitio_pixel(L, lam, ctx, d["posicion"], medios.silueta_clawd(d["pose"]),
                        medios.factor_clawd(d["pose"], d.get("ancho"), L.w), medios.minimo_factor(d["pose"], L.w),
                        "Clawd")


def _sitio_pixel(L, lam, ctx, pedida, sil, f0, fmin, quien):
    """Busca dónde va Clawd en la lámina fija ya pintada: prueba la posición pedida y sus
    variantes (sube por el costado, corre por el canto de la tarjeta), luego las otras, y por
    último lo achica hasta el mínimo. Un sitio vale si su silueta (todos sus cuadros juntos, con
    un margen) no pisa nada que no sea fondo, y queda lejos de los logos y del bloque LiFE.
    Devuelve (x, y, factor, apoyado, aviso)."""
    import numpy as np
    w, h, m = L.w, L.h, ctx["m"]
    cab = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>'
           + "".join(L.defs) + "</defs>")
    fondo = L.capas[:L.fondo_n]
    a_fondo = _png_de(cab + "".join(fondo) + "</svg>")
    a_todo = _png_de(L.svg())
    a_fijo = _png_de(cab + "".join(fondo) + "".join(c for c in L.capas[L.fondo_n:] if isinstance(c, Fijo)) + "</svg>")
    cont = (np.abs(a_todo - a_fondo).max(-1) > 18).astype(np.int32)
    fijo = (np.abs(a_fijo - a_fondo).max(-1) > 18).astype(np.int32)
    if ctx.get("life"):
        # el bloque LiFE se pinta después de la lámina: aquí se reserva su caja para que
        # Clawd no le caiga encima (misma posición que bloque_life)
        from PIL import Image as _Im
        lw, lh = _Im.open(ctx["life"] if os.path.isabs(ctx["life"]) else os.path.join(RAIZ, ctx["life"])).size
        al = 200 * lh / lw
        lx = m if ((lam["tipo"] in ("convocatoria", "evento") and lam.get("foto")) or ctx.get("life_izq")) else w - m - 200
        ly = h - m * 0.85 - al
        fijo[int(ly):int(ly + al), int(lx):int(lx + 200)] = 1
    ii_c = np.pad(cont.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    ii_f = np.pad(fijo.cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def suma(ii, x0, y0, x1, y1):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(w, int(x1)), min(h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return 0
        return ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]

    celdas = list(zip(*np.nonzero(sil)))

    def libre(x, y, f, apoyado, pies):
        """apoyado: None si va suelto; si va parado en un canto, cuántos px arriba del canto puede
        tocar lo que hay detrás (la pila deja asomar las tarjetas de atrás)."""
        if x < 0 or x + sil.shape[1] * f > w or y < 0:
            return False
        if y + sil.shape[0] * f > h:
            return False
        mg, mf = 16, 56
        abajo = 0 if apoyado is not None else mg      # parado en un canto: las patas lo tocan
        tope = y + pies - (apoyado or 0)              # debajo de aquí no se revisa el contenido
        for (r, c) in celdas:
            x0, y0 = x + c * f, y + r * f
            x1, y1 = x0 + f, y0 + f
            yb = min(y1 + abajo, tope) if apoyado is not None else y1 + abajo
            if yb > y0 - mg and suma(ii_c, x0 - mg, y0 - mg, x1 + mg, yb) > 6:
                return False
            if suma(ii_f, x0 - mf, y0 - mf, x1 + mf, y1 + mf) > 0:
                return False
        return True

    def candidatos(pos, f, iw, ih, pies):
        out = []
        if pos.startswith("esquina"):
            der = pos.endswith("der")
            xs = [w - m * 0.8 - iw, w - m * 1.6 - iw] if der else [m * 0.8, m * 1.6]
            for dy in range(0, int(h * 0.42), 12):
                for x in xs:
                    out.append((x, h - m * 0.7 - pies - dy, None))
        elif pos == "repisa":
            for rep in L.repisas:
                x1, x2, yt = rep[:3]
                holgura = rep[3] if len(rep) > 3 else 12
                a, b = max(x1, m * 0.5), min(x2, w - m * 0.5)
                xd = b - iw - 30
                while xd >= a + 30:
                    out.append((xd, yt - pies, holgura))
                    xd -= 12
        elif pos == "junto-fecha" and L.fecha:
            fx, fy, fw, fh = L.fecha
            x = fx + fw + 26
            while x + iw <= w - m * 0.5:
                out.append((x, fy + fh - pies, None))
                x += 12
            out.append((w - m * 0.6 - iw, fy + fh - pies, None))
        return out

    otras = [p for p in ("repisa", "esquina-inf-der", "esquina-inf-izq") if p != pedida]
    for f in range(f0, fmin - 1, -1):
        for pos in [pedida] + otras:
            _, iw, ih, pies = _medidas_sil(sil, f)
            for (x, y, apoyado) in candidatos(pos, f, iw, ih, pies):
                x, y = round(x), round(y)
                if libre(x, y, f, apoyado, pies):
                    aviso = None if (pos == pedida and f == f0) else \
                        f"{quien}: «{pedida}» no tenía sitio libre; va en «{pos}» a {f} px por celda."
                    return x, y, f, apoyado, aviso
    _, iw, ih, pies = _medidas_sil(sil, f0)
    c = candidatos(pedida, f0, iw, ih, pies) or candidatos("esquina-inf-der", f0, iw, ih, pies)
    x, y, apoyado = c[0]
    return round(x), round(y), f0, apoyado, f"{quien}: no hay sitio libre en la lámina; queda encimado en «{pedida}»."


def pinta_clawd(L, lam, ctx, sitio, d):
    """Clawd con su cuadro fijo (lámina) o su animación en bucle (video), entrando con la curva de
    siempre: opacidad y una subida corta; si va parado en un canto, baja hasta posarse."""
    x, y, f, apoyado, _ = sitio
    info = medios.pose_clawd(d["pose"])[0]
    _, iw, ih, _ = _medidas_clawd(d, L.w, f)
    entra = max(0.6, L.fin_anim - 0.2)
    L._marca(entra + 0.6)
    if L.t is None:
        b64 = medios.clawd_b64(d["pose"], None, f)
        L.capas.append(f'<image x="{x}" y="{y}" width="{iw}" height="{ih}" image-rendering="optimizeSpeed" '
                       f'href="data:image/png;base64,{b64}"/>')
        return
    p = prog(L.t, entra, 0.6)
    if p <= 0:
        return
    dy = 24 * (1 - p) * (-1 if apoyado is not None else 1)
    i = 0
    n = int(info.get("cuadros") or 0)
    if n > 1:
        k = int(max(0.0, L.t - entra) * float(info["fps"]))
        i = k % n if info.get("bucle", True) else min(k, n - 1)
    b64 = medios.clawd_b64(d["pose"], i if n > 1 else None, f)
    op = f' opacity="{p:.3f}"' if p < 1 else ""
    L.capas.append(f'<image x="{x}" y="{round(y + dy)}" width="{iw}" height="{ih}"{op} '
                   f'image-rendering="optimizeSpeed" href="data:image/png;base64,{b64}"/>')


# ---------------------------------------------------------------- armado

def laminas_de(encargo):
    if encargo.get("carrusel"):
        return encargo["laminas"]
    return [encargo]


def armar_lamina(encargo, i, t=None, total=None):
    """Arma la lámina i del encargo. t=None es la lámina fija; con t, el cuadro de ese segundo."""
    w, h = FORMATOS[encargo.get("formato", "post")]
    lams = laminas_de(encargo)
    n = len(lams)
    lam = lams[i]
    color = FONDOS.get(encargo.get("fondo", "greige"), encargo.get("fondo", "#e3dad0"))
    trazo = trazo_global(n, w, h, encargo.get("semilla", 3)) if encargo.get("trazo") else None
    fondo_lam = FONDOS.get(lam.get("fondo"), lam.get("fondo")) or color
    serios = _serios(encargo, lam)
    tema = {}
    if serios:
        fondo_lam = serios.fondo_tema(encargo, lam) or fondo_lam
    L = Lam(w, h, fondo_lam, t, total)
    if serios:
        serios.pinta_tema(L, encargo, lam, tema)      # marco del tema: capas de fondo
    foto_fondo = lam.get("foto_fondo") or (encargo.get("foto_fondo") if lam["tipo"] in ("portada", "cierre") else None)
    if foto_fondo:
        ini = _ini(lam) if lam.get("foto_fondo") else float(encargo.get("inicio_video", 0) or 0)
        L.foto_bloque(foto_fondo, 0, 0, w, h, desenfoque=True, inicio=ini)
        L.rect(0, 0, w, h, "#141413")
        L.capas[-1] = L.capas[-1].replace("/>", ' fill-opacity="0.30"/>')
        L.fondo_n = len(L.capas)
    # El trazo solo pasa por láminas con aire abajo (portada, media foto, texto suelto);
    # en las demás cruzaría listas, tablas o el titular. Una lámina puede forzarlo.
    por_defecto = lam["tipo"] in ("portada", "texto") or (lam["tipo"] == "paso" and lam.get("foto"))
    if trazo and lam.get("trazo", por_defecto):
        # animado: se dibuja solo el pedazo del trazo largo que cae en esta lámina, en ~1.1 s
        p = prog(t, 0.3, 1.1, SUAVE)
        L._marca(1.4)
        if p > 0:
            L.capas.append(f'<g transform="translate({-i * w},0)">')
            L.camino(trazo, NARANJA, 6)
            if p < 1:
                s0, s1 = tramo_en_x(trazo, i * w - 60, (i + 1) * w + 60)
                L.capas[-1] = L.capas[-1].replace(
                    "<path ", f'<path stroke-dasharray="{(s1 - s0) * p:.1f} {largo_trazo(trazo) * 2:.0f}" '
                              f'stroke-dashoffset="{-s0:.1f}" ', 1)
            L.capas.append("</g>")
    # en un carrusel, el bloque va en la primera lámina y en el cierre
    cierre = lam["tipo"] == "cierre" or lam.get("parte") == "cierre"
    life = lam.get("life") or (encargo.get("life") if (n == 1 or i == 0 or cierre) else None)
    ctx = {"w": w, "h": h, "m": margen(w), "i": i, "n": n, "sobre_foto": bool(foto_fondo), "life": life, **tema}
    TIPOS[lam["tipo"]](L, lam, ctx)
    with L.fijo():                       # el bloque LiFE nunca se anima ni se transparenta
        if life:
            bloque_life(L, life, ctx, lam)
        if encargo.get("contador") and n > 1 and not life:
            L.plano(f"{i + 1}/{n}", w - ctx["m"], h - ctx["m"] * 0.55, "sans", 500, 22,
                    BLANCO if foto_fondo else MUTED, ancla="end")
    if lam.get("animacion") and lam["tipo"] != "escena":
        import laminas_animacion                    # animación de pixel art suelta (campo `animacion`)
        laminas_animacion.superpone(L, encargo, i, lam, ctx)
    cd = _cfg_clawd(lam)
    if cd:
        # el sitio se busca una vez, en la lámina fija, y el video usa el mismo
        clave = (json.dumps(encargo, sort_keys=True, ensure_ascii=False), i)
        if clave not in _SITIOS_CLAWD:
            if t is None:
                _SITIOS_CLAWD[clave] = _sitio_clawd(L, lam, ctx, cd)
                if _SITIOS_CLAWD[clave][4]:
                    print("  AVISO", _SITIOS_CLAWD[clave][4])
            else:
                armar_lamina(encargo, i)
        pinta_clawd(L, lam, ctx, _SITIOS_CLAWD[clave], cd)
    return L


def se_anima(encargo, lam, forzar=False):
    """`animar` en la lámina manda; si no, el del encargo o --animar."""
    if "animar" in lam:
        return bool(lam["animar"])
    return bool(forzar or encargo.get("animar"))


def animar_lamina(encargo, i, base, vista=False, cuadros=True):
    """Saca <base>.mp4 (1080x1350, 30 fps, H.264) y, si `cuadros`, <base>-cuadros.jpg."""
    import time
    import resvg_py
    from movimiento import FPS, duracion, armar_video, tiempos_hoja, hoja_cuadros
    t0 = time.time()
    ensayo = armar_lamina(encargo, i, t=0.0)          # solo para saber cuándo acaban las entradas
    fin = ensayo.fin_anim
    # Láminas con escena larga (codigo, pasos con estilo): si las entradas no caben en el clip de
    # 7 s, el reloj corre más rápido (k > 1) en vez de cortar lo último (notas, flechas).
    lam = laminas_de(encargo)[i]
    k = 1.0
    if (lam["tipo"] in ("codigo", "vacante") or (lam["tipo"] == "pasos" and lam.get("estilo"))) and fin > 4.2:
        k = fin / 4.2
        fin = 4.2
    total = duracion(fin)
    fps = 15 if vista else FPS
    n_cuadros = round(total * fps)
    fondo = None
    svgs = []
    for c in range(n_cuadros):
        L = armar_lamina(encargo, i, c / fps * k, total * k)
        if L.fondo_n > 1 and not L.fondo_movil:
            # la foto de fondo desenfocada es cara de rasterizar: se hace una vez y se pega como imagen
            if fondo is None:
                svg_f = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{L.w}" height="{L.h}" '
                         f'viewBox="0 0 {L.w} {L.h}"><defs>' + "".join(L.defs) + "</defs>"
                         + "".join(L.capas[:L.fondo_n]) + "</svg>")
                import io
                from PIL import Image
                im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg_f, font_dirs=[F]))))
                buf = io.BytesIO()
                im.convert("RGB").save(buf, "JPEG", quality=92)
                fondo = base64.b64encode(buf.getvalue()).decode()
            L.capas[:L.fondo_n] = [f'<image x="0" y="0" width="{L.w}" height="{L.h}" '
                                   f'href="data:image/jpeg;base64,{fondo}"/>']
            L.fondo_n = 1
        svgs.append(L.svg())
    pngs, unicos = armar_video(svgs, base + ".mp4", F, fps, 0.5 if vista else 1.0)
    if cuadros:
        sel = []
        for ts in tiempos_hoja(fin, total):
            c = min(n_cuadros - 1, max(0, round(ts * fps)))
            sel.append((c / fps, pngs[c]))
        hoja_cuadros(sel, base + "-cuadros.jpg", fps)
    mb = os.path.getsize(base + ".mp4") / 1e6
    print(f"{os.path.basename(base)}.mp4: {total:.1f} s, entradas hasta {fin:.1f} s, {n_cuadros} cuadros "
          f"({unicos} distintos), {mb:.2f} MB, {time.time() - t0:.0f} s de render")
    return base + ".mp4"


def componer_laminas(encargo, carpeta, nombre="pieza", animar=False, vista=False, cuadros=True):
    """PNG y SVG de cada lámina (el estado final). Las láminas con `animar` (o todas con
    animar=True) sacan además <nombre>-N.mp4. Devuelve las rutas de los PNG."""
    import resvg_py
    os.makedirs(carpeta, exist_ok=True)
    lams = laminas_de(encargo)
    n = len(lams)
    salidas = []
    for i, lam in enumerate(lams):
        L = armar_lamina(encargo, i)
        svg = L.svg()
        base = os.path.join(carpeta, f"{nombre}-{i + 1}" if n > 1 else nombre)
        open(base + ".svg", "w", encoding="utf-8").write(svg)
        png = bytes(resvg_py.svg_to_bytes(svg_string=svg, font_dirs=[F]))
        open(base + ".png", "wb").write(png)
        salidas.append(base + ".png")
        if se_anima(encargo, lam, animar):
            animar_lamina(encargo, i, base, vista, cuadros)
    return salidas


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Encargo JSON -> láminas 4:5 de ClaudeTec (PNG + SVG; MP4 si se anima).")
    ap.add_argument("encargo")
    ap.add_argument("salida")
    ap.add_argument("--animar", action="store_true", help="anima todas las láminas (MP4 además del PNG)")
    ap.add_argument("--vista", action="store_true", help="video a mitad de tamaño y 15 fps, para revisar rápido")
    ap.add_argument("--life", help="ruta al PNG del bloque LiFE, si el encargo no la trae")
    a = ap.parse_args()
    enc = json.load(open(a.encargo, encoding="utf-8"))
    if a.life and not enc.get("life"):
        enc["life"] = a.life
    nombre = os.path.splitext(os.path.basename(a.encargo))[0]
    for s in componer_laminas(enc, a.salida, nombre, animar=a.animar, vista=a.vista):
        print(s)
