"""
pantalla_acceso.py
Pantallas públicas: Control de Acceso (verificación), Registro, Consejos e Información.
"""
import random
import uuid

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import biometria as bio
import datos
from interfaz import e, panel, paleta, tema, uri, _cambiar_tema

DEMO = False           # muestra los botones de "modo demostración" (poner False al entregar)
MIN_FOTOS = 5
MIN_VALIDAS = 3


def _ir(vista):
    st.session_state["vista"] = vista


def _reto():
    if "reto" not in st.session_state:
        st.session_state["reto"] = " ".join(str(random.randint(0, 9)) for _ in range(4))
    return st.session_state["reto"]


def _barra_superior():
    p = paleta()
    c = st.columns([2.4, 1.1, 1.1, 1.1, .8], vertical_alignment="center")
    c[0].markdown(f"<img src='{uri(p['logo'])}' width='170'>", unsafe_allow_html=True)
    c[1].button("Registrarse", icon=":material/person_add:", use_container_width=True, on_click=_ir, args=("registro",))
    c[2].button("Consejos", icon=":material/lightbulb:", use_container_width=True, on_click=_ir, args=("consejos",))
    c[3].button("Información", icon=":material/info:", use_container_width=True, on_click=_ir, args=("info",))
    c[4].toggle("🌙", value=tema() == "oscuro", key="tg_tema", on_change=_cambiar_tema)


def _fig_onda(x, tam=(3.4, 0.9), barras=64):
    """Forma de onda con barras de colores (resumen visual de la grabación)."""
    from matplotlib.colors import LinearSegmentedColormap
    y = np.abs(np.asarray(x, float))
    alt = np.array([t.max() if len(t) else 0 for t in np.array_split(y, barras)])
    alt = alt / (alt.max() + 1e-9)
    cm = LinearSegmentedColormap.from_list("bio", ["#19D3E8", "#8B5CF6", "#EC4899"])
    fig, ax = plt.subplots(figsize=tam)
    for i, a in enumerate(alt):
        ax.bar(i, max(a, .04), width=.7, color=cm(i / barras))
        ax.bar(i, -max(a, .04), width=.7, color=cm(i / barras))
    ax.axis("off"); fig.patch.set_alpha(0); fig.subplots_adjust(0, 0, 1, 1)
    return fig


def _fig_espectrograma(x, tam=(4.2, 1.9)):
    p = paleta()
    y = bio.preprocesar(x)
    S = 10 * np.log10(bio.espectrograma(y).T + 1e-10)
    fig, ax = plt.subplots(figsize=tam)
    ax.imshow(S, origin="lower", aspect="auto", cmap="magma" if tema() == "oscuro" else "viridis",
              extent=[0, len(y) / bio.SR, 0, bio.SR / 2000])
    ax.set_xlabel("Tiempo (s)", color=p["texto"], fontsize=8)
    ax.set_ylabel("kHz", color=p["texto"], fontsize=8)
    ax.tick_params(colors=p["texto"], labelsize=7)
    fig.patch.set_alpha(0)
    fig.tight_layout()
    return fig


# =================================================================== login
import base64
import os

import cv2
import streamlit.components.v1 as components

_CAM = components.declare_component(
    "camara_viva", path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "Recursos", "componentes", "camara_viva"))


def _registrar_intento(estado, usuario, jpg, wav, emb, extra):
    iid = uuid.uuid4().hex[:12]
    datos.guardar_intento(iid, jpg, wav, emb)
    extra = dict(extra, intento_id=iid, foto=f"intentos/{iid}.jpg", umbral=datos.config()["umbral"], min_modal=datos.config().get("min_modal", 0.35))
    if wav:
        extra["audio"] = f"intentos/{iid}.wav"
    datos.evento(usuario, "Verificación biométrica", estado, extra)


def _decodificar_cuadro(d):
    b = base64.b64decode(d.split(",", 1)[1])
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)


# Zonas clicables sobre la imagen de fondo (x0, y0, x1, y1 en píxeles de la imagen de referencia)
REF = {"claro": dict(w=1672, h=941, bg="#E9F3FB", img="login_claro.jpg",
                     reg=(590, 38, 775, 90), con=(838, 38, 1002, 90), inf=(1050, 38, 1245, 90), tema=(1472, 33, 1622, 83),
                     ini=(615, 722, 1197, 822), cara=(490, 355, 880, 698), voz=(968, 355, 1322, 698)),
       "oscuro": dict(w=1670, h=941, bg="#050B1E", img="login_oscuro.jpg",
                      reg=(598, 35, 780, 92), con=(850, 35, 1010, 92), inf=(1070, 35, 1275, 92), tema=(1462, 30, 1637, 90),
                      ini=(598, 738, 1187, 832), cara=(490, 355, 866, 705), voz=(955, 355, 1297, 705))}


def _css_toggle_tema():
    """Dibuja encima de la imagen un interruptor sol/luna cuya perilla se mueve al tema activo."""
    import urllib.parse
    sol = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><circle cx='32' cy='32' r='11' fill='%s'/><g stroke='%s' stroke-width='4' stroke-linecap='round'><path d='M32 6v8M32 50v8M6 32h8M50 32h8M13.6 13.6l5.7 5.7M44.7 44.7l5.7 5.7M13.6 50.4l5.7-5.7M44.7 19.3l5.7-5.7'/></g></svg>"
    luna = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><path d='M44 8a26 26 0 1 0 12 36A22 22 0 0 1 44 8z' fill='%s'/></svg>"
    u = lambda t: "url(\"data:image/svg+xml;utf8," + urllib.parse.quote(t) + "\")"
    if tema() == "oscuro":
        pista = "linear-gradient(90deg,#0A1B38,#0E2F55)"; borde = "#19D3E8"; resp = "0 0 16px rgba(25,211,232,.6)"
        perilla = "linear-gradient(145deg,#0E8FB0,#19D3E8)"; izq = "calc(50% + 1px)"
        icono = u(luna % "#FFFFFF"); inactivo = u(sol % ("#B8893A", "#B8893A")) + " 25% center/26% no-repeat"
    else:
        pista = "linear-gradient(90deg,#FFFFFF,#E4F4FB)"; borde = "#46C7E6"; resp = "0 0 14px rgba(70,199,230,.55)"
        perilla = "linear-gradient(145deg,#FFFFFF,#FFF1C9)"; izq = "3px"
        icono = u(sol % ("#F5A623", "#F5A623")); inactivo = u(luna % "#9DB4C8") + " 75% center/24% no-repeat"
    return f"""
.st-key-z_tema::before {{ content:""; position:absolute; inset:-4px; border-radius:999px; background:{inactivo}, {pista}; border:3px solid {borde}; box-shadow:{resp}; pointer-events:none; }}
.st-key-z_tema::after {{ content:""; position:absolute; top:1px; bottom:1px; width:calc(50% - 4px); left:{izq}; border-radius:999px; background:{icono} center/46% no-repeat, {perilla};
  box-shadow:0 2px 10px rgba(0,0,0,.35); transition:left .35s ease; pointer-events:none; }}
"""


def _css_login():
    r = REF[tema()]
    W, H = r["w"], r["h"]
    css = f"""<style>
.block-container, [data-testid="stMainBlockContainer"] {{ padding:0 !important; max-width:100% !important; }}
[data-testid="stMain"], [data-testid="stAppViewContainer"] > section {{ padding-top:0 !important; }}
[data-testid="stVerticalBlock"] {{ gap:0 !important; }}
.st-key-demo_box {{ position:fixed; left:10px; bottom:10px; width:340px; z-index:900; }}
.stApp {{ background:{r['bg']} url({uri(r['img'])}) center/cover fixed !important; }}
[data-testid="stAppViewContainer"] {{ backdrop-filter:blur(26px) saturate(1.1); }}
.st-key-stage {{ position:relative; width:100% !important; height:100vh !important; min-height:520px; flex:none !important;
  margin:0 auto; background:url({uri(r['img'])}) center/100% 100% no-repeat; }}
.st-key-stage [class*="st-key-z_"] {{ position:absolute; }}
.st-key-stage [class*="st-key-z_"] div, .st-key-stage [class*="st-key-z_"] button {{ width:100% !important; height:100% !important; }}
.st-key-stage [class*="st-key-z_"] button {{ opacity:0; cursor:pointer; border-radius:24px; }}
.st-key-stage [class*="st-key-z_"]:hover {{ box-shadow:0 0 0 2px rgba(25,211,232,.55), 0 0 22px rgba(25,211,232,.45); border-radius:24px; }}
.st-key-z_ini:hover, .st-key-z_ini button {{ border-radius:999px; }}
"""
    for k in ("reg", "con", "inf", "tema", "ini", "cara", "voz"):
        x0, y0, x1, y1 = r[k]
        css += f".st-key-z_{k} {{ left:{100 * x0 / W:.3f}%; top:{100 * y0 / H:.3f}%; width:{100 * (x1 - x0) / W:.3f}%; height:{100 * (y1 - y0) / H:.3f}%; }}\n"
    css += _css_toggle_tema()
    st.markdown(css + "</style>", unsafe_allow_html=True)


def _alternar_tema():
    st.session_state["tema"] = "oscuro" if tema() == "claro" else "claro"


def _alternar_tema():
    st.session_state["tema"] = "oscuro" if tema() == "claro" else "claro"


def _paso_barra(paso):
    t = ["Rostro en vivo", "Voz"]
    h = "".join(f"<span class='stp {'on' if i == paso else ('ok' if i < paso else '')}'>{'✔' if i < paso else i + 1} {n}</span>" for i, n in enumerate(t))
    st.html(f"<div class='stps'>{h}</div>")


def _reiniciar_flujo(destino):
    for k in ("cara_ok", "ultimo", "reto", "msg_cara"):
        st.session_state.pop(k, None)
    st.session_state["intento"] = st.session_state.get("intento", 0) + 1
    st.session_state["flujo"] = destino


def _tutorial(items, boton, destino, nota=""):
    cards = "".join(f"<div class='tut'><div class='ic'>{ic}</div><div><b>{t}</b><br><small>{d}</small></div></div>" for ic, t, d in items)
    st.html(f"<div class='tuts'>{cards}</div>")
    if nota:
        st.caption(nota)
    if st.button(boton, type="primary", use_container_width=True):
        st.session_state["flujo"] = destino
        st.rerun(scope="fragment")


def _tutorial_cara():
    _tutorial([("💡", "Busca buena luz", "Ponte de frente a la luz; evita ventanas o lámparas a tu espalda."),
               ("🙂", "Rostro descubierto", "Sin gorra, lentes oscuros ni mascarilla."),
               ("👀", "Mira a la cámara", "Deja tu rostro dentro del óvalo y no te muevas al inicio."),
               ("↔️", "Gira la cabeza despacio", "Te pediremos girar a un lado y a otro: así comprobamos que eres una persona real, no una foto.")],
              "▶  Comenzar verificación facial", "cara")


def _tutorial_voz():
    _tutorial([("🔇", "Lugar silencioso", "Reduce el ruido de fondo y la música."),
               ("🎙", "Micrófono cerca", "Habla a unos 20 cm del micrófono, con tu voz natural."),
               ("🔢", "Di los 4 números", "Verás 4 dígitos al azar: dilos en voz alta durante 2 a 3 segundos."),
               ("1️⃣", "Primero el rostro", "La verificación es en dos pasos: primero confirmamos tu rostro en vivo y después tu voz.")],
              "▶  Entendido, empezar", "cara")


def _analizar_captura(frames):
    """Analiza los cuadros de la cámara en vivo. Devuelve (ok, mensaje, emb_frontal, jpg_rostro, analisis_frontal)."""
    por_fase, frente = {}, None
    for fr in frames:
        img = _decodificar_cuadro(fr["jpg"])
        an = bio.analizar_rostro(img)
        por_fase.setdefault(fr["fase"], []).append(an)
        if fr["fase"] == "frente" and an and (frente is None or abs(an["yaw"]) < frente[0]):
            frente = (abs(an["yaw"]), img, an)
    ok, texto, emb = bio.evaluar_vivacidad(por_fase)
    return ok, texto, emb, (bio.recorte_rostro(frente[1]) if frente else b""), (frente[2] if frente else None)


def _fases_nuevas():
    lados = ["izquierda", "derecha"]; random.shuffle(lados)
    return [dict(id="frente", texto="Mira al frente y no te muevas", espera=1300, n=4)] + [
        dict(id=l, texto=f"Gira despacio la cabeza a tu {l}", espera=1700, n=5) for l in lados]


def _paso_cara():
    n = st.session_state.get("intento", 0)
    modo = st.session_state.get("modo_ver")             # None = inicio de sesión; dict = confirmar identidad de un usuario
    _paso_barra(0)
    if f"fases{n}" not in st.session_state:
        st.session_state[f"fases{n}"] = _fases_nuevas()
    if bio.modo_rostro() != "sface":
        st.error("No se pudo cargar el modelo de reconocimiento facial (SFace). Copia los archivos de la carpeta Recursos/modelos del paquete y recarga la página.")
        if bio.SF_ERROR:
            st.caption(f"Detalle técnico: {bio.SF_ERROR}")
        return
    r = _CAM(fases=st.session_state[f"fases{n}"], sid=f"s{n}", oscuro=tema() == "oscuro", key=f"camviva{n}", default=None)
    msg = st.session_state.get("msg_cara")
    if r and r.get("sid") == f"s{n}" and not st.session_state.get(f"hecho{n}"):
        st.session_state[f"hecho{n}"] = True
        with st.spinner("Analizando…"):
            cfg = datos.config(); us = datos.usuarios()
            if modo:
                us = {k: v for k, v in us.items() if k == modo["uid"]}
            if not us:
                st.warning("No hay un perfil biométrico para verificar. Regístrate primero.")
                return
            ok, texto, emb, jpg, an = _analizar_captura(r["frames"])
            if not ok:
                st.session_state["msg_cara"] = "❌ " + texto
                if emb is None and an:
                    _registrar_intento("Fallido", "No reconocido", jpg, b"", dict(emb_r=[float(t) for t in an["emb"]], modo_r="sface", emb_v=None, modo_v=None),
                                       dict(rostro="—", voz="—", final="—", motivo=texto))
                st.rerun(scope="fragment")
            res = None
            for u in us.values():
                if u["rostro"]["modo"] != "sface":
                    continue
                sc = bio.similitud_perfil_rostro(emb, u["rostro"], "sface")
                if res is None or sc > res[1]:
                    res = (u, sc)
            if res is None:
                st.session_state["msg_cara"] = "❌ El perfil guardado usa otro método de reconocimiento: vuelve a registrarte."
                st.rerun(scope="fragment")
            u, sc = res
            if sc < cfg.get("min_modal", 0.35):
                st.session_state["msg_cara"] = "❌ Rostro no identificado. Por favor, intente de nuevo."
                _registrar_intento("Fallido", "No reconocido", jpg, b"", dict(emb_r=[float(t) for t in emb], modo_r="sface", emb_v=None, modo_v=None),
                                   dict(rostro=round(sc, 3), voz="—", final="—", candidato=u["nombre"], candidato_id=u["id"], motivo="Rostro por debajo del mínimo"))
                st.rerun(scope="fragment")
            st.session_state["cara_ok"] = dict(uid=u["id"], emb=[float(t) for t in emb], sc=sc, jpg=jpg)
            st.session_state["flujo"] = "voz"
            st.session_state.pop("msg_cara", None)
            st.rerun(scope="fragment")
    if msg:
        st.error(msg)
        st.button("↻ Intentar de nuevo", use_container_width=True, on_click=_reiniciar_flujo, args=("cara",))


def _paso_voz():
    ok = st.session_state.get("cara_ok")
    if not ok:
        return _reiniciar_flujo("cara")
    n = st.session_state.get("intento", 0)
    _paso_barra(1)
    st.caption("✔ Rostro confirmado. Ahora verifica tu voz.")
    ult = st.session_state.get("ultimo")
    if ult:
        r = ult["res"]
        st.error("🎙 Voz no identificada. Por favor, intente de nuevo.")
    with st.container(key="dlg_voz"):
        st.html("<div class='dlg-h'>🎙 Reconocimiento de voz</div>")
        digitos = "".join(f"<span class=\"dg\">{d}</span>" for d in _reto() if d.strip())
        st.html(f"<div class='reto'>Di en voz alta: {digitos}</div>")
        audio = st.audio_input("Graba 2 a 3 segundos", key=f"mic{n}", label_visibility="collapsed")
        if audio is not None:
            try:
                xa, _ = bio.leer_audio(audio)
                fg = _fig_onda(xa, (3.4, 0.8)); st.pyplot(fg, use_container_width=True); plt.close(fg)
            except Exception:
                pass
    c1, c2 = st.columns([3, 1])
    if c1.button("▶  Verificar voz", type="primary", use_container_width=True):
        if audio is None:
            st.warning("Graba primero los números.")
        else:
            with st.spinner("Verificando…"):
                _verificar_voz(audio, ok)
    c2.button("↺ Reiniciar", use_container_width=True, on_click=_reiniciar_flujo, args=("cara",))


def _verificar_voz(audio, ok):
    cfg = datos.config(); us = datos.usuarios()
    u = us.get(ok["uid"])
    if u is None:
        return _reiniciar_flujo("cara")
    try:
        x, _ = bio.leer_audio(audio)
        emb_v, modo_v = bio.embedding_voz(x)
    except ValueError as err:
        st.error(str(err)); return
    res = bio.evaluar(np.array(ok["emb"]), "sface", emb_v, modo_v, {u["id"]: u}, cfg)
    extra = dict(rostro=round(res["rostro"], 3), voz=round(res["voz"], 3), final=round(res["final"], 3), candidato=u["nombre"], candidato_id=u["id"])
    emb = dict(emb_r=ok["emb"], modo_r="sface", emb_v=[float(t) for t in emb_v], modo_v=modo_v)
    modo = st.session_state.get("modo_ver")
    if res["acceso"]:
        if modo:
            extra["motivo"] = f"Confirmación: {modo.get('titulo', '')}"
        _registrar_intento("Acceso", u["nombre"], ok["jpg"], audio.getvalue(), emb, extra)
        if modo:
            st.session_state["confirmado"] = modo["token"]
        else:
            st.session_state["usuario"] = {k: u[k] for k in ("id", "nombre", "rol")}
        for k in ("cara_ok", "ultimo", "reto", "flujo", "modo_ver"):
            st.session_state.pop(k, None)
        st.rerun()
    _registrar_intento("Fallido", "No reconocido", ok["jpg"], audio.getvalue(), emb, extra)
    st.session_state["ultimo"] = dict(res=extra, umbral=cfg["umbral"])
    st.session_state["intento"] = st.session_state.get("intento", 0) + 1       # nuevo widget de audio
    st.session_state.pop("reto", None)
    st.rerun(scope="fragment")


@st.dialog("Verificación biométrica", width="large")
def _dialogo_verificacion():
    """La cámara y el micrófono solo se activan aquí. Rostro en vivo (con prueba de vida) y después voz."""
    modo = st.session_state.get("modo_ver")
    st.html(f"<div class='dlg-sub'>{e(modo['titulo']) if modo else 'Confirma tu identidad mediante reconocimiento facial y de voz'}</div>")
    if modo and DEMO and modo["uid"] not in datos.usuarios():
        st.info("Modo demostración: este usuario de prueba no tiene perfil biométrico.")
        if st.button("Omitir verificación (solo demostración)", use_container_width=True):
            st.session_state["confirmado"] = modo["token"]; st.session_state.pop("modo_ver", None); st.rerun()
        return
    {"tut_cara": _tutorial_cara, "tut_voz": _tutorial_voz, "cara": _paso_cara, "voz": _paso_voz}.get(st.session_state.get("flujo", "cara"), _paso_cara)()


def _abrir(flujo, modo=None):
    st.session_state.pop("modo_ver", None)
    if modo:
        st.session_state["modo_ver"] = modo
    _reiniciar_flujo(flujo)
    _dialogo_verificacion()


def confirmar_identidad(usuario, token, titulo):
    """Abre la verificación (rostro en vivo + voz) para validar una acción del usuario que ya inició sesión.
    Al terminar bien, st.session_state['confirmado'] vale `token`."""
    _abrir("cara", dict(uid=usuario["id"], token=token, titulo=titulo))


def _login():
    _css_login()
    with st.container(key="stage"):
        with st.container(key="z_reg"):
            st.button(" ", key="b_reg", on_click=_ir, args=("registro",))
        with st.container(key="z_con"):
            st.button(" ", key="b_con", on_click=_ir, args=("consejos",))
        with st.container(key="z_inf"):
            st.button(" ", key="b_inf", on_click=_ir, args=("info",))
        with st.container(key="z_tema"):
            st.button(" ", key="b_tema", on_click=_alternar_tema)
        with st.container(key="z_ini"):
            a = st.button(" ", key="b_ini")
        with st.container(key="z_cara"):
            b = st.button(" ", key="b_cara")
        with st.container(key="z_voz"):
            c = st.button(" ", key="b_voz")
    if a:
        _abrir("cara")
    elif b:
        _abrir("tut_cara")
    elif c:
        _abrir("tut_voz")
    if DEMO:
        with st.container(key="demo_box"), st.expander("Modo demostración (solo desarrollo)"):
            st.caption("Entra directo a cada portal para revisar el diseño, sin biometría.")
            cols = [st.container() for _ in range(3)]
            for col, (rol, uid) in zip(cols, [("Estudiante", "STU-2025-047"), ("Supervisor", "SUP-2025-001"), ("Administrador", "ADM-2025-001")]):
                col.button(f"Entrar como {rol}", key=f"demo_{rol}", use_container_width=True,
                           on_click=lambda r=rol, i=uid: st.session_state.__setitem__("usuario", dict(id=i, nombre=f"{r} Demo", rol=r)))


# =================================================================== registro
CAPTURAS = 3           # capturas en vivo del rostro necesarias para registrarse


def _registro():
    st.button("← Volver", on_click=_ir, args=("login",))
    with panel("Registro de usuario"):
        primero = not datos.usuarios()
        if primero:
            st.info("Eres el primer usuario: tu cuenta será **Administrador**.")
        c1, c2, c3 = st.columns([2, 1.4, 1.4])
        nombre = c1.text_input("Nombre completo")
        ident = c2.text_input("ID / cédula")
        rol = c3.selectbox("Rol", ["Estudiante", "Supervisor"], disabled=primero)

        caps = st.session_state.setdefault("reg_caps", [])
        intento = st.session_state.get("reg_try", 0)
        marcas = "".join(f"<span class='stp {'ok' if i < len(caps) else ('on' if i == len(caps) else '')}'>{'✔' if i < len(caps) else i + 1} Captura {i + 1}</span>" for i in range(CAPTURAS))
        st.markdown(f"**Rostro en vivo** — se hacen {CAPTURAS} capturas con el mismo reconocimiento que usarás para ingresar. "
                    "Cada una debe coincidir con la anterior; las 3 quedan como tus referencias.")
        st.html(f"<div class='stps'>{marcas}</div>")
        if bio.modo_rostro() != "sface":
            st.error("No se pudo cargar el modelo de reconocimiento facial (SFace). Copia la carpeta Recursos/modelos del paquete y recarga la página.")
            if bio.SF_ERROR:
                st.caption(f"Detalle técnico: {bio.SF_ERROR}")
        elif len(caps) < CAPTURAS:
            sid = f"r{len(caps)}_{intento}"
            if f"rf{sid}" not in st.session_state:
                st.session_state[f"rf{sid}"] = _fases_nuevas()
            r = _CAM(fases=st.session_state[f"rf{sid}"], sid=sid, oscuro=tema() == "oscuro", key=f"regcam{sid}", default=None)
            if r and r.get("sid") == sid and not st.session_state.get(f"rh{sid}"):
                st.session_state[f"rh{sid}"] = True
                ok, texto, emb, jpg, an = _analizar_captura(r["frames"])
                if not ok:
                    st.session_state["reg_msg"] = "❌ " + texto
                    st.session_state["reg_try"] = intento + 1
                else:
                    sims = [bio.similitud_rostro(emb, c["emb"], "sface") for c in caps]
                    if sims and min(sims) < 0.75:
                        st.session_state["reg_msg"] = f"❌ Esta captura no parece la misma persona que la anterior (similitud {min(sims):.2f}). Repítela con buena luz."
                        st.session_state["reg_try"] = intento + 1
                    else:
                        caps.append(dict(emb=[float(t) for t in emb], jpg=jpg))
                        st.session_state.pop("reg_msg", None)
                st.rerun()
            if st.session_state.get("reg_msg"):
                st.error(st.session_state["reg_msg"])
                st.caption("La cámara se reinició: pulsa «Activar cámara» para repetir esta captura.")
        else:
            st.success(f"✔ {CAPTURAS} capturas coherentes: se usarán como tus referencias.")
            cc = st.columns(CAPTURAS + 3)
            for i, c in enumerate(caps):
                cc[i].image(c["jpg"], use_container_width=True)
            st.button("↺ Repetir las capturas", on_click=lambda: [st.session_state.__setitem__("reg_caps", []), st.session_state.pop("reg_msg", None)])

        st.markdown("**Grabaciones de voz** (3 obligatorias, 2 opcionales; 2–3 s cada una, di tu nombre o los números que quieras)")
        cols = st.columns(5)
        audios = [cols[i].audio_input(f"Voz {i + 1}", key=f"reg_mic{i}") for i in range(5)]
        for i, a in enumerate(audios):
            if a:
                try:
                    xa, _ = bio.leer_audio(a)
                    fg = _fig_onda(xa, (2.4, 0.7), 40)
                    cols[i].pyplot(fg, use_container_width=True); plt.close(fg)
                    cols[i].caption(f"Voz {i + 1}: {len(xa) / bio.SR:.1f} s")
                except Exception as err:
                    cols[i].warning(f"No se pudo leer: {err}")
        n_aud = sum(1 for a in audios if a)
        (st.success if n_aud >= 3 else st.info)(f"🎙 Grabaciones: {n_aud}/5 " + ("✔ suficientes (mínimo 3)" if n_aud >= 3 else "(mínimo 3)"))
        ok = st.checkbox("Doy mi consentimiento informado: se guardan vectores de características y una miniatura de mi rostro para que el administrador pueda verificar mi identidad. En los intentos de verificación también se guarda la foto y el audio para su revisión.")
        if st.button("Registrar", type="primary", disabled=not ok):
            _procesar_registro(nombre.strip(), ident.strip(), rol, caps, [a for a in audios if a])


def _procesar_registro(nombre, ident, rol, caps, audios):
    if not nombre or not ident:
        return st.error("Escribe tu nombre y tu ID.")
    if len(caps) < CAPTURAS:
        return st.error(f"Completa las {CAPTURAS} capturas del rostro en vivo.")
    if len(audios) < 3:
        return st.error("Graba al menos 3 muestras de voz.")
    vv, modo_v, errs = [], None, []
    with st.spinner("Calculando características…"):
        for a in audios:
            try:
                x, _ = bio.leer_audio(a)
                v, modo_v = bio.embedding_voz(x)
                vv.append(v)
            except Exception as err:
                errs.append(str(err))
    if len(vv) < 3:
        return st.error(f"Solo {len(vv)} grabaciones fueron válidas (mínimo 3)." + (f" Motivo: {errs[0]}" if errs else ""))
    try:
        u = datos.registrar_usuario(nombre, ident, rol, bio.perfil_rostro([c["emb"] for c in caps], "sface"), bio.perfil_voz(vv, modo_v),
                                   datos.guardar_foto("fotos", ident, caps[0]["jpg"]))
    except ValueError as err:
        return st.error(str(err))
    st.session_state["reg_caps"] = []
    st.session_state["vista"] = "login"
    st.session_state["registrado"] = f"Usuario registrado como {u['rol']}. Ya puedes iniciar la verificación."
    st.rerun()


# =================================================================== consejos / información
def _consejos():
    st.button("← Volver", on_click=_ir, args=("login",))
    with panel("Consejos para una buena verificación"):
        st.markdown("""
- **Iluminación:** de frente y uniforme; evita contraluz y sombras fuertes.
- **Cámara:** rostro centrado, sin gorra ni lentes oscuros, a unos 50 cm.
- **Voz:** ambiente silencioso, micrófono a 15–20 cm y lee el número que aparece en pantalla.
- **Registro:** usa fotos con distintos gestos y 3 grabaciones diferentes; mejora la robustez.
- **Si te rechaza:** repite en mejores condiciones; el administrador puede ajustar el umbral.
""")


def _info():
    st.button("← Volver", on_click=_ir, args=("login",))
    with panel("Información del sistema"):
        st.markdown(f"""
BioSeñal autentica personas combinando **rostro** y **voz**:

1. El rostro se convierte en un vector (embedding) y se compara por similitud coseno.
2. La voz se procesa con preénfasis, recorte de silencios y MFCC (banco Mel).
3. Ambas puntuaciones se fusionan: `final = w1·rostro + w2·voz` y se compara con el umbral.
4. En cada intento se muestra un número aleatorio para dificultar el uso de fotos o grabaciones.

**Privacidad:** no se guardan fotos ni audios, solo vectores de características.

Módulo de rostro activo: `{bio.modo_rostro()}` · Módulo de voz activo: `{bio.modo_voz()}`
""")


def mostrar():
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none}</style>", unsafe_allow_html=True)
    if st.session_state.get("vista", "login") != "login":
        _barra_superior()
    if st.session_state.get("registrado"):
        st.toast(st.session_state.pop("registrado"), icon="✅")
    {"login": _login, "registro": _registro, "consejos": _consejos, "info": _info}[st.session_state.get("vista", "login")]()
