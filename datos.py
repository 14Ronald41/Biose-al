"""
datos.py
Almacenamiento local en JSON (carpeta Datos/). Se guardan vectores de
características (embeddings) y miniaturas del rostro (Datos/fotos, Datos/intentos)
para que el administrador pueda verificar identidades. Nunca se guardan audios.
"""
import json
import os
import time
import uuid

BASE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(BASE, "Datos")
os.makedirs(DIR, exist_ok=True)

ROLES = ["Estudiante", "Supervisor", "Administrador"]
CONFIG_DEF = {"w_rostro": 0.5, "w_voz": 0.5, "umbral": 0.65, "min_modal": 0.35}


def _ruta(n):
    return os.path.join(DIR, n + ".json")


def leer(nombre, defecto):
    try:
        with open(_ruta(nombre), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


def guardar(nombre, datos):
    with open(_ruta(nombre), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


def ahora():
    return time.strftime("%d/%m/%Y %H:%M")


# ---------------------------------------------------------------- configuración
def config():
    c = dict(CONFIG_DEF)
    c.update(leer("config", {}))
    return c


def guardar_config(c):
    guardar("config", c)


# ---------------------------------------------------------------- usuarios
def usuarios():
    return leer("usuarios", {})


FOTOS = os.path.join(DIR, "fotos")
INTENTOS = os.path.join(DIR, "intentos")
os.makedirs(FOTOS, exist_ok=True)
os.makedirs(INTENTOS, exist_ok=True)


def guardar_foto(carpeta, nombre, jpg):
    """Guarda una miniatura y devuelve la ruta relativa a Datos/."""
    if not jpg:
        return ""
    nombre = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in nombre) + ".jpg"
    with open(os.path.join(DIR, carpeta, nombre), "wb") as f:
        f.write(jpg)
    return f"{carpeta}/{nombre}"


def guardar_intento(iid, jpg, wav, emb):
    wav = wav or b""
    """Guarda foto, audio y vectores de un intento de verificación (para que el administrador lo revise)."""
    guardar_foto("intentos", iid, jpg)
    if wav:
        with open(os.path.join(INTENTOS, iid + ".wav"), "wb") as f:
            f.write(wav)
    with open(os.path.join(INTENTOS, iid + ".json"), "w", encoding="utf-8") as f:
        json.dump(emb, f)


def leer_intento(iid):
    try:
        with open(os.path.join(INTENTOS, iid + ".json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def actualizar_intento(iid, **cambios):
    a = leer("actividad", [])
    for x in a:
        if x.get("extra", {}).get("intento_id") == iid:
            x["extra"].update(cambios)
    guardar("actividad", a)


def agregar_muestra(uid, emb):
    """Incorpora un intento al perfil: se añade a la galería de referencias (salvo que sea la misma imagen)
    y se actualiza el vector medio. Devuelve (ok, mensaje)."""
    import numpy as np
    u = usuarios()
    if uid not in u:
        return False, "El usuario ya no existe."
    p = u[uid]
    hecho = []
    for clave, modo_k, vec_k, norm in (("rostro", "modo_r", "emb_r", True), ("voz", "modo_v", "emb_v", False)):
        nuevo = emb.get(vec_k)
        if nuevo is None or p[clave]["modo"] != emb.get(modo_k):
            continue
        nuevo = np.array(nuevo, float)
        if clave == "rostro":
            gal = p[clave].setdefault("gal", [p[clave]["v"]])
            if any(float(np.dot(nuevo, np.array(g)) / (np.linalg.norm(nuevo) * np.linalg.norm(g) + 1e-9)) > 0.985 for g in gal):
                continue                                   # misma imagen (o casi): no aporta nada nuevo
            gal.append(nuevo.tolist())
            del gal[:-40]
        n = p[clave].get("n", 3)
        v = (np.array(p[clave]["v"], float) * n + nuevo) / (n + 1)
        if norm and p[clave]["modo"] in ("deepface", "sface"):
            v = v / (np.linalg.norm(v) + 1e-9)
        p[clave]["v"] = v.tolist()
        p[clave]["n"] = n + 1
        hecho.append(clave)
    if not hecho:
        return False, "No se añadió nada nuevo (es la misma imagen o los métodos de reconocimiento no coinciden)."
    guardar("usuarios", u)
    evento(p["nombre"], "Perfil reforzado con un intento revisado", "Completado")
    return True, "Se agregó " + " y ".join(hecho) + " al perfil."


def eliminar_eventos(eventos):
    """Borra de la actividad los eventos dados (y sus fotos/audios/vectores)."""
    a = leer("actividad", [])
    for ev in eventos:
        x = ev.get("extra", {})
        for k in ("foto", "audio"):
            if x.get(k):
                try:
                    os.remove(os.path.join(DIR, x[k]))
                except OSError:
                    pass
        if x.get("intento_id"):
            try:
                os.remove(os.path.join(INTENTOS, x["intento_id"] + ".json"))
            except OSError:
                pass
    claves = [json.dumps(ev, sort_keys=True) for ev in eventos]
    guardar("actividad", [x for x in a if json.dumps(x, sort_keys=True) not in claves])


def leer_foto(rel):
    try:
        with open(os.path.join(DIR, rel), "rb") as f:
            return f.read()
    except Exception:
        return None


def registrar_usuario(nombre, ident, rol, perfil_rostro, perfil_voz, foto=""):
    u = usuarios()
    if ident in u:
        raise ValueError("Ya existe un usuario con ese ID.")
    if not u:
        rol = "Administrador"          # el primer usuario registrado administra el sistema
    u[ident] = dict(id=ident, nombre=nombre, rol=rol, rostro=perfil_rostro, voz=perfil_voz, foto=foto, creado=ahora())
    guardar("usuarios", u)
    evento(nombre, "Registro de usuario", "Completado")
    return u[ident]


def cambiar_rol(ident, rol):
    u = usuarios()
    if ident in u:
        u[ident]["rol"] = rol
        guardar("usuarios", u)


def cambiar_datos(ident, nombre, nuevo_id):
    """Corrige nombre y/o cédula/ID de un usuario. Devuelve (ok, mensaje). Actualiza también sus referencias."""
    nombre, nuevo_id = " ".join(nombre.split()), nuevo_id.strip()
    u = usuarios()
    if ident not in u:
        return False, "El usuario ya no existe."
    if not nombre or not nuevo_id:
        return False, "El nombre y la cédula no pueden quedar vacíos."
    if nuevo_id != ident and nuevo_id in u:
        return False, "Ya existe otro usuario con esa cédula/ID."
    x = u.pop(ident)
    viejo = x["nombre"]
    x["nombre"], x["id"] = nombre, nuevo_id
    if nuevo_id != ident:
        x["ids_previos"] = list(x.get("ids_previos", [])) + [ident]
    u[nuevo_id] = x
    guardar("usuarios", u)
    if nombre != viejo or nuevo_id != ident:
        for arch, campo in (("actividad", "usuario"), ("proyectos", "autor"), ("solicitudes", "estudiante")):
            L = leer(arch, None)
            if L:
                for it in L:
                    if it.get(campo) == viejo:
                        it[campo] = nombre
                    if it.get("uid") == ident:
                        it["uid"] = nuevo_id
                guardar(arch, L)
        evento(nombre, f"Datos corregidos ({viejo} · {ident} → {nombre} · {nuevo_id})")
    return True, "Datos actualizados."


def buscar_usuario(ident):
    """Usuario por ID actual o, si cambió, por un ID anterior."""
    u = usuarios()
    if ident in u:
        return u[ident]
    return next((x for x in u.values() if ident in x.get("ids_previos", [])), None)


def eliminar_usuario(ident):
    u = usuarios()
    x = u.pop(ident, None)
    if x and x.get("foto"):
        try:
            os.remove(os.path.join(DIR, x["foto"]))
        except OSError:
            pass
    guardar("usuarios", u)


# ---------------------------------------------------------------- actividad
def evento(usuario, accion, estado="Completado", extra=None):
    a = leer("actividad", [])
    a.insert(0, dict(fecha=ahora(), usuario=usuario, accion=accion, estado=estado, extra=extra or {}))
    guardar("actividad", a[:500])


def _a_fecha(txt):
    import datetime as dt
    for f in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(txt[:len(time.strftime(f))], f)
        except Exception:
            continue
    return dt.datetime.min


def en_periodo(txt, dias):
    import datetime as dt
    return dias is None or _a_fecha(txt) >= dt.datetime.now() - dt.timedelta(days=dias)


def actividad(usuario=None, n=50, dias=None):
    a = [x for x in leer("actividad", []) if en_periodo(x["fecha"], dias)]
    if usuario:
        a = [x for x in a if x["usuario"] == usuario]
    return a[:n]


# ---------------------------------------------------------------- proyectos y solicitudes
SEMILLA_PROYECTOS = [
    dict(id="p1", titulo="Análisis de Voz y Seguridad", autor="Ana Torres", estado="En progreso", fecha="12/11/2025"),
    dict(id="p2", titulo="Biometría en Entornos Digitales", autor="Luis Martínez", estado="Completado", fecha="01/11/2025"),
    dict(id="p3", titulo="Fusión multimodal rostro y voz", autor="María Gómez", estado="En revisión", fecha="16/11/2026"),
]
SEMILLA_SOLICITUDES = [
    dict(id="s1", tipo="Proyecto", estudiante="Ana Torres", fecha="16/11/2026", estado="Pendiente"),
    dict(id="s2", tipo="Investigación", estudiante="Luis Martínez", fecha="16/11/2026", estado="Pendiente"),
    dict(id="s3", tipo="Acceso a Recursos", estudiante="María Gómez", fecha="16/11/2026", estado="Pendiente"),
]


def proyectos():
    p = leer("proyectos", None)
    if p is None:
        p = SEMILLA_PROYECTOS
        guardar("proyectos", p)
    return p


def nuevo_proyecto(titulo, autor, detalle=None):
    p = proyectos()
    p.insert(0, dict(id=uuid.uuid4().hex[:6], titulo=titulo, autor=autor, estado="En progreso",
                     fecha=time.strftime("%d/%m/%Y"), detalle=detalle or {}))
    guardar("proyectos", p)
    evento(autor, f"Proyecto creado: {titulo}")


def cambiar_estado_proyecto(pid, estado):
    p = proyectos()
    for x in p:
        if x["id"] == pid:
            x["estado"] = estado
    guardar("proyectos", p)


def solicitudes():
    s = leer("solicitudes", None)
    if s is None:
        s = SEMILLA_SOLICITUDES
        guardar("solicitudes", s)
    return s


def crear_solicitud(tipo, estudiante, uid, titulo, detalle):
    """Crea una solicitud pendiente. Devuelve None si ya existe una igual pendiente (evita duplicados)."""
    s = solicitudes()
    if any(x["estado"] == "Pendiente" and x["tipo"] == tipo and x.get("uid") == uid and x.get("titulo", "").strip().lower() == titulo.strip().lower() for x in s):
        return None
    nueva = dict(id=uuid.uuid4().hex[:8], tipo=tipo, estudiante=estudiante, uid=uid, titulo=titulo, detalle=detalle,
                 fecha=time.strftime("%d/%m/%Y"), estado="Pendiente")
    s.insert(0, nueva)
    guardar("solicitudes", s)
    evento(estudiante, f"Solicitud enviada: {tipo} · {titulo}", "Pendiente")
    return nueva


def estado_solicitud(uid, tipo, titulo):
    """Estado de la solicitud más reciente de ese usuario para ese título (o None)."""
    for x in solicitudes():
        if x.get("uid") == uid and x["tipo"] == tipo and x.get("titulo", "").strip().lower() == titulo.strip().lower():
            return x["estado"]
    return None


def resolver_solicitud(sid, estado, quien):
    s = solicitudes()
    for x in s:
        if x["id"] == sid and x["estado"] == "Pendiente":
            x["estado"] = estado
            evento(quien, f"{estado}: {x['tipo']} de {x['estudiante']}")
            if estado == "Aprobado" and x["tipo"] == "Proyecto" and x.get("titulo"):
                nuevo_proyecto(x["titulo"], x["estudiante"], x.get("detalle"))
            if estado == "Aprobado" and x["tipo"] == "Corrección de datos":
                d = x.get("detalle") or {}
                guardar("solicitudes", s)                      # cambiar_datos relee y reescribe el archivo
                ok, _ = cambiar_datos(x["uid"], d.get("Nombre nuevo", ""), d.get("Cédula/ID nueva", ""))
                s = solicitudes()
                for y in s:
                    if y["id"] == sid:
                        y["estado"] = "Aprobado" if ok else "Rechazado"
                break
    guardar("solicitudes", s)


BIBLIOTECA = [
    dict(titulo="Reconocimiento Biométrico Avanzado", desc="Técnicas modernas de verificación biométrica: detección, alineación y similitud coseno.",
         tipo="PDF", mb=2.4, tema="Biometría", img="card_huella.jpg"),
    dict(titulo="Procesamiento de Voz en Tiempo Real", desc="Análisis y reconocimiento de voz: preénfasis, banco Mel y MFCC.",
         tipo="PDF", mb=1.8, tema="Voz", img="card_voz.jpg"),
    dict(titulo="Sistemas de Control de Acceso Seguro", desc="Implementación de tecnologías biométricas con fusión de puntuaciones.",
         tipo="PDF", mb=3.1, tema="Seguridad", img="card_seguridad.jpg"),
    dict(titulo="Redes Neuronales para Embeddings Faciales", desc="Modelos de embeddings (FaceNet, ArcFace) y métricas FAR/FRR.",
         tipo="PDF", mb=4.2, tema="IA", img="card_huella.jpg"),
    dict(titulo="Detección de Suplantación en Voz", desc="Ataques de repetición y retos de frase aleatoria.",
         tipo="PDF", mb=1.2, tema="Seguridad", img="card_seguridad.jpg"),
    dict(titulo="Análisis Espectral con STFT", desc="Espectrogramas, ventanas y resolución tiempo-frecuencia.",
         tipo="PDF", mb=2.0, tema="Voz", img="card_voz.jpg"),
]
