#!/usr/bin/env python3
"""Animaciones de pixel art por cuadros en las láminas (las carga laminas.py cuando un encargo las pide).

Dos maneras de usarlas:

- **Campo `animacion` en cualquier lámina**: una animación suelta (un icono que se mueve: cohete,
  sobre, reloj…) que el motor coloca donde no pise nada (`posicion`, como Clawd), o en una caja
  exacta (`caja` [x, y, w, h] en px de la lámina) y entonces puede ir dentro de un marco.
- **Tipo `escena`**: la animación es el objeto principal de la lámina, grande, dentro de una
  ventana, tarjeta o pantalla; titular y bajada arriba (o abajo con `orden`), y si se quiere la caja
  del prompt de claude.ai montada sobre el canto de la ventana, la respuesta de Claude, notas a mano
  que señalan una parte de la escena y la ficha «Tip:».

En la lámina fija sale el cuadro representativo de la animación (o `cuadro`); en la animada corre en
bucle a su propio ritmo desde que entra (o desde el cuadro `inicio`). Siempre a una escala entera con
vecino más cercano y en píxeles enteros: el pixel art nunca sale borroso.
"""
import json, math

import laminas as LM
from laminas import ancho, envolver_rico, Fijo, BLANCO
import laminas_codigo as LC
from componer import TINTA, MUTED, CREMA, NARANJA
import pixelanim

MARCOS = ("ventana", "tarjeta", "pantalla", "ninguno")
# (barra arriba, borde a los lados, borde abajo, radio de fuera, radio de la animación)
CROMO = {"ventana": (62, 14, 14, 26, 12), "tarjeta": (22, 22, 22, 28, 14), "pantalla": (20, 20, 50, 30, 8),
         "ninguno": (0, 0, 0, 0, 16)}
_SITIOS = {}


def cfg(lam):
    d = lam.get("animacion")
    if not d:
        return None
    if isinstance(d, str):
        d = {"ruta": d}
    if not d.get("ruta"):
        raise SystemExit("`animacion` necesita `ruta` (carpeta de assets/animaciones/, de fotogramas, o un .gif).")
    marco = d.get("marco", "ventana" if lam["tipo"] == "escena" else "ninguno")
    if marco not in MARCOS:
        raise SystemExit(f"Marco «{marco}» desconocido: {', '.join(MARCOS)}.")
    rec = tuple(d["recorte"]) if d.get("recorte") else None
    return {**d, "marco": marco, "recorte": rec, "fondo": d.get("fondo", "#faf9f5")}


def medida(d, s):
    """(ancho, alto) del marco con la animación a s px por celda."""
    cw, ch = pixelanim.medidas(d["ruta"], d["recorte"])
    bar, lado, abajo, _, _ = CROMO[d["marco"]]
    return cw * s + 2 * lado, ch * s + bar + abajo


def escala_para(d, w, h):
    """El entero más grande para que el marco quepa en w x h (o `escala` si el encargo la fija)."""
    if d.get("escala"):
        return int(d["escala"])
    bar, lado, abajo, _, _ = CROMO[d["marco"]]
    return pixelanim.escala_que_cabe(d["ruta"], w - 2 * lado, h - bar - abajo, d["recorte"])


def pinta(L, d, x, y, s, t0):
    """Marco y animación con la esquina en (x, y). t0: segundo en que la animación empieza a correr.
    Devuelve (x, y, w, h) del hueco de la animación."""
    x, y = round(x), round(y)
    an = pixelanim.cargar(d["ruta"])
    cw, ch = pixelanim.medidas(d["ruta"], d["recorte"])
    bar, lado, abajo, rx, rxa = CROMO[d["marco"]]
    fw, fh = cw * s + 2 * lado, ch * s + bar + abajo
    if d["marco"] == "ventana":
        LC.ventana(L, x, y, fw, fh, fill=BLANCO, titulo=d.get("titulo"), rx=rx)
    elif d["marco"] == "tarjeta":
        L.caja(x, y, fw, fh, fill=BLANCO, rx=rx)
    elif d["marco"] == "pantalla":
        L.caja(x, y, fw, fh, fill=TINTA, rx=rx)
        L.capas.append(f'<circle cx="{x + fw / 2:.1f}" cy="{y + fh - abajo / 2:.1f}" r="6" fill="#4a4945"/>')
    ax, ay = x + lado, y + bar
    if L.t is None:
        idx = int(d["cuadro"]) if d.get("cuadro") is not None else an.representativo
    else:
        idx = an.cuadro_en(L.t - t0, d.get("inicio"), d.get("hasta"))
    fondo = d["fondo"] if d["fondo"] not in (None, "none", "transparente") else None
    im = L.pixel(d["ruta"], ax, ay, s, idx, d["recorte"], fondo, solo_svg=True)
    cid = f"pa{len(L.capas)}" if L.t is None else L._id("pa")
    L.defs.append(f'<clipPath id="{cid}"><rect x="{ax}" y="{ay}" width="{cw * s}" height="{ch * s}" rx="{rxa}"/></clipPath>')
    L.capas.append(f'<g clip-path="url(#{cid})">{im}</g>')
    return ax, ay, cw * s, ch * s


def punto(d, caja, p):
    """Un punto de la escena ([fx, fy] en fracción de lo que se ve) en px de la lámina."""
    ax, ay, aw, ah = caja
    return ax + p[0] * aw, ay + p[1] * ah


# ---------------------------------------------------------------- campo `animacion` en cualquier lámina

def superpone(L, encargo, i, lam, ctx):
    """Animación suelta sobre la lámina ya pintada: en `caja` (con marco si se pide) o en el sitio libre
    que encuentra el buscador de Clawd (`posicion`: esquina-inf-der, esquina-inf-izq, repisa, junto-fecha).
    Entra al final con la curva de siempre y corre en bucle."""
    d = cfg(lam)
    entra = max(0.6, L.fin_anim - 0.2) if d.get("entra") is None else float(d["entra"])
    if d.get("caja"):
        x, y, w, h = d["caja"]
        s = escala_para(d, w, h)
        fw, fh = medida(d, s)
        x, y = x + (w - fw) / 2, y + (h - fh) / 2
    else:
        if d["marco"] != "ninguno":
            raise SystemExit("Una `animacion` con marco necesita `caja` [x, y, w, h]; con `posicion` va sin marco.")
        clave = (json.dumps(encargo, sort_keys=True, ensure_ascii=False), i)
        if clave not in _SITIOS:
            if L.t is not None:
                LM.armar_lamina(encargo, i)          # el sitio se busca en la lámina fija
            else:
                an = pixelanim.cargar(d["ruta"])
                sil = an.silueta(d["recorte"])
                cw, ch = sil.shape[1], sil.shape[0]
                objetivo = float(d.get("ancho") or 0.2 * L.w)
                f0 = int(d.get("escala") or max(1, round(objetivo / cw)))
                fmin = max(1, math.ceil(110 / max(cw, ch)))
                _SITIOS[clave] = LM._sitio_pixel(L, lam, ctx, d.get("posicion", "esquina-inf-der"), sil, f0,
                                                 min(fmin, f0), f"Animación {an.nombre}")
                if _SITIOS[clave][4]:
                    print("  AVISO", _SITIOS[clave][4])
        x, y, s, apoyado, _ = _SITIOS[clave]
        d = {**d, "fondo": None}
    L._marca(entra + 0.6)
    p = LM.prog(L.t, entra, 0.6)
    if p <= 0:
        return
    dy = round(24 * (1 - p))
    k0 = len(L.capas)
    pinta(L, d, x, y + dy, s, entra)
    if p < 1:
        cuerpo = "".join(L.capas[k0:])
        del L.capas[k0:]
        L.capas.append(f'<g opacity="{p:.3f}">{cuerpo}</g>')


# ---------------------------------------------------------------- tipo `escena`

def _alto_prompt(texto, w, px):
    n = len(envolver_rico(texto, "sans", px, w - 84))
    return 44 + px * 0.8 + px * 1.36 * (n - 1) + 40 + 64 + 26


def l_escena(L, lam, ctx):
    """La animación grande en su marco, como la ventana de UI de las guías de Claude. Titular serif a la
    izquierda con bajada; el marco abajo (o arriba con `"orden": "abajo"`); sobre su canto la caja del
    prompt de claude.ai que se escribe y el cursor envía; luego la respuesta de Claude, notas a mano con
    flecha a una parte de la escena (`notas` [{`texto`, `punto` [fx, fy], `lado`: arriba o abajo}]) y la
    ficha «Tip:» al pie."""
    w, h, m = ctx["w"], ctx["h"], ctx["m"]
    d = cfg(lam)
    if not d:
        raise SystemExit("La lámina `escena` necesita `animacion` (ruta y, si quieres, recorte, marco, escala).")
    life = ctx.get("life")
    logo = lam.get("logo", bool(life))
    abajo_txt = lam.get("orden") == "abajo"
    px_max = 84 if lam.get("grande") else 70
    y_top = (m * 0.75 + (41 if life else 29) + 58) if logo else m * 1.05
    if logo:
        with L.fijo():
            L.logo("claudetec.svg", m, m * 0.75, 270 if life else 190)
    lim = h - (m * 0.85 + 32 + 44 if life else m * 0.9)
    tp = lam.get("tip")
    alto_t = LC.alto_tip(w - 2 * m, tp, 27) if tp else 0
    if tp:
        lim -= alto_t + 30
    pr = lam.get("prompt")
    xp = m + 44
    wp = w - xp - m * 0.5
    hp = _alto_prompt(pr, wp, 29) if pr else 0
    resp = lam.get("respuesta")
    hr = 0
    if resp:
        hr = 29 * 0.85 + 29 * 1.34 * (len(envolver_rico(resp, "serif", 29, w - 2 * m - 56)) - 1) + 29 * 0.35 + 34
    notas = lam.get("notas") or []
    n_arr = any(n.get("lado", "arriba") == "arriba" for n in notas)
    n_ab = any(n.get("lado") == "abajo" for n in notas)
    solapa = min(hp * 0.38, 60)               # la caja del prompt monta sobre el canto, sin tapar la escena
    abajo_marco = (hp - solapa + 28 if pr else 0) + hr + (96 if n_ab and not pr else 0)

    if abajo_txt:
        alto_tit = LC._alto_titulo(ctx, lam, px_max, 48)
        y_tit = lim - alto_tit
        fy0 = y_top + (96 if n_arr else 0)
        disp_h = y_tit - 56 - abajo_marco - fy0
    else:
        yb = LC._titulo_izq(L, ctx, lam, y_top, px_max=px_max, px_min=48)
        fy0 = yb + 52 + (96 if n_arr else 0)
        disp_h = lim - fy0 - abajo_marco
    t1 = L.ultimo if not abajo_txt else 0.15 + 0.09 * len(lam["titulo"].split()) + 0.35
    sale = lam.get("sale")
    disp_w = (w - m + 40) if sale else (w - 2 * m)
    s = escala_para(d, disp_w, disp_h)
    fw, fh = medida(d, s)
    holgura = max(0, disp_h - fh)
    fy = fy0 + holgura * (0.5 if not abajo_txt else 0.35)
    fx = (w - m - fw + 40) if sale == "izquierda" else (m if sale else (w - fw) / 2)
    t_f = max(0.3, t1 - 0.35)
    with L.entra(t_f, 0.6, "sube", dy=50, opaco=2.5):
        caja = pinta(L, d, fx, fy, s, t_f)
    yy = fy + fh
    t_sig = t_f + 0.7
    if pr:
        yp = round(fy + fh - solapa)
        n_car = len(" ".join(pr.split()))
        tc = t_f + 0.55
        llega = tc + 0.35 + n_car / max(45.0, n_car / 1.1) + 0.15
        clic = llega + 0.12
        with L.entra(tc, 0.55, "sube", dy=30, opaco=2.5):
            _, boton = LC.caja_prompt(L, xp, yp, wp, pr, 29, ini=tc + 0.35, presion=L.pulso(clic),
                                      pie=lam.get("modelo", "Claude"))
        L.cursor(boton[0] - 6, boton[1] - 4, 56, llega, sale=True)
        yy = yp + hp
        t_sig = clic + 0.25
    if resp:
        with L.entra(t_sig, 0.5, "sube", dy=12):
            LC.mensaje_claude(L, m, yy + 34, w - 2 * m, resp, 29)
        yy += hr
        t_sig += 0.4
    for k, n in enumerate(notas):
        px_, py_ = punto(d, caja, n["punto"])
        lado = n.get("lado", "arriba")
        lns = envolver_rico(n["texto"], "sans", 25, 300, 500)
        tw = max(ancho("".join(p + " " for p, _ in ln).strip(), "sans", 500, 25) for ln in lns)
        nx = min(max(m, px_ - tw / 2 + (60 if px_ > w / 2 else -60)), w - m - tw)
        if lado == "arriba":
            ny = fy - 40 - 25 * 1.22 * (len(lns) - 1)
            desde = (nx + tw / 2 + (-40 if px_ < nx + tw / 2 else 40), fy - 30)
        else:
            ny = yy + 52
            desde = (nx + tw / 2, yy + 18)
        hasta = (px_, py_ + (-14 if lado == "arriba" else 14))
        giro = 1 if (hasta[0] > desde[0]) == (lado == "arriba") else -1
        LC.nota(L, n["texto"], nx, ny, desde, hasta, t_sig + 0.2 + k * 0.35, giro=giro, ancho_max=300)
    if tp:
        with L.entra(max(L.fin_anim, t_sig + 0.3), 0.5, "sube"):
            LC.tip(L, m, h - (m * 0.85 + 32 + 44 if life else m * 0.9) - alto_t, w - 2 * m, tp, 27)
    if abajo_txt:
        LC._titulo_izq(L, ctx, lam, y_tit, px_max=px_max, px_min=48)
    # repisa para Clawd o una animación suelta: el canto de arriba del marco
    L.repisas.append((fx + 40, fx + fw - 40, fy))
    # la escena es lo principal: el clip dura lo más que se pueda (7 s) para que la animación se vea correr
    fin = L.fin_anim
    L._marca(max(fin, 4.2))


TIPOS_ANIMACION = {"escena": l_escena}
