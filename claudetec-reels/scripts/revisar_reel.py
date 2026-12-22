#!/usr/bin/env python3
"""Revisa un reel de ClaudeTec contra su brief.

    python3 scripts/revisar_reel.py brief.json reel.mp4 [--life ruta/life-ge_negro_flor-color.png]

Revisa:
  - duración 6–60 s, 1080x1920, 30 fps (lee el MP4 con ffmpeg); si el brief trae
    «duracion_objetivo», que el total quede cerca (±1.5 s; ±5 s en reels de 30 s o más)
  - en reels largos (más de 20 s): 6–10 escenas, planos de 3–7 s (en pasos y carpetas
    cuenta cada elemento como un plano, de 2.8–5 s), gancho con texto en pantalla antes
    de 1.2 s, al menos 4 tipos de escena y nunca 3 escenas seguidas del mismo tipo
  - vicios del texto del brief (emoji, guion largo, mayúsculas sostenidas,
    más de un «!», frases de plantilla, titulares de más de 10 palabras)
  - que nada caiga en las zonas que tapa Reels (arriba 250 px, abajo 380 px), de dos
    maneras: con las cajas de la maqueta (texto, píldoras, tarjetas, Clawd, LiFE; con
    el zoom lento y la subida de entrada) y midiendo píxeles en cuadros renderizados
    sin fondo ni fotos, cada 0.2 s, para que no se escape ningún elemento
  - Clawd: tamaño, que no pise texto, una pose por reel, nunca en escenas de código,
    pasos, gráficas ni hallazgos, ni la bandera sobre tinta; con el tema navidad, solo en
    la variante terminal, con gorro y en un solo momento
  - tema navidad: sin nieve; aviso si hay una «foto» a sangre
  - bloque LiFE en el cierre (si falta solo avisa)
  - naranja ≤ 4 % del cuadro en cuadros muestreados
  - que ninguna escena (salvo el cierre) se quede quieta más de 2.5 s

Imprime una línea ✓/✗ por punto. Sale con 0 si todo pasa y con 1 si no.
"""
import json, os, re, subprocess, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel as R

CLICHES = ["revoluciona", "potencia tu", "descubre el poder", "no te lo pierdas", "increíble", "next level",
           "el futuro es ahora", "lleva tu", "al siguiente nivel", "imperdible", "únete a la revolución",
           "game changer", "desbloquea"]
SIGLAS = {"FEMSA", "ITESM", "CDMX", "UNESCO", "OXXO", "ITESM"}
CAMPOS_TEXTO = ("titulo", "subtitulo", "texto", "pildora", "frase", "legal", "lineas", "tarjetas", "hora",
                "pasos", "carpetas", "items", "hojas", "marco", "etiqueta_nivel",
                "hallazgo", "descripcion", "fuente", "figura", "bajada", "series", "barras", "categorias", "grupos",
                "anotacion", "referencia", "bandas", "eje_x", "eje_y", "archivo")
# guías, pasos, explicaciones, datos y divulgación seria: Claude no lo usa ahí
SIN_CLAWD = ("codigo", "pasos", "carpetas", "pila", "grafica", "hallazgos")
# límite de palabras por campo (además de los titulares de 10)
LIM_PALABRAS = {"linea_apoyo": 14, "hallazgo": 14, "descripcion": 22, "bajada": 16, "nombre": 3, "etiqueta": 5,
                "nombre_grupo": 5}
# planos de reel largo: mínimo y máximo por tipo (por defecto 3–7 s)
LIM_PLANO = {"grafica": (4.0, 8.5), "hallazgos": (4.0, 10.0), "postal": (4.0, 7.0)}
LARGO = 20.0           # a partir de aquí se revisa el ritmo de reel largo
CAMPOS_TITULAR = ("titulo", "frase", "texto")
LIM_QUIETO = 2.5
LIM_NARANJA = 0.04
ALFA_MIN = 64          # en la máscara, menos que esto son sombras suaves


def _hojas(v, donde, campo, anidado):
    """Recorre textos anidados (listas de elementos, grupos con sus elementos, ejes, anotaciones)."""
    if isinstance(v, str):
        # el «texto» de un elemento (paso, carpeta, tarjeta, hallazgo) es una línea de apoyo, no un titular
        if anidado and campo == "texto":
            campo = "linea_apoyo"
        yield donde, v, campo
    elif isinstance(v, list):
        for x in v:
            yield from _hojas(x, donde, campo, anidado)
    elif isinstance(v, dict):
        for kk, y in v.items():
            c = "nombre_grupo" if (campo == "grupos" and kk == "nombre") else kk
            yield from _hojas(y, f"{donde}.{kk}", c, True)


def textos(brief):
    for i, e in enumerate(brief["escenas"], 1):
        for k in CAMPOS_TEXTO:
            if k in e:
                yield from _hojas(e[k], f"escena {i} · {k}", k, False)


def vicios(brief):
    out = []
    todo = list(textos(brief))
    if sum(t.count("!") for _, t, _ in todo) > 1:
        out.append("Más de un signo de exclamación en el reel.")
    for donde, t, campo in todo:
        limpio = t.replace("**", "")
        if any(unicodedata.category(c) == "So" for c in limpio):
            out.append(f"Emoji o símbolo decorativo en {donde}.")
        if "—" in limpio or " – " in limpio:
            out.append(f"Guion largo en {donde}: usa coma, punto o dos puntos.")
        # un nombre de archivo (CLAUDE.md, SKILL.md) no cuenta como gritar
        for palabra in re.findall(r"\b[A-ZÁÉÍÓÚÑ]{4,}\b(?!\.[a-z]{1,4}\b)", limpio):
            if palabra not in SIGLAS:
                out.append(f"Mayúsculas sostenidas en {donde}: {palabra}.")
        bajo = limpio.lower()
        for c in CLICHES:
            if c in bajo:
                out.append(f"Frase de plantilla en {donde}: «{c}».")
        if campo in CAMPOS_TITULAR and len(limpio.split()) > 10:
            out.append(f"Titular de {len(limpio.split())} palabras en {donde}: más de 10 se lee como párrafo.")
        lim = LIM_PALABRAS.get(campo)
        if lim and len(limpio.split()) > lim:
            out.append(f"{campo.replace('_', ' ').capitalize()} de {len(limpio.split())} palabras en {donde}: "
                       f"más de {lim} no se alcanza a leer.")
    return out


def info_video(mp4):
    """Ancho, alto, fps y duración leyendo la salida de `ffmpeg -i` (no hace falta ffprobe)."""
    r = subprocess.run([R.ffmpeg_bin(), "-hide_banner", "-i", mp4], capture_output=True, text=True)
    s = r.stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    v = re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", s)
    f = re.search(r"([\d.]+) fps", s)
    return (int(v.group(1)), int(v.group(2))) if v else (0, 0), float(f.group(1)) if f else 0.0, dur


def cuadros(mp4, w=270, h=480):
    """Devuelve los cuadros del video a 1/4 de tamaño como arreglos RGB."""
    import numpy as np
    cmd = [R.ffmpeg_bin(), "-v", "error", "-i", mp4, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    out = []
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        out.append(np.frombuffer(b, dtype=np.uint8).reshape(h, w, 3))
    p.wait()
    return out


def naranja(fr, sin=None):
    """Fracción del cuadro en naranja. `sin`: caja (x0, y0, x1, y1) que no cuenta (Clawd es coral por diseño)."""
    import numpy as np
    m = np.zeros(fr.shape[:2], dtype=bool)
    for c in ((217, 119, 87), (235, 104, 52)):      # naranja de marca y naranja de datos (#eb6834)
        d = fr.astype(np.int32) - np.array(c, dtype=np.int32)
        m |= (d ** 2).sum(axis=2) < 32 ** 2
    if sin:
        x0, y0, x1, y1 = sin
        m[max(0, y0):y1, max(0, x0):x1] = False
    return float(m.mean())


def cajas_clawd(reel, w, h):
    """Caja de Clawd por escena, en la escala de los cuadros leídos, con holgura."""
    out = {}
    for i, e in enumerate(reel.escenas):
        if getattr(e, "clawd", None):
            x, y, cw, ch = e.clawd.caja()
            sx, sy = w / R.W, h / R.H
            out[i] = (int((x - 10) * sx), int((y - 30) * sy), int((x + cw + 10) * sx) + 1, int((y + ch + 10) * sy) + 1)
    return out


def pixeles_fuera(reel, paso=0.2, escala=0.5):
    """Renderiza cuadros sin fondo ni fotos y busca píxeles opacos en las franjas que tapa Reels."""
    import io
    import numpy as np
    from PIL import Image
    malos, vistos = [], set()
    sup, inf = int(R.ZONA_SUP * escala), int(R.ZONA_INF * escala)
    n = int(reel.total / paso)
    for k in range(n + 1):
        t = min(k * paso, reel.total - 0.01)
        a = np.array(Image.open(io.BytesIO(R.mascara(reel, t, escala))))[..., 3]
        filas = np.nonzero((a > ALFA_MIN).any(axis=1))[0]
        if not len(filas):
            continue
        i = reel.escena_en(t)
        if filas.min() < sup and (i, "arriba") not in vistos:
            vistos.add((i, "arriba"))
            malos.append(f"escena {i + 1} ({reel.escenas[i].tipo}) a los {t:.1f} s: algo llega a y={filas.min() / escala:.0f} "
                         f"(mínimo {R.ZONA_SUP})")
        if filas.max() >= inf and (i, "abajo") not in vistos:
            vistos.add((i, "abajo"))
            malos.append(f"escena {i + 1} ({reel.escenas[i].tipo}) a los {t:.1f} s: algo llega a y={filas.max() / escala:.0f} "
                         f"(máximo {R.ZONA_INF})")
    return malos


def solapa(a, b, holgura=0):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw + holgura and bx < ax + aw + holgura and ay < by + bh + holgura and by < ay + ah + holgura


def revisar_clawd(brief, reel, elems):
    """Reglas de uso de Clawd (sacadas de cómo lo usa Claude en su feed)."""
    problemas, poses = [], []
    con = [(i, e) for i, e in enumerate(reel.escenas) if getattr(e, "clawd", None)]
    for i, e in con:
        c = e.clawd
        nombre = f"escena {i + 1} ({e.tipo})"
        poses.append(c.pose)
        if e.tipo in SIN_CLAWD:
            problemas.append(f"{nombre}: Clawd no va en guías, pasos, explicaciones, código, gráficas ni hallazgos")
        if e.variante == "tarjeta":
            problemas.append(f"{nombre}: en el tema navidad, variante tarjeta, no va Clawd (Claude lo puso solo en la "
                             "pieza de terminal)")
        if e.variante == "terminal" and c.accesorio != "gorro":
            problemas.append(f"{nombre}: en el tema navidad (terminal) Clawd lleva el gorro")
        if c.accesorio == "gorro" and getattr(brief, "get", None) and brief.get("tema") == "navidad" \
                and e.variante != "terminal":
            problemas.append(f"{nombre}: el gorro va solo en la variante terminal del tema navidad")
        if c.accesorio == "gorro" and e.fondo in (R.FONDOS["crema"], R.FONDOS["marfil"]):
            problemas.append(f"{nombre}: el borde blanco del gorro se pierde sobre crema o marfil")
        frac = c.cuerpo_w / R.W
        if not 0.14 <= frac <= 0.26:
            problemas.append(f"{nombre}: el cuerpo de Clawd mide {frac * 100:.0f} % del ancho (15–25 %)")
        if c.cuerpo_h < c.ALTO_MIN:
            problemas.append(f"{nombre}: el cuerpo de Clawd mide {c.cuerpo_h} px de alto (mínimo {c.ALTO_MIN})")
        if c.pose in R.POSES_FONDO_CLARO and e.oscuro:
            problemas.append(f"{nombre}: la bandera (asta y damero negros) se pierde sobre tinta")
        caja = c.caja()
        for j, clase, x, y, w, h, txt in elems:
            if j == i and clase != "clawd" and solapa(caja, (x, y, w, h), 0 if c.anclado else 8):
                corto = (txt[:30] + "…") if len(txt) > 32 else txt
                problemas.append(f"{nombre}: Clawd pisa {clase} «{corto}»")
    if len(con) > 2:
        problemas.append(f"Clawd en {len(con)} escenas: uno o dos momentos por reel bastan")
    if brief.get("tema") == "navidad" and len(con) > 1:
        problemas.append("Tema navidad: Clawd con gorro en un solo momento (como «santa-clawd»)")
    if "audifonos" in poses and len(set(poses)) > 1:
        problemas.append("Se mezclan dibujos de Clawd (audífonos es otro dibujo): una sola familia por reel")
    return problemas, bool(con)


def tramos_quietos(frames, fps, ventana=0.5, umbral=0.002):
    """Tramos en que la imagen casi no cambia: compara cada cuadro con el de `ventana` s después."""
    import numpy as np
    k = max(1, round(ventana * fps))
    gris = [f.astype(np.int16).mean(axis=2) for f in frames]
    quieto = []
    for i in range(len(gris) - k):
        cambio = float((np.abs(gris[i] - gris[i + k]) > 6).mean())
        quieto.append(cambio < umbral)
    tramos, ini = [], None
    for i, q in enumerate(quieto + [False]):
        if q and ini is None:
            ini = i
        elif not q and ini is not None:
            tramos.append((ini / fps, (i - 1 + k) / fps))
            ini = None
    return tramos


def planos(reel):
    """Planos del reel: (escena, etiqueta, duración, mínimo, máximo). Pasos y carpetas cuentan un plano por elemento."""
    out = []
    for i, e in enumerate(reel.escenas):
        nombre = f"escena {i + 1} ({e.tipo})"
        if e.tipo in ("pasos", "carpetas"):
            for k in range(e.n):
                out.append((i, f"{nombre}, elemento {k + 1}", e.S, 2.8, 5.0))
        else:
            a, b = LIM_PLANO.get(e.tipo, (3.0, 7.0))
            out.append((i, nombre, e.dur, a, b))
    return out


def ritmo_largo(reel):
    """Ritmo de un reel largo (~45 s): arco, planos, variedad y gancho."""
    import io
    import numpy as np
    from PIL import Image
    res = []
    n = len(reel.escenas)
    res.append((6 <= n <= 10, f"Reel largo: {n} escenas (6–10)"))
    malos = [f"{etq}: {d:.1f} s ({a:g}–{b:g} s)" for _, etq, d, a, b in planos(reel) if not a - 0.05 <= d <= b + 0.05]
    res.append((not malos, "Planos de 3–7 s (pasos y carpetas: 2.8–5 s por elemento; gráfica hasta 8.5 s, hallazgos "
                           "hasta 10 s)" + ("" if not malos else ": " + "; ".join(malos))))
    tipos = [e.tipo for e in reel.escenas]
    seguidos = any(tipos[k] == tipos[k + 1] == tipos[k + 2] for k in range(len(tipos) - 2))
    distintos = len(set(tipos))
    res.append((distintos >= 4 and not seguidos, f"Variedad: {distintos} tipos de escena, ninguno 3 veces seguidas"))
    res.append((tipos[0] != "cierre" and tipos[-1] == "cierre", "Arco: abre con gancho y cierra con la escena «cierre»"))
    e0 = reel.escenas[0]
    if e0.tipo == "foto":
        # el pie de foto no sale en la máscara (va sobre la foto): basta con que exista, entra desde los 0.3 s
        tinta = 0.01 if e0.pie else 0.0
    else:
        a = np.array(Image.open(io.BytesIO(R.mascara(reel, 1.2, 0.5))))[..., 3]
        tinta = float((a > R_ALFA_GANCHO).mean())
    res.append((tinta > 0.004, f"Gancho: a los 1.2 s ya hay texto en pantalla ({tinta * 100:.1f} % del cuadro)"))
    return res


R_ALFA_GANCHO = 128


def revisar(brief, mp4):
    reel = R.Reel(brief)
    ok_total = True
    lineas = []

    def linea(ok, texto):
        nonlocal ok_total
        ok_total &= ok
        lineas.append(("✓ " if ok else "✗ ") + texto)

    # brief
    linea(6 <= reel.total <= 60, f"Duración del brief: {reel.total:.1f} s (6–60 s)")
    obj = brief.get("duracion_objetivo")
    if obj:
        tol = 5.0 if obj >= 30 else 1.5
        linea(abs(reel.total - obj) <= tol, f"Duración contra el objetivo: {reel.total:.1f} s para {obj:g} s (±{tol:g} s)")
    if reel.total > LARGO:
        for ok, txt in ritmo_largo(reel):
            linea(ok, txt)
    if brief.get("tema") == "navidad":
        nieve = brief.get("nieve") or any(e.get("nieve") for e in brief["escenas"])
        linea(not nieve, f"Tema navidad sin nieve (variante {brief.get('variante', 'tarjeta')})")
        fotos = [i + 1 for i, e in enumerate(reel.escenas) if e.tipo == "foto"]
        if fotos:
            lineas.append(f"⚠ Tema navidad: la escena {fotos[0]} es «foto» con \"a_sangre\" y tapa el marco del tema")
    for a in reel.avisos:
        lineas.append("ℹ " + a)
    codigos = [e for e in reel.escenas if e.tipo == "codigo"]
    if codigos:
        chico = min(e.px for e in codigos)
        partidas = sum(len(e.cont) for e in codigos)
        linea(chico >= 34, f"Código legible: letra mono de {chico} px o más (mínimo 34)"
              + (f"; {partidas} línea(s) partida(s) en dos renglones" if partidas else ""))
    vs = vicios(brief)
    linea(not vs, "Texto sin vicios" if not vs else f"Vicios de texto: {len(vs)}")
    for v in vs:
        lineas.append("    · " + v)

    elems = R.elementos(reel)
    fuera = []
    for i, clase, x, y, w, h, txt in elems:
        corto = (txt[:38] + "…") if len(txt) > 40 else txt
        tipo = f"escena {i + 1} ({reel.escenas[i].tipo}) · {clase}"
        if y < R.ZONA_SUP:
            fuera.append(f"{tipo}: «{corto}» empieza en y={y:.0f} (mínimo {R.ZONA_SUP})")
        if y + h > R.ZONA_INF:
            fuera.append(f"{tipo}: «{corto}» termina en y={y + h:.0f} (máximo {R.ZONA_INF})")
        if x < 40 or x + w > R.W - 40:
            fuera.append(f"{tipo}: «{corto}» se sale de los márgenes laterales")
    linea(not fuera, "Maqueta dentro de la zona segura de Reels (texto, píldoras, tarjetas, Clawd, LiFE)")
    for f in fuera:
        lineas.append("    · " + f)

    tapados = pixeles_fuera(reel)
    linea(not tapados, "Píxeles dentro de la zona segura en cuadros sin fondo (cada 0.2 s)")
    for f in tapados:
        lineas.append("    · " + f)

    problemas, hay_clawd = revisar_clawd(brief, reel, elems)
    if hay_clawd:
        linea(not problemas, "Clawd: tamaño, sin pisar texto, una sola pose, fuera de guías, código y datos")
        for f in problemas:
            lineas.append("    · " + f)

    cierres = [e for e in reel.escenas if e.tipo == "cierre"]
    con_life = [e for e in cierres if getattr(e, "life", None)]
    if con_life:
        e = con_life[0]
        ok = e.life_w < e.logo_w and e.life_h < e.logo_h
        linea(ok, f"Bloque LiFE en el cierre: {e.life_w}x{e.life_h} px, más chico que el logo ({e.logo_w:.0f} px), fijo")
    else:
        lineas.append("⚠ Sin bloque LiFE en el cierre: las publicaciones del grupo lo llevan (\"life\": ruta al PNG)")

    # video
    if not os.path.exists(mp4):
        linea(False, f"No existe el video {mp4}")
        return ok_total, lineas
    (vw, vh), fps, dur = info_video(mp4)
    linea((vw, vh) == (R.W, R.H), f"Tamaño {vw}x{vh} (1080x1920)")
    linea(abs(fps - R.FPS) < 0.01, f"Cuadros por segundo: {fps:g} (30)")
    linea(6 <= dur <= 60.05 and abs(dur - reel.total) < 0.2, f"Duración del MP4: {dur:.2f} s (6–60 s, igual al brief)")
    mb = os.path.getsize(mp4) / 1e6
    lim = 4 if reel.total <= 15.5 else 8
    linea(mb < lim, f"Peso: {mb:.2f} MB (menos de {lim} MB)")

    frames = cuadros(mp4)
    if not frames:
        linea(False, "No se pudieron leer los cuadros del video")
        return ok_total, lineas
    fps_real = fps or R.FPS
    muestras = frames[::max(1, round(fps_real / 2))]
    paso = max(1, round(fps_real / 2))
    cajas_c = cajas_clawd(reel, frames[0].shape[1], frames[0].shape[0])
    peor = 0.0
    for k in range(0, len(frames), paso):
        t = k / fps_real
        i = reel.escena_en(t)
        peor = max(peor, naranja(frames[k], cajas_c.get(i)))
    linea(peor <= LIM_NARANJA, f"Naranja máximo en cuadros muestreados: {peor * 100:.1f} % (≤ 4 %)")

    malos = []
    for a, b in tramos_quietos(frames, fps_real):
        if b - a <= LIM_QUIETO:
            continue
        medio = (a + b) / 2
        i = reel.escena_en(medio * reel.total / max(dur, 0.01))
        tipo = reel.escenas[i].tipo
        if tipo == "cierre":
            continue
        malos.append(f"escena {i + 1} ({tipo}): quieta de {a:.1f} s a {b:.1f} s")
    linea(not malos, f"Ninguna escena quieta más de {LIM_QUIETO} s (el cierre puede)")
    for m in malos:
        lineas.append("    · " + m)
    return ok_total, lineas


def main():
    args = sys.argv[1:]
    life = None
    if "--life" in args:
        k = args.index("--life")
        life = args[k + 1]
        del args[k:k + 2]
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    brief = json.load(open(args[0], encoding="utf-8"))
    if life:
        brief["life"] = life
    ok, lineas = revisar(brief, args[1])
    print(f"Revisión de {os.path.basename(args[1])}")
    print("\n".join(lineas))
    print("Resultado: " + ("pasa" if ok else "no pasa"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
