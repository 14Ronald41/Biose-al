"""inicio_supervisor.py — Portal del Supervisor (empleado)."""
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import datos
from interfaz import (banner, barra_lateral, e, en_construccion, encabezado, estadisticas, panel, pantalla_acerca,
                      paleta, pie, tabla)

SECCIONES = [("Inicio", "home"), ("Gestionar Investigaciones", "menu_book"), ("Revisar Proyectos", "fact_check"),
             ("Solicitudes Pendientes", "pending_actions"), ("Reportes y Estadísticas", "analytics"), ("Usuarios", "groups"),
             ("Biblioteca Científica", "library_books"), ("Configuración", "settings"), ("Acerca de", "info")]


def _ir(sec):
    st.session_state["seccion"] = sec


PERIODOS = [7, 30, 90]


def _ciclar_periodo():
    p = st.session_state.get("dias", 30)
    st.session_state["dias"] = PERIODOS[(PERIODOS.index(p) + 1) % len(PERIODOS)] if p in PERIODOS else 30


def _solicitudes(u, limite=None):
    pend = [s for s in datos.solicitudes() if s["estado"] == "Pendiente" and s["tipo"] != "Corrección de datos"]
    if not pend:
        st.caption("No hay solicitudes pendientes.")
    for s in (pend[:limite] if limite else pend):
        c = st.columns([1.4, 1.6, 1.2, 1.2], vertical_alignment="center")
        c[0].write(s["tipo"] + (f": {s['titulo']}" if s.get("titulo") else "")); c[1].write(s["estudiante"]); c[2].write(s["fecha"])
        with c[3].popover("Revisar", use_container_width=True):
            st.markdown(f"**{s['tipo']}** de **{s['estudiante']}**" + (f"\n\n«{s['titulo']}»" if s.get("titulo") else ""))
            for k, v in (s.get("detalle") or {}).items():
                st.markdown(f"**{k}:** {v}")
            a, b = st.columns(2)
            if a.button("Aprobar", key="ap" + s["id"], type="primary"):
                datos.resolver_solicitud(s["id"], "Aprobado", u["nombre"]); st.rerun()
            if b.button("Rechazar", key="re" + s["id"]):
                datos.resolver_solicitud(s["id"], "Rechazado", u["nombre"]); st.rerun()


def _grafico():
    p = paleta()
    mes = lambda f: f[3:5] + "/" + f[8:10] if len(f) >= 10 else f
    proy = datos.proyectos()
    meses = sorted({mes(x["fecha"]) for x in proy}, key=lambda m: (m[3:], m[:2]))[-4:]
    comp = [sum(1 for x in proy if mes(x["fecha"]) == m and x["estado"] == "Completado") for m in meses]
    proc = [sum(1 for x in proy if mes(x["fecha"]) == m and x["estado"] != "Completado") for m in meses]
    fig, ax = plt.subplots(figsize=(5.6, 2.3))
    xs = np.arange(len(meses))
    ax.bar(xs - .18, comp, .36, color="#1E90FF", label="Completadas")
    ax.bar(xs + .18, proc, .36, color="#8B5CF6", label="En proceso")
    ax.set_xticks(xs); ax.set_xticklabels(meses)
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.legend(frameon=False, labelcolor=p["texto"], fontsize=8, loc="upper center", bbox_to_anchor=(.5, 1.18), ncol=2)
    ax.tick_params(colors=p["texto"], labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(p["borde"])
    fig.patch.set_alpha(0); ax.set_facecolor("none"); fig.tight_layout()
    return fig


def _revisar(u):
    pend = [x for x in datos.proyectos() if x["estado"] == "En revisión"]
    if not pend:
        st.caption("No hay proyectos en revisión.")
    for x in pend:
        c = st.columns([3, 1.5, 1, 1], vertical_alignment="center")
        c[0].write(f"📄 {x['titulo']} — {x['autor']}"); c[1].write(x["fecha"])
        if c[2].button("Aprobar", key="pa" + x["id"], type="primary"):
            datos.cambiar_estado_proyecto(x["id"], "Completado"); datos.evento(u["nombre"], f"Proyecto aprobado: {x['titulo']}"); st.rerun()
        if c[3].button("Devolver", key="pd" + x["id"]):
            datos.cambiar_estado_proyecto(x["id"], "En progreso"); datos.evento(u["nombre"], f"Proyecto devuelto: {x['titulo']}"); st.rerun()


def _inicio(u):
    banner(f"Bienvenido, {u['nombre']}", "Tu liderazgo impulsa la excelencia investigativa", "👥")
    proy, sol = datos.proyectos(), datos.solicitudes()
    estadisticas([("🧪", sum(p["estado"] == "Completado" for p in proy), "Investigaciones Finalizadas"),
                  ("📁", len(proy), "Proyectos Totales"),
                  ("✅", sum(s["estado"] != "Pendiente" for s in sol), "Solicitudes Atendidas"),
                  ("💬", sum(s["estado"] == "Pendiente" for s in sol), "Solicitudes Pendientes")])
    st.write("")
    a, b = st.columns(2, gap="medium")
    with a:
        with panel("Actividad Reciente", f"Últimos {st.session_state.get('dias', 30)} días ⟳", _ciclar_periodo):
            tabla(["Fecha", "Usuario", "Actividad", "Estado"], [[x["fecha"], x["usuario"], x["accion"], x["estado"]] for x in datos.actividad(n=4, dias=st.session_state.get("dias", 30))], 3)
        with panel("Resumen de Investigaciones"):
            st.pyplot(_grafico(), use_container_width=True)
    with b:
        with panel("Solicitudes Pendientes", "Ver todas →", "Solicitudes Pendientes"):
            _solicitudes(u, 3)
        with panel("Reportes por Entregar"):
            c1, c2 = st.columns([2, 1], vertical_alignment="center")
            c1.markdown("📋 **Reporte de Investigaciones**<br>Pendientes de entrega", unsafe_allow_html=True)
            c2.button("Gestionar Reportes", type="primary", on_click=_ir, args=("Reportes y Estadísticas",))
    pie("Conocimiento que conecta")


def mostrar(usuario):
    sec = barra_lateral(SECCIONES)
    encabezado("Portal del Supervisor", "Supervisa, gestiona y impulsa el conocimiento", usuario)
    if sec == "Inicio":
        _inicio(usuario)
    elif sec == "Revisar Proyectos":
        with panel("Revisar Proyectos"):
            _revisar(usuario)
    elif sec == "Solicitudes Pendientes":
        with panel("Solicitudes Pendientes"):
            _solicitudes(usuario)
    elif sec == "Gestionar Investigaciones":
        with panel("Investigaciones"):
            tabla(["Proyecto", "Autor", "Fecha", "Estado"], [[p["titulo"], p["autor"], p["fecha"], p["estado"]] for p in datos.proyectos()], 3)
    elif sec == "Usuarios":
        with panel("Usuarios registrados"):
            tabla(["Nombre", "ID", "Rol", "Registro"], [[x["nombre"], x["id"], x["rol"], x["creado"]] for x in datos.usuarios().values()])
    elif sec == "Acerca de":
        pantalla_acerca()
    else:
        en_construccion(sec)
