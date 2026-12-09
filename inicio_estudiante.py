"""inicio_estudiante.py — Portal del Estudiante."""
import streamlit as st

import datos
from pantalla_acceso import confirmar_identidad
from interfaz import (banner, barra_lateral, e, en_construccion, encabezado, panel, pantalla_acerca, pie, tabla,
                      tarjeta_libro, chip)

SECCIONES = [("Inicio", "home"), ("Biblioteca de Investigaciones", "menu_book"), ("Mis Proyectos", "folder"),
             ("Mis Actividades", "bar_chart"), ("Mi Perfil", "person"), ("Recursos", "school"), ("Acerca de", "info")]


def _ir(sec):
    st.session_state["seccion"] = sec


AREAS = ["Biometría facial", "Reconocimiento de voz", "Seguridad y control de acceso", "Inteligencia artificial", "Procesamiento de señales", "Otra"]


def _pedir(u, tipo, titulo, detalle):
    """Guarda la solicitud en espera y abre la verificación biométrica; al validarse se envía (ver _procesar_confirmacion)."""
    st.session_state["pend_sol"] = dict(tipo=tipo, titulo=titulo, detalle=detalle)
    confirmar_identidad(u, "sol", f"Confirma tu identidad para enviar la solicitud: {titulo}")


def _procesar_confirmacion(u):
    tok = st.session_state.pop("confirmado", None)
    pend = st.session_state.pop("pend_sol", None) if tok == "sol" else None
    if not pend:
        return
    r = datos.crear_solicitud(pend["tipo"], u["nombre"], u["id"], pend["titulo"], pend["detalle"])
    st.session_state["n_form"] = st.session_state.get("n_form", 0) + 1        # formularios nuevos y vacíos
    if r:
        st.toast("Identidad verificada. Solicitud enviada: queda pendiente de aprobación del supervisor.", icon="✅")
    else:
        st.toast("Ya tienes una solicitud igual pendiente; no se creó otra.", icon="ℹ️")


def _biblioteca(u, completa=False):
    q = st.text_input("Buscar", placeholder="Buscar investigaciones, temas o autores…", label_visibility="collapsed",
                      key="q_bib_" + str(completa))
    tema = st.radio("Tema", ["Todas", "Biometría", "Voz", "Seguridad", "IA"], horizontal=True, label_visibility="collapsed",
                    key="t_bib_" + str(completa))
    items = [i for i in datos.BIBLIOTECA if (tema == "Todas" or i["tema"] == tema)
             and q.lower() in (i["titulo"] + i["desc"]).lower()]
    if not items:
        st.caption("No hay resultados.")
    n = st.session_state.get("n_form", 0)
    lote = items if completa else items[:3]
    for fila in range(0, len(lote), 3):
        cols = st.columns(3)
        for j, (c, it) in enumerate(zip(cols, lote[fila:fila + 3])):
            k = f"{int(completa)}_{fila + j}_{n}"
            with c:
                tarjeta_libro(it)
                with st.popover("Ver Detalles", use_container_width=True):
                    st.markdown(f"**{it['titulo']}**\n\n{it['desc']}\n\nTema: {it['tema']} · {it['tipo']} · {it['mb']} MB")
                est = datos.estado_solicitud(u["id"], "Lectura", it["titulo"])
                if est == "Aprobado":
                    with st.popover("📖 Leer documento", use_container_width=True):
                        st.markdown(f"### {it['titulo']}\n*{it['tema']} · {it['tipo']} · {it['mb']} MB*\n\n{it['desc']}")
                        st.info("Acceso aprobado por el supervisor. Aquí se abriría el documento completo (PDF).")
                        st.download_button("⬇ Descargar resumen", f"{it['titulo']}\n\n{it['desc']}\n", file_name="resumen.txt", key="dl" + k)
                elif est == "Pendiente":
                    st.button("⏳ Solicitud pendiente", disabled=True, use_container_width=True, key="pe" + k)
                else:
                    with st.popover("🔐 " + ("Volver a pedir" if est == "Rechazado" else "Pedir aprobación"), use_container_width=True):
                        if est == "Rechazado":
                            st.warning("Tu solicitud anterior fue rechazada. Puedes enviar otra con más detalle.")
                        st.caption("El supervisor debe aprobar el acceso. Para validar tu solicitud se verificará tu identidad (rostro y voz).")
                        mot = st.text_area("¿Para qué necesitas este documento?", key="mo" + k, placeholder="Ej.: lo usaré en mi proyecto sobre…")
                        uso = st.selectbox("Uso previsto", ["Estudio personal", "Proyecto de investigación", "Trabajo final / tesis"], key="us" + k)
                        if st.button("🔐 Verificar identidad y enviar", type="primary", use_container_width=True, key="en" + k):
                            if len(mot.strip()) < 10:
                                st.warning("Explica brevemente el motivo (mínimo 10 caracteres).")
                            else:
                                _pedir(u, "Lectura", it["titulo"], {"Documento": it["titulo"], "Tema": it["tema"], "Motivo": mot.strip(), "Uso previsto": uso})


def _proyectos(u, completo=False):
    n = st.session_state.get("n_form", 0); k = f"{int(completo)}_{n}"
    mios = [p for p in datos.proyectos() if p["autor"] == u["nombre"]]
    sols = [x for x in datos.solicitudes() if x.get("uid") == u["id"] and x["tipo"] == "Proyecto" and x["estado"] != "Aprobado"]
    with st.popover("➕  Solicitar nuevo proyecto", use_container_width=True):
        st.markdown("**Solicitud de proyecto**")
        st.caption("El supervisor revisa los datos y aprueba o rechaza. Para enviarla se verifica tu identidad (rostro y voz).")
        t = st.text_input("Título del proyecto *", key="np_t" + k)
        area = st.selectbox("Área enfocada *", AREAS, key="np_a" + k)
        obj = st.text_area("Objetivo del proyecto *", key="np_o" + k, placeholder="¿Qué quieres lograr?")
        alc = st.text_area("Descripción y alcance", key="np_d" + k, placeholder="Qué incluye y qué no incluye")
        req = st.text_area("Requisitos y recursos necesarios", key="np_r" + k, placeholder="Datos, equipos, documentos de la biblioteca, asesoría…")
        dur = st.selectbox("Duración estimada", ["1 mes", "2 a 3 meses", "Un semestre", "Más de un semestre"], key="np_u" + k)
        if st.button("🔐 Verificar identidad y enviar solicitud", type="primary", use_container_width=True, key="np_b" + k):
            if not t.strip() or len(obj.strip()) < 10:
                st.warning("Completa el título y el objetivo (mínimo 10 caracteres).")
            else:
                _pedir(u, "Proyecto", t.strip(), {"Área enfocada": area, "Objetivo": obj.strip(), "Descripción y alcance": alc.strip() or "—",
                                                   "Requisitos y recursos": req.strip() or "—", "Duración estimada": dur})
    if not mios and not sols:
        st.caption("Aún no tienes proyectos. Solicita el primero.")
    lista = [("Solicitud " + x["estado"], x["titulo"], x["fecha"]) for x in sols] + [(p["estado"], p["titulo"], p["fecha"]) for p in mios]
    for est, tit, fec in (lista if completo else lista[:3]):
        st.markdown(f"📄 **{e(tit)}** &nbsp; {chip(est.replace('Solicitud Pendiente', 'Pendiente').replace('Solicitud Rechazado', 'Rechazado'))}<br><small>{fec}</small>",
                    unsafe_allow_html=True)


def _perfil(u):
    f = datos.buscar_usuario(u["id"]) or {}
    st.markdown(f"**Nombre:** {f.get('nombre', u['nombre'])}  \n**Cédula/ID:** {u['id']}  \n**Rol:** {u['rol']}")
    est = None
    for q in datos.solicitudes():
        if q.get("uid") == u["id"] and q["tipo"] == "Corrección de datos":
            est = q; break
    if est and est["estado"] == "Pendiente":
        st.info("Tienes una corrección de datos pendiente de aprobación del administrador.")
        return
    if est:
        st.caption(f"Última solicitud de corrección: {est['estado']}.")
    st.markdown("**¿Te equivocaste en tu nombre o cédula?** Solicita la corrección; el administrador debe aprobarla.")
    n = st.session_state.get("n_form", 0)
    nn = st.text_input("Nombre correcto", value=u["nombre"], key=f"pf_n{n}")
    ni = st.text_input("Cédula / ID correcta", value=u["id"], key=f"pf_i{n}")
    mo = st.text_input("Motivo (opcional)", key=f"pf_m{n}")
    if st.button("🔐 Verificar identidad y solicitar corrección", type="primary", use_container_width=True, key=f"pf_b{n}"):
        if not nn.strip() or not ni.strip():
            st.error("Escribe el nombre y la cédula.")
        elif nn.strip() == u["nombre"] and ni.strip() == u["id"]:
            st.warning("No cambiaste ningún dato.")
        else:
            _pedir(u, "Corrección de datos", f"{nn.strip()} · {ni.strip()}", {"Nombre nuevo": nn.strip(), "Cédula/ID nueva": ni.strip(), "Motivo": mo.strip() or "—"})


def _actividades(u, n=3):
    act = datos.actividad(u["nombre"], n)
    if not act:
        st.caption("Sin actividad registrada todavía.")
    for a in act:
        st.markdown(f"● {e(a['accion'])} <span style='float:right;color:var(--suave)'>{a['fecha']}</span>", unsafe_allow_html=True)


def _inicio(u):
    banner(f"Bienvenido, {u['nombre'].split()[0]}", "Tu conocimiento, nuestro propósito.", "🎓")
    izq, der = st.columns([1.6, 1], gap="medium")
    with izq:
        with panel("Biblioteca de Investigaciones", "Ver todas →", "Biblioteca de Investigaciones"):
            _biblioteca(u)
        with panel("Recursos Rápidos"):
            c = st.columns(4)
            for col, t in zip(c, ["📖 Guías y Tutoriales", "▶ Videos Educativos", "⬇ Material de Apoyo", "❓ Preguntas Frecuentes"]):
                col.button(t, use_container_width=True, key="rr" + t, on_click=_ir, args=("Recursos",))
    with der:
        with panel("Mis Proyectos", "Ver todos →", "Mis Proyectos"):
            _proyectos(u)
        with panel("Mis Actividades", "Ver historial →", "Mis Actividades"):
            _actividades(u)
    pie("Ciencia que conecta")


def mostrar(usuario):
    _procesar_confirmacion(usuario)
    sec = barra_lateral(SECCIONES)
    encabezado("Portal del Estudiante", "Explora, aprende y desarrolla tu conocimiento", usuario)
    if sec == "Inicio":
        _inicio(usuario)
    elif sec == "Biblioteca de Investigaciones":
        with panel("Biblioteca de Investigaciones"):
            _biblioteca(usuario, True)
    elif sec == "Mis Proyectos":
        with panel("Mis Proyectos"):
            _proyectos(usuario, True)
    elif sec == "Mis Actividades":
        with panel("Mis Actividades"):
            tabla(["Fecha", "Actividad", "Estado"], [[a["fecha"], a["accion"], a["estado"]] for a in datos.actividad(usuario["nombre"], 50)], 2)
    elif sec == "Mi Perfil":
        with panel("Mi Perfil"):
            _perfil(usuario)
    elif sec == "Recursos":
        with panel("Recursos"):
            st.markdown("- 📖 **Guías y tutoriales:** introducción a MFCC, embeddings y fusión.\n- ▶ **Videos educativos:** (agrega aquí tus enlaces).\n"
                        "- ⬇ **Material de apoyo:** Oppenheim & Schafer; Davis & Mermelstein (1980).\n- ❓ **Preguntas frecuentes:** ¿Se guardan mis fotos? No, solo vectores.")
    else:
        pantalla_acerca()
