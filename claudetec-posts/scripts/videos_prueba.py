#!/usr/bin/env python3
"""Arma los clips de prueba de assets/videos-prueba/ (relleno hasta tener video real del grupo).

    python3 scripts/videos_prueba.py            # los cinco
    python3 scripts/videos_prueba.py terminal   # solo uno

Salen de fotos libres de Unsplash (assets/fotos/libres/) con un paneo lento, y de
cuadros propios (una terminal que escribe una sesión de Claude Code, notificaciones
que se apilan). Todos: 6 s, 30 fps, H.264 sin audio, 1080 px o menos de lado largo,
menos de 1.5 MB.
"""
import io, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
from componer import RAIZ, F, CREMA, TINTA, NARANJA
from movimiento import EASE, SUAVE, clamp, prog, ffmpeg_bin

SAL = os.path.join(RAIZ, "assets", "videos-prueba")
FOTOS = os.path.join(RAIZ, "assets", "fotos", "libres")
FPS, DUR = 30, 6.0
N = int(FPS * DUR)


def codifica(cuadros, w, h, salida, crf=26):
    """cuadros: iterable de PIL RGB de w x h -> MP4 H.264 yuv420p sin audio."""
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf),
           "-preset", "slow", "-movflags", "+faststart", "-an", salida]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for im in cuadros:
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg falló")
    print(f"{os.path.basename(salida)}: {w}x{h}, {DUR:.0f} s, {os.path.getsize(salida) / 1e6:.2f} MB")


def paneo(foto, w, h, z0, z1, ax0, ay0, ax1, ay1):
    """Acercamiento y paneo lento sobre una foto: z es el acercamiento (1 = la foto llena el
    cuadro justo), (ax, ay) en 0..1 es hacia dónde mira la ventana dentro del sobrante."""
    im = Image.open(os.path.join(FOTOS, foto)).convert("RGB")
    iw, ih = im.size
    base = min(iw / w, ih / h)                      # px de foto por px de cuadro con z = 1
    for k in range(N):
        q = SUAVE(k / (N - 1))
        z = z0 + (z1 - z0) * q
        ax, ay = ax0 + (ax1 - ax0) * q, ay0 + (ay1 - ay0) * q
        vw, vh = w * base / z, h * base / z
        x, y = (iw - vw) * ax, (ih - vh) * ay
        yield im.resize((w, h), Image.BICUBIC, box=(x, y, x + vw, y + vh))


def terminal():
    """Terminal oscura que escribe una sesión corta de Claude Code (3:2)."""
    w, h = 960, 640
    fm = ImageFont.truetype(os.path.join(F, "dm-mono-latin-400-normal.ttf"), 29)
    fb = ImageFont.truetype(os.path.join(F, "dm-mono-latin-500-normal.ttf"), 29)
    gris, verde = "#8a877f", "#8fb996"
    lh = 47
    x0, y0 = 50, 116
    # (segundo en que aparece, sangría, texto, color, escrito letra por letra, viñeta)
    guion = [
        (0.25, 0, "~/claudetec $ claude", CREMA, True, None),
        (1.05, 0, "> Resume las notas del taller en tres puntos", CREMA, True, "prompt"),
        (3.05, 0, "Leyendo notas-taller.md", gris, False, NARANJA),
        (3.45, 0, "Escribiendo resumen.md", gris, False, NARANJA),
        (3.95, 1, "1. Da contexto y un ejemplo", CREMA, False, None),
        (4.25, 1, "2. Usa Claude Code en tareas repetidas", CREMA, False, None),
        (4.55, 1, "3. Revisa siempre lo que entrega", CREMA, False, None),
        (5.05, 0, "Listo: resumen.md", verde, False, "check"),
    ]
    filas = [0, 1.4, 2.9, 3.9, 5.1, 6.1, 7.1, 8.4]
    cps = 26.0

    def cuadro(t):
        im = Image.new("RGB", (w, h), TINTA)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 62), fill="#201f1d")
        for j, c in enumerate(("#4a4844", "#4a4844", "#4a4844")):
            d.ellipse((28 + j * 30, 22, 46 + j * 30, 40), fill=c)
        d.text((w / 2, 31), "claude · ~/claudetec", font=fm, fill=gris, anchor="mm")
        cur = None
        for (t0, sang, txt, col, escribe, vin), fila in zip(guion, filas):
            if t < t0:
                break
            y = y0 + fila * lh
            x = x0 + sang * 38
            if escribe:
                n = int(clamp((t - t0) * cps, 0, len(txt)))
                parte = txt[:n]
            else:
                q = prog(t, t0, 0.3)
                if q <= 0:
                    continue
                parte = txt
                col = tuple(int(int(a, 16) * q + int(b, 16) * (1 - q)) for a, b in
                            zip((col[1:3], col[3:5], col[5:7]), ("14", "14", "13")))
            if vin == NARANJA:
                d.ellipse((x + 4, y + 11, x + 18, y + 25), fill=NARANJA)
                x += 38
            elif vin == "check":
                d.line((x + 2, y + 17, x + 10, y + 25, x + 24, y + 9), fill=verde, width=3)
                x += 38
            if vin == "prompt" and parte:
                d.text((x, y), parte[:1], font=fb, fill=NARANJA)
                d.text((x + fm.getlength(parte[:1]), y), parte[1:], font=fm, fill=col)
            else:
                d.text((x, y), parte, font=fm, fill=col)
            if escribe:
                cur = (x + fm.getlength(parte), y, len(parte) < len(txt))
        if cur:
            x, y, activo = cur
            if activo or (t % 1.0) < 0.5:
                d.rectangle((x + 3, y + 3, x + 19, y + 35), fill=CREMA)
        return im

    codifica((cuadro(k / FPS) for k in range(N)), w, h, os.path.join(SAL, "terminal.mp4"))


def notificaciones():
    """Notificaciones blancas que se apilan sobre crema (4:5), con el motor de láminas."""
    import resvg_py
    from laminas import Lam, tarjeta_notif
    w, h = 864, 1080
    avisos = [("ClaudeTec", "Abrimos lugares para el taller"), ("Taller de Claude Code", "Jueves a las 17:00, aula 4"),
              ("Célula de Contenido", "Tu primer post sale el viernes"), ("Hackathon", "Quedan 12 lugares por equipo")]

    def cuadro(t):
        L = Lam(w, h, CREMA, t, DUR)
        L.total = None                       # sin fundido final: el clip se repite dentro de la lámina
        y = 190
        for i, (tit, txt) in enumerate(avisos):
            x = [70, 150, 40, 120][i]
            with L.entra(0.3 + i * 0.85, 0.6, "sube", dy=60, opaco=2.5):
                tarjeta_notif(L, x, y + i * 170, 650, tit, txt, hora=["ahora", "1 min", "5 min", "9 min"][i])
        png = bytes(resvg_py.svg_to_bytes(svg_string=L.svg(), font_dirs=[F]))
        return Image.open(io.BytesIO(png)).convert("RGB")

    codifica((cuadro(k / FPS) for k in range(N)), w, h, os.path.join(SAL, "notificaciones.mp4"))


def campus():
    codifica(paneo("04-campus-estudiantes-arco.jpg", 1080, 720, 1.0, 1.12, 0.2, 0.5, 0.75, 0.45),
             1080, 720, os.path.join(SAL, "campus.mp4"), crf=27)


def sala():
    codifica(paneo("07-hackathon-sala-equipos-laptops.jpg", 1080, 720, 1.12, 1.0, 0.7, 0.6, 0.35, 0.5),
             1080, 720, os.path.join(SAL, "sala.mp4"), crf=27)


def monterrey():
    codifica(paneo("13-monterrey-vista-cerro-de-la-silla-nubes.jpg", 864, 1080, 1.04, 1.04, 0.5, 0.0, 0.5, 1.0),
             864, 1080, os.path.join(SAL, "monterrey.mp4"), crf=27)


CLIPS = {"terminal": terminal, "campus": campus, "sala": sala, "notificaciones": notificaciones,
         "monterrey": monterrey}

if __name__ == "__main__":
    os.makedirs(SAL, exist_ok=True)
    for nombre in (sys.argv[1:] or CLIPS):
        CLIPS[nombre]()
