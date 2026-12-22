#!/usr/bin/env python3
"""Revisa una pieza contra los rangos medidos en Claude y contra la lista de vicios.

    python3 scripts/revisar.py encargo.json pieza.png

Imprime cada métrica con ✓ o ✗ y los vicios de texto que encuentre.
Sale con código 0 si pasa (≥8 de 9 métricas y cero vicios), 1 si no.
"""
import json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from medir import medir

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(RAIZ, "references", "rangos.json"), encoding="utf-8"))

SIGLAS = {"FEMSA", "ITESM", "CDMX", "UNESCO", "OXXO"}
# La etiqueta de figura en mono mayúsculas («FIGURA 1») es la única excepción aceptada a las
# mayúsculas sostenidas: así rotula Anthropic sus figuras (Índice Económico 2026).
ROTULOS_FIGURA = {"FIGURA", "FIGURE", "TABLA", "DIAGRAMA"}
# Campos de los tipos serios que no son texto visible.
NO_TEXTO = {"estilo", "forma", "tema", "variante", "motivo", "pose_clawd", "imagen", "collage", "direccion",
            "flechas", "panel", "resalte", "icono", "id", "grupo", "color", "valores", "puntos", "error", "x", "y",
            "desde", "hasta", "min", "max", "paso", "decimales", "rotulo_en", "foco"}

# Campos con código o comandos: ahí « / » es una división, no un separador decorativo.
CODIGO = {"codigo", "subrayar", "lineas", "pedido"}

CLICHES = ["revoluciona", "potencia tu", "descubre el poder", "no te lo pierdas", "increíble", "next level",
           "el futuro es ahora", "al siguiente nivel", "imperdible", "únete a la revolución",
           "game changer", "desbloquea"]


ICONOS = {"calendario", "lugar", "reloj", "globo", "usuarios", "check", "x", "cursor", "flecha-arriba"}


def textos(enc):
    for k, v in enc.items():
        if k in ("tipo", "formato", "foto", "foto2", "life", "resaltar_columna", "resaltar_fila", "fondo",
                 "foto_fondo", "captura", "color", "foco", "anchos", "carpetas", "datos_iconos",
                 "medios", "focos", "inicio_video", "disposicion", "clawd", "_fondo", "_tema", "orden", "sale") or k in NO_TEXTO:
            continue
        if k == "animacion":
            # la animación es un medio: solo cuenta como texto el nombre de la ventana
            if isinstance(v, dict) and isinstance(v.get("titulo"), str):
                yield "animacion.titulo", v["titulo"]
            continue
        if k == "notas" and isinstance(v, list) and v and isinstance(v[0], dict) and "punto" in v[0]:
            for n in v:
                yield k, n.get("texto", "")
            continue
        if k in ("grafica", "items", "grupos", "nodos", "antes", "despues", "bandas", "barras", "series"):
            # tipos serios: el texto viene anidado en diccionarios y listas
            for t in _anidados(v):
                yield k, t
            continue
        if isinstance(v, str):
            yield k, v
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, str):
                    yield k, x
                elif isinstance(x, list):
                    for y in x:
                        if k == "datos" and y in ICONOS:
                            continue
                        yield k, str(y)
                elif isinstance(x, dict):
                    for y in x.values():
                        if isinstance(y, str):
                            yield k, y
                        elif isinstance(y, list):
                            for z in y:
                                yield k, str(z)


def _anidados(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for k, x in v.items():
            if k not in NO_TEXTO:
                yield from _anidados(x)
    elif isinstance(v, list):
        for x in v:
            yield from _anidados(x)


def vicios(enc):
    v = []
    todo = list(textos(enc))
    junto = " ".join(t for _, t in todo)
    if junto.count("!") > 1:
        v.append("Más de un signo de exclamación en la pieza.")
    for k, t in todo:
        if any(unicodedata.category(c) == "So" for c in t):
            v.append(f"Emoji o símbolo decorativo en «{k}».")
        if "—" in t or " – " in t:
            v.append(f"Guion largo en «{k}»: usa coma, punto o dos puntos.")
        if re.search(r"\s/\s", t) and k not in CODIGO:
            v.append(f"Diagonal como separador en «{k}»: usa un punto medio o una línea.")
        for palabra in re.findall(r"\b[A-ZÁÉÍÓÚÑ]{5,}\b", t):
            if palabra in SIGLAS or (k == "figura" and palabra in ROTULOS_FIGURA):
                continue
            v.append(f"Mayúsculas sostenidas en «{k}»: {palabra}.")
        bajo = t.lower()
        for c in CLICHES:
            if c in bajo:
                v.append(f"Frase de plantilla en «{k}»: «{c}».")
        if re.match(r"^\s*0\d[\s.]", t):
            v.append(f"Numeración decorativa en «{k}».")
    tit = (enc.get("titular") or enc.get("titulo") or enc.get("frase") or "").replace("**", "")
    # Portadas, convocatorias, eventos y cierres: 10 palabras. Láminas interiores de un
    # carrusel: hasta 14, como las de Claude ("Skills teach Claude your specific workflows...").
    limite = 14 if enc.get("_lamina") and enc["tipo"] in ("paso", "practica", "tabla", "resultado", "nivel", "grafica", "codigo",
                                                         "hallazgos", "diagrama", "cifra_contexto", "escena") else 10
    if len(tit.split()) > limite:
        v.append(f"Titular de {len(tit.split())} palabras: más de {limite} se lee como párrafo.")
    for prohibido in ("etiqueta", "kicker", "sobretitulo", "emoji"):
        if prohibido in enc:
            v.append(f"El encargo trae «{prohibido}»: la etiqueta chiquita sobre el titular es un vicio, se quita.")
    if enc.get("_lamina") and enc.get("_publica") and not enc.get("life") and enc["tipo"] in ("portada", "convocatoria", "evento", "cierre"):
        v.append("AVISO (no cuenta como vicio): falta el bloque LiFE (\"life\": ruta al PNG). Va en toda publicación pública del grupo, en la primera lámina y el cierre.")
    if enc["tipo"] == "evento" and not enc.get("life") and not enc.get("_lamina"):
        v.append("AVISO (no cuenta como vicio): falta el bloque LiFE. Es obligatorio antes de publicar una pieza de grupo estudiantil.")
    v += vicios_clawd(enc)
    v += vicios_collage(enc)
    return v


# los clips de relleno salen de fotos libres (assets/videos-prueba/LEEME.md): junto a su foto se
# ven como la misma toma dos veces (ronda 7: sala.mp4 al lado de la foto de la que sale)
DERIVA = {"sala.mp4": "07-hackathon-sala-equipos-laptops.jpg", "campus.mp4": "04-campus-estudiantes-arco.jpg",
          "monterrey.mp4": "13-monterrey-vista-cerro-de-la-silla-nubes.jpg"}


def vicios_collage(enc):
    medios_ = enc.get("medios") or []
    if enc.get("tipo") != "collage" or len(medios_) < 2:
        return []
    tomas = [DERIVA.get(os.path.basename(m), os.path.basename(m)) for m in medios_]
    if len(set(tomas)) < len(tomas):
        return ["Collage con la misma toma dos veces (un video de relleno junto a la foto de la que sale, "
                "o el mismo archivo repetido): cada pieza debe mostrar algo distinto."]
    return []


# Clawd va en eventos, convocatorias, celebraciones, bienvenidas y cierres informales; nunca en
# datos, comparativas ni pasos de cómo hacer algo (assets/clawd/LEEME.md).
SIN_CLAWD = ("tabla", "resultado", "practica", "pasos", "nivel", "paso", "codigo", "grafica", "hallazgos", "paper",
             "cifra_contexto", "diagrama", "titulo_partido")
OSCUROS = {"tinta", "#141413"}


def _oscuro(hexa):
    if not isinstance(hexa, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", hexa):
        return False
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b < 90


def vicios_clawd(enc):
    v = []
    d = enc.get("clawd")
    if not d:
        return v
    pose = d if isinstance(d, str) else d.get("pose", "base")
    if enc["tipo"] in SIN_CLAWD or (enc["tipo"] == "vacante" and enc.get("parte", "puesto") == "puesto"):
        v.append(f"Clawd en una lámina «{enc['tipo']}»: va en eventos, convocatorias, celebraciones, bienvenidas "
                 "y cierres, nunca en datos, comparativas ni pasos.")
    fondo = enc.get("fondo") or enc.get("_fondo")
    if pose in ("bandera", "cafe") and (enc.get("foto_fondo") or fondo in OSCUROS or _oscuro(fondo)):
        que = "el asta y el damero negros" if pose == "bandera" else "el contorno de la taza"
        v.append(f"Clawd ({pose}) sobre fondo oscuro: {que} se pierden. Usa fondo claro u otra pose.")
    if isinstance(fondo, str) and fondo.lower() in ("#d97757", "naranja", "coral"):
        v.append("Clawd sobre fondo naranja: desaparece.")
    return v


def familia(enc):
    """Láminas del motor de carruseles: 'foto' si la foto manda (fondo desenfocado o media
    lámina de foto), 'plano' en lo demás. Piezas del motor viejo: por tipo. Tipos serios:
    'figura'; tema navidad o postal: 'navidad'."""
    if (enc.get("tema") or enc.get("_tema")) == "navidad" or enc["tipo"] == "postal":
        return "navidad"
    if enc["tipo"] in R["familias"]["figura"]["tipos"]:
        return "figura"
    if enc.get("_lamina"):
        if enc.get("foto_fondo") or (enc["tipo"] == "paso" and enc.get("foto")):
            return "foto"
        return "plano"
    return next(f for f, d in R["familias"].items() if enc["tipo"] in d["tipos"] and f != "plano")


def revisar(enc, png):
    m = medir(png)
    fam = familia(enc)
    d = R["familias"][fam]
    c = {**R["comunes"], **{k: v for k, v in d.items() if k in R["comunes"]}}
    prop = R["proporciones"][enc.get("formato", "post")]
    checks = [
        ("proporcion", m["proporcion"], abs(m["proporcion"] - prop) < 0.01, f"{prop}"),
        ("fondo", m["fondo"], m["fondo"] in d["fondo"], "/".join(d["fondo"])),
    ]
    for k in ("saturacion_media", "densidad_tinta", "sangra"):
        lo, hi = d[k]
        if k == "sangra" and (enc.get("carpeta") or enc["tipo"] == "nivel"):
            # La carpeta ocupa más de la mitad y el medidor la toma por fondo: el margen
            # pastel alrededor cuenta como "contenido que toca el borde". Falso positivo conocido.
            checks.append((k, m[k], True, "no aplica (carpeta)"))
            continue
        checks.append((k, m[k], lo <= m[k] <= hi, f"{lo}–{hi}"))
    for k in ("naranja_area", "aire_max", "colores_presentes", "contraste"):
        lo, hi = c[k]
        checks.append((k, m[k], lo <= m[k] <= hi, f"{lo}–{hi}"))
    vs = [x for x in vicios(enc)]
    reales = [x for x in vs if not x.startswith("AVISO")]
    ok = sum(1 for *_, p, _ in checks if p)
    return m, fam, checks, vs, ok >= 8 and not reales, ok


if __name__ == "__main__":
    enc = json.load(open(sys.argv[1], encoding="utf-8"))
    m, fam, checks, vs, paso, ok = revisar(enc, sys.argv[2])
    print(f"{os.path.basename(sys.argv[2])} · tipo {enc['tipo']} · familia {fam}")
    for k, val, p, meta in checks:
        print(f"  {'✓' if p else '✗'} {k:<18} {val!s:<10} meta {meta}")
    for x in vs:
        print(f"  ! {x}")
    print(f"  => {ok}/9 métricas · {'PASA' if paso else 'NO PASA'}")
    sys.exit(0 if paso else 1)
