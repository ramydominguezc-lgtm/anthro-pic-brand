#!/usr/bin/env python3
"""Revisa un reel de ClaudeTec contra su brief.

    python3 scripts/revisar_reel.py brief.json reel.mp4

Revisa:
  - duración 6–15 s, 1080x1920, 30 fps (lee el MP4 con ffmpeg)
  - vicios del texto del brief (emoji, guion largo, mayúsculas sostenidas,
    más de un «!», frases de plantilla, titulares de más de 10 palabras)
  - que ningún texto caiga en las zonas que tapa Reels (arriba 250 px, abajo 380 px),
    calculado desde la maqueta y con el zoom lento ya aplicado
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
CAMPOS_TEXTO = ("titulo", "subtitulo", "texto", "pildora", "frase", "legal", "lineas", "tarjetas", "hora")
CAMPOS_TITULAR = ("titulo", "frase", "texto")
LIM_QUIETO = 2.5
LIM_NARANJA = 0.04


def textos(brief):
    for i, e in enumerate(brief["escenas"], 1):
        for k in CAMPOS_TEXTO:
            v = e.get(k)
            if isinstance(v, str):
                yield f"escena {i} · {k}", v, k
            elif isinstance(v, list):
                for x in v:
                    if isinstance(x, str):
                        yield f"escena {i} · {k}", x, k
                    elif isinstance(x, dict):
                        for kk, y in x.items():
                            if isinstance(y, str):
                                yield f"escena {i} · {k}.{kk}", y, kk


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
        for palabra in re.findall(r"\b[A-ZÁÉÍÓÚÑ]{4,}\b", limpio):
            if palabra not in SIGLAS:
                out.append(f"Mayúsculas sostenidas en {donde}: {palabra}.")
        bajo = limpio.lower()
        for c in CLICHES:
            if c in bajo:
                out.append(f"Frase de plantilla en {donde}: «{c}».")
        if campo in CAMPOS_TITULAR and len(limpio.split()) > 10:
            out.append(f"Titular de {len(limpio.split())} palabras en {donde}: más de 10 se lee como párrafo.")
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


def naranja(fr):
    import numpy as np
    d = fr.astype(np.int32) - np.array([217, 119, 87], dtype=np.int32)
    return float(((d ** 2).sum(axis=2) < 32 ** 2).mean())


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


def revisar(brief, mp4):
    reel = R.Reel(brief)
    ok_total = True
    lineas = []

    def linea(ok, texto):
        nonlocal ok_total
        ok_total &= ok
        lineas.append(("✓ " if ok else "✗ ") + texto)

    # brief
    linea(6 <= reel.total <= 15, f"Duración del brief: {reel.total:.1f} s (6–15 s)")
    vs = vicios(brief)
    linea(not vs, "Texto sin vicios" if not vs else f"Vicios de texto: {len(vs)}")
    for v in vs:
        lineas.append("    · " + v)

    fuera = []
    for tipo, x, y, w, h, txt in reel.cajas_texto():
        corto = (txt[:38] + "…") if len(txt) > 40 else txt
        if y < R.ZONA_SUP:
            fuera.append(f"{tipo}: «{corto}» empieza en y={y:.0f} (mínimo {R.ZONA_SUP})")
        if y + h > R.ZONA_INF:
            fuera.append(f"{tipo}: «{corto}» termina en y={y + h:.0f} (máximo {R.ZONA_INF})")
        if x < 40 or x + w > R.W - 40:
            fuera.append(f"{tipo}: «{corto}» se sale de los márgenes laterales")
    linea(not fuera, "Texto dentro de la zona segura de Reels (250 px arriba, 380 px abajo)")
    for f in fuera:
        lineas.append("    · " + f)

    # video
    if not os.path.exists(mp4):
        linea(False, f"No existe el video {mp4}")
        return ok_total, lineas
    (vw, vh), fps, dur = info_video(mp4)
    linea((vw, vh) == (R.W, R.H), f"Tamaño {vw}x{vh} (1080x1920)")
    linea(abs(fps - R.FPS) < 0.01, f"Cuadros por segundo: {fps:g} (30)")
    linea(6 <= dur <= 15.05, f"Duración del MP4: {dur:.2f} s (6–15 s)")
    mb = os.path.getsize(mp4) / 1e6
    linea(mb < 4, f"Peso: {mb:.2f} MB (menos de 4 MB)")

    frames = cuadros(mp4)
    if not frames:
        linea(False, "No se pudieron leer los cuadros del video")
        return ok_total, lineas
    fps_real = fps or R.FPS
    muestras = frames[::max(1, round(fps_real / 2))]
    peor = max(naranja(f) for f in muestras)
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
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    brief = json.load(open(sys.argv[1], encoding="utf-8"))
    ok, lineas = revisar(brief, sys.argv[2])
    print(f"Revisión de {os.path.basename(sys.argv[2])}")
    print("\n".join(lineas))
    print("Resultado: " + ("pasa" if ok else "no pasa"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
