"""inicio_administrador.py — Panel de Administrador."""
import io
import os
import time
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import biometria as bio
import datos
from interfaz import (H, banner, barra_lateral, e, en_construccion, encabezado, estadisticas, panel, pantalla_acerca,
                      paleta, pie, tabla)

SECCIONES = [("Inicio", "home"), ("Gestión de Usuarios", "groups"), ("Control de Acceso", "shield"), ("Investigaciones", "menu_book"),
             ("Reportes y Estadísticas", "analytics"), ("Configuración del Sistema", "settings"),
             ("Seguridad Biométrica", "fingerprint"), ("Respaldos y Mantenimiento", "storage"), ("Acerca de", "info")]


def _ir(sec):
    st.session_state["seccion"] = sec


def _estilo_ax(ax, fig):
    p = paleta()
    ax.tick_params(colors=p["texto"], labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(p["borde"])
    fig.patch.set_alpha(0); ax.set_facecolor("none"); fig.tight_layout()


def _intentos():
    return [a for a in datos.leer("actividad", []) if a["accion"] == "Verificación biométrica"]


def _dona(us):
    p = paleta()
    cuenta = [sum(u["rol"] == r for u in us.values()) for r in datos.ROLES]
    fig, ax = plt.subplots(figsize=(2.2, 2.2))
    if sum(cuenta):
        ax.pie(cuenta, colors=["#1E90FF", "#8B5CF6", "#19C6D8"], wedgeprops=dict(width=.32), startangle=90)
    else:
        ax.pie([1], colors=[p["borde"]], wedgeprops=dict(width=.32))
    ax.text(0, 0, f"{len(us)}\nUsuarios", ha="center", va="center", color=p["texto"], fontsize=11)
    fig.patch.set_alpha(0)
    return fig, cuenta


PERIODOS = [7, 30, 90]


def _ciclar_periodo():
    p = st.session_state.get("dias", 30)
    st.session_state["dias"] = PERIODOS[(PERIODOS.index(p) + 1) % len(PERIODOS)] if p in PERIODOS else 30


def _linea():
    p = paleta()
    act = datos.actividad(n=100000, dias=st.session_state.get("dias", 30))
    dias = sorted({a["fecha"][:10] for a in act}, key=lambda d: (d[6:], d[3:5], d[:2]))[-7:]
    ys = [sum(a["fecha"][:10] == d for a in act) for d in dias]
    fig, ax = plt.subplots(figsize=(3.6, 2.2))
    if dias:
        ax.plot(range(len(dias)), ys, "-o", color="#1E90FF", ms=4)
        ax.fill_between(range(len(dias)), ys, alpha=.15, color="#1E90FF")
        ax.set_xticks(range(len(dias))); ax.set_xticklabels([d[:5] for d in dias], fontsize=7)
    ax.set_title("Eventos por día", color=p["texto"], fontsize=9)
    if not dias:
        ax.axis("off")
    _estilo_ax(ax, fig)
    return fig


def _inicio(u):
    us, proy, sol = datos.usuarios(), datos.proyectos(), datos.solicitudes()
    banner(f"Bienvenido, {u['nombre']}", "Administra, supervisa y asegura el funcionamiento de BioSeñal", "👥")
    ints = _intentos()
    exito = (100 * sum(i["estado"] == "Acceso" for i in ints) / len(ints)) if ints else 0
    estadisticas([("👥", len(us), "Usuarios Registrados"), ("🧪", len(proy), "Investigaciones Totales"),
                  ("✅", f"{exito:.0f}%", "Verificaciones exitosas"), ("📅", sum(s["estado"] == "Pendiente" for s in sol), "Solicitudes Pendientes")])
    st.write("")
    a, b = st.columns(2, gap="medium")
    with a:
        with panel("Resumen del Sistema", f"Últimos {st.session_state.get('dias', 30)} días ⟳", _ciclar_periodo):
            c1, c2, c3 = st.columns([1, 1.1, 1.6], vertical_alignment="center")
            fig, cuenta = _dona(us)
            c1.pyplot(fig, use_container_width=True)
            tot = max(sum(cuenta), 1)
            c2.markdown("<br>".join(f"● {r} {100 * n // tot}%" for r, n in zip(datos.ROLES, cuenta)), unsafe_allow_html=True)
            c3.pyplot(_linea(), use_container_width=True)
        with panel("Actividad Reciente", "Ver todas →", "Control de Acceso"):
            tabla(["Fecha", "Usuario", "Actividad", "Estado"], [[x["fecha"], x["usuario"], x["accion"], x["estado"]] for x in datos.actividad(n=4, dias=st.session_state.get("dias", 30))], 3)
    with b:
        with panel("Gestión del Sistema", "Configuración Avanzada →", "Configuración del Sistema"):
            c = st.columns(4)
            for col, (t, s) in zip(c, [("👤 Usuarios", "Gestión de Usuarios"), ("🔒 Acceso", "Control de Acceso"),
                                       ("📄 Reportes", "Reportes y Estadísticas"), ("🗄 Respaldos", "Respaldos y Mantenimiento")]):
                col.button(t, key="g" + s, use_container_width=True, on_click=_ir, args=(s,))
        with panel("Seguridad y Estado del Sistema"):
            ult = next((i for i in ints if i["estado"] == "Acceso"), None)
            st.markdown(f"✅ **Sistema operativo**<br>🧬 Módulo de rostro: `{bio.modo_rostro()}`<br>🎙 Módulo de voz: `{bio.modo_voz()}`<br>"
                        f"🔑 Último acceso biométrico: {ult['fecha'] if ult else '—'}<br>🗄 Base de datos local: conectada", unsafe_allow_html=True)
    pie("Innovación en ciencia y tecnología")


def _foto_uri(rel, px=96):
    import base64
    b = datos.leer_foto(rel) if rel else None
    if not b:
        return ""
    return f"data:image/jpeg;base64,{base64.b64encode(b).decode()}"


def _img(rel, px=96, radio="14px"):
    u = _foto_uri(rel)
    if not u:
        return H("<div style='width:%dpx;height:%dpx;border-radius:%s;background:rgba(120,150,200,.2);display:flex;align-items:center;justify-content:center'>👤</div>" % (px, px, radio))
    return H(f"<img src='{u}' style='width:{px}px;height:{px}px;object-fit:cover;border-radius:{radio};border:1px solid var(--bor)'>")


def _usuarios():
    us = datos.usuarios()
    with panel("Gestión de Usuarios"):
        if not us:
            st.caption("Aún no hay usuarios registrados.")
        for uid, x in us.items():
            c = st.columns([.9, 2.0, 1.3, 1.6, 1.3, .6], vertical_alignment="center")
            if x.get("foto") and _foto_uri(x["foto"]):
                c[0].markdown(f"<img src='{_foto_uri(x['foto'])}' style='width:72px;height:72px;object-fit:cover;border-radius:12px'>", unsafe_allow_html=True)
            else:
                c[0].write("👤")
            c[1].markdown(f"**{x['nombre']}**")
            c[2].write(uid)
            rol = c[3].selectbox("Rol", datos.ROLES, index=datos.ROLES.index(x["rol"]), key="rol" + uid, label_visibility="collapsed")
            if rol != x["rol"]:
                datos.cambiar_rol(uid, rol); st.rerun()
            c[4].write(x["creado"])
            if c[5].button("🗑", key="del" + uid):
                datos.eliminar_usuario(uid); st.rerun()
            if x.get("foto") and _foto_uri(x["foto"]):
                with c[0].popover("🔍 ver"):
                    st.markdown(f"<img src='{_foto_uri(x['foto'])}' style='width:300px;max-width:100%;border-radius:16px;border:1px solid var(--bor)'><br><b>{x['nombre']}</b><br>{uid} · {x['rol']}", unsafe_allow_html=True)


def _celda(v, minimo):
    if not isinstance(v, (int, float)):
        return v
    ok = v >= minimo
    col = "#35D07F" if ok else "#FF6B6B"
    return H(f"<span style='color:{col};font-weight:600'>{v:.3f} {'✔' if ok else '✖'}</span>")


def _fecha(txt):
    import datetime as dt
    try:
        return dt.datetime.strptime(txt, "%d/%m/%Y %H:%M")
    except Exception:
        return dt.datetime.min


def _bloques(ints, ventana_min=30):
    """Agrupa intentos consecutivos de la misma persona (o del mismo parecido) en bloques."""
    bl = []
    for i in ints:                                     # de más reciente a más antiguo
        clave = i["extra"].get("candidato_id") or i["usuario"]
        t = _fecha(i["fecha"])
        if bl and bl[-1]["clave"] == clave and abs((bl[-1]["t"] - t).total_seconds()) <= ventana_min * 60:
            bl[-1]["items"].append(i); bl[-1]["t"] = t
        else:
            bl.append(dict(clave=clave, items=[i], t=t))
    return bl


def _fila_intento(i, cfg, us, k):
    x = i["extra"]; iid = x.get("intento_id")
    um, mm = x.get("umbral", cfg["umbral"]), x.get("min_modal", cfg.get("min_modal", 0.35))
    c = st.columns([1, 2.4, 1.6], vertical_alignment="center", gap="medium")
    if datos.leer_foto(x.get("foto")):
        c[0].markdown(f"<img src='{_foto_uri(x['foto'])}' style='width:100%;border-radius:12px'>", unsafe_allow_html=True)
    with c[1]:
        st.markdown(f"**{i['fecha']}** · {i['estado']}" + (f" · _{x['motivo']}_" if x.get("motivo") else ""))
        st.markdown(f"Rostro {_celda(x.get('rostro'), mm)} · Voz {_celda(x.get('voz'), mm)} · Final {_celda(x.get('final'), um)}".replace("<span", "<span"), unsafe_allow_html=True)
        wav = datos.leer_foto(x.get("audio")) if x.get("audio") else None
        if wav:
            st.audio(wav, format="audio/wav")
        if x.get("revisado"):
            st.caption(f"✔ Confirmado como {x['revisado']}")
    with c[2]:
        if iid and not x.get("revisado") and us:
            ids = list(us.keys())
            por_defecto = ids.index(x["candidato_id"]) if x.get("candidato_id") in ids else 0
            uid = st.selectbox("Es en realidad…", ids, index=por_defecto, key=f"q{k}{iid}", format_func=lambda z: f"{us[z]['nombre']} ({z})")
            if st.button("✔ Es esta persona", key=f"ok{k}{iid}", use_container_width=True):
                emb = datos.leer_intento(iid)
                ok, msg = datos.agregar_muestra(uid, emb) if emb else (False, "No se encontraron los datos del intento.")
                if ok:
                    datos.actualizar_intento(iid, revisado=f"{us[uid]['nombre']} ({uid})")
                    st.rerun()
                st.error(msg)
        if st.button("🗑 Descartar", key=f"d{k}{iid}{i['fecha']}", use_container_width=True):
            datos.eliminar_eventos([i]); st.rerun()


def _acceso():
    cfg = datos.config(); us = datos.usuarios()
    ints = _intentos()
    with panel("Control de Acceso — intentos de verificación"):
        st.markdown(f"**Requisitos para entrar:** final ≥ **{cfg['umbral']:.2f}** · rostro ≥ **{cfg.get('min_modal', 0.35):.2f}** · voz ≥ **{cfg.get('min_modal', 0.35):.2f}** "
                    "(se ajustan en *Configuración del Sistema*). Los intentos seguidos de una misma persona se agrupan en bloques.")
        c = st.columns([1.3, 1.3, 3])
        with c[0].popover("🧹 Limpiar historial", use_container_width=True):
            fall = [i for i in ints if i["estado"] == "Fallido"]
            st.caption(f"{len(ints)} intentos en total · {len(fall)} fallidos.")
            conf = st.checkbox("Confirmo que quiero borrar (no se puede deshacer)", key="conf_borrar")
            if st.button(f"Eliminar los {len(fall)} intentos fallidos", disabled=not conf or not fall, use_container_width=True):
                datos.eliminar_eventos(fall); st.rerun()
            if st.button(f"Eliminar todo el historial ({len(ints)})", disabled=not conf or not ints, use_container_width=True):
                datos.eliminar_eventos(ints); st.rerun()
        c[1].caption(f"{len(_bloques(ints))} bloques")
        st.write("")
        bl = _bloques(ints)
        if not bl:
            st.caption("Todavía no hay intentos de verificación.")
        for n, b in enumerate(bl[:40]):
            items = b["items"]; k = f"{n}_"
            acc = any(i["estado"] == "Acceso" for i in items)
            nombre = items[0]["extra"].get("candidato") or items[0]["usuario"]
            cid = items[0]["extra"].get("candidato_id", "")
            r = max((i["extra"].get("rostro") for i in items if isinstance(i["extra"].get("rostro"), (int, float))), default="—")
            v = max((i["extra"].get("voz") for i in items if isinstance(i["extra"].get("voz"), (int, float))), default="—")
            with st.container(border=True):
                fotos = ""
                for i in items[:8]:
                    f = _foto_uri(i["extra"].get("foto"))
                    if f:
                        fotos += f"<img src='{f}' class='{'bien' if i['estado'] == 'Acceso' else 'mal'}'>"
                estado = "<span style='color:#35D07F'>✔ Accedió</span>" if acc else "<span style='color:#FF6B6B'>✖ Sin acceso</span>"
                rr = f"{r:.2f}" if isinstance(r, float) else r; vv = f"{v:.2f}" if isinstance(v, float) else v
                st.markdown(f"<div class='bloque'>{fotos}<div><b style='font-size:1.15rem'>{e(nombre)}</b> <small>({e(cid)})</small><br>"
                            f"{len(items)} intento(s) · {e(items[-1]['fecha'])} → {e(items[0]['fecha'])} · {estado}<br>"
                            f"<small>Mejor rostro {rr} · mejor voz {vv}</small></div></div>", unsafe_allow_html=True)
                pend = [i for i in items if i["estado"] == "Fallido" and not i["extra"].get("revisado") and i["extra"].get("intento_id")]
                cc = st.columns([2.2, 1.8, 1.2])
                if pend and us:
                    ids = list(us.keys())
                    pd = ids.index(cid) if cid in ids else 0
                    uid = cc[0].selectbox("Es en realidad…", ids, index=pd, key=f"bq{k}", format_func=lambda z: f"{us[z]['nombre']} ({z})", label_visibility="collapsed")
                    if cc[1].button(f"✔ Confirmar los {len(pend)} fallidos", key=f"bok{k}", use_container_width=True):
                        nuevos = 0
                        for i in pend:
                            emb = datos.leer_intento(i["extra"]["intento_id"])
                            if emb and datos.agregar_muestra(uid, emb)[0]:
                                nuevos += 1
                            datos.actualizar_intento(i["extra"]["intento_id"], revisado=f"{us[uid]['nombre']} ({uid})")
                        st.session_state["aviso_acc"] = f"Se añadieron {nuevos} referencias nuevas al perfil de {us[uid]['nombre']} (las repetidas se omiten)."
                        st.rerun()
                if cc[2].button("🗑 Eliminar bloque", key=f"bdel{k}", use_container_width=True):
                    datos.eliminar_eventos(items); st.rerun()
                with st.expander(f"Ver y revisar los {len(items)} intento(s)"):
                    for j, i in enumerate(items):
                        _fila_intento(i, cfg, us, f"{k}{j}")
                        st.divider()
        if st.session_state.get("aviso_acc"):
            st.success(st.session_state.pop("aviso_acc"))
        st.caption("✔ = supera el mínimo requerido · ✖ = no lo supera. «Es en realidad…» sirve para enseñarle al sistema: confirmar un intento añade esa foto/voz como referencia nueva (si no es la misma imagen).")


def _corregir_datos():
    us = datos.usuarios()
    pend = [q for q in datos.solicitudes() if q["tipo"] == "Corrección de datos" and q["estado"] == "Pendiente"]
    with panel(f"Corrección de datos de usuarios" + (f" — {len(pend)} solicitud(es) pendiente(s)" if pend else "")):
        for q in pend:
            d = q.get("detalle") or {}
            c = st.columns([2.4, 2.8, .9, .9], vertical_alignment="center")
            c[0].markdown(f"**{q['estudiante']}** ({q.get('uid')})")
            c[1].markdown(f"→ **{d.get('Nombre nuevo', '—')}** · {d.get('Cédula/ID nueva', '—')}" + (f"<br><small>{d.get('Motivo', '')}</small>" if d.get("Motivo") else ""), unsafe_allow_html=True)
            if c[2].button("Aprobar", key="cd_ok" + q["id"], type="primary", use_container_width=True):
                datos.resolver_solicitud(q["id"], "Aprobado", "Administrador"); st.rerun()
            if c[3].button("Rechazar", key="cd_no" + q["id"], use_container_width=True):
                datos.resolver_solicitud(q["id"], "Rechazado", "Administrador"); st.rerun()
        st.markdown("**Editar directamente** (el administrador no necesita aprobación)")
        if not us:
            st.caption("Aún no hay usuarios registrados."); return
        uid = st.selectbox("Usuario", list(us), format_func=lambda z: f"{us[z]['nombre']} ({z})", key="cd_uid")
        nn = st.text_input("Nombre", value=us[uid]["nombre"], key="cd_nom" + uid)
        ni = st.text_input("Cédula / ID", value=uid, key="cd_id" + uid)
        if st.button("Guardar corrección", key="cd_gu", type="primary"):
            ok, msg = datos.cambiar_datos(uid, nn, ni)
            if ok:
                st.toast(msg, icon="✅"); st.rerun()
            else:
                st.error(msg)


def _config():
    c = datos.config()
    with panel("Configuración del Sistema"):
        w = st.slider("Peso del rostro (w1)", 0.0, 1.0, float(c["w_rostro"]), .05)
        st.caption(f"Peso de la voz (w2) = {1 - w:.2f}")
        um = st.slider("Umbral de aceptación", 0.3, 0.99, float(c["umbral"]), .01)
        mm = st.slider("Mínimo por modalidad (rostro y voz)", 0.0, 0.9, float(c.get("min_modal", 0.35)), .05)
        st.caption("Ambas puntuaciones deben superar este mínimo: así nadie entra solo con la foto de otra persona.")
        if st.button("Guardar", type="primary"):
            datos.guardar_config(dict(w_rostro=w, w_voz=round(1 - w, 2), umbral=um, min_modal=mm))
            datos.evento("Administrador", "Configuración actualizada")
            st.success("Configuración guardada.")
    _corregir_datos()


def _reportes():
    ints = _intentos()
    with panel("Reportes y Estadísticas"):
        ok = [i for i in ints if i["estado"] == "Acceso"]
        st.markdown(f"Intentos: **{len(ints)}** · Accesos: **{len(ok)}** · Rechazos: **{len(ints) - len(ok)}**")
        pts = [i["extra"]["final"] for i in ints if "final" in i["extra"]]
        if pts:
            fig, ax = plt.subplots(figsize=(5, 2.4))
            ax.hist(pts, bins=10, range=(0, 1), color="#1E90FF")
            ax.axvline(datos.config()["umbral"], color="#8B5CF6", ls="--", label="umbral")
            ax.legend(frameon=False, labelcolor=paleta()["texto"], fontsize=8)
            _estilo_ax(ax, fig)
            st.pyplot(fig, use_container_width=False)
            st.caption("Con intentos etiquetados (propios vs. impostores) se calculan FAR y FRR; ver README.")
        else:
            st.caption("Todavía no hay intentos registrados.")


def _seguridad():
    with panel("Seguridad Biométrica"):
        st.markdown(f"- Módulo de rostro: `{bio.modo_rostro()}` {'(instala DeepFace para mayor precisión)' if bio.modo_rostro() != 'deepface' else ''}\n"
                    f"- Módulo de voz: `{bio.modo_voz()}`\n- Perfiles guardados: **{len(datos.usuarios())}** (solo vectores)\n"
                    "- Antisuplantación: número aleatorio por intento.")


def _respaldos():
    with panel("Respaldos y Mantenimiento"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in os.listdir(datos.DIR):
                z.write(os.path.join(datos.DIR, f), f)
        st.download_button("⬇ Descargar respaldo (.zip)", buf.getvalue(), f"BioSenal_respaldo_{time.strftime('%Y%m%d')}.zip", "application/zip")
        if st.button("Borrar historial de actividad"):
            datos.guardar("actividad", []); st.success("Historial borrado.")


def mostrar(usuario):
    sec = barra_lateral(SECCIONES)
    encabezado("Panel de Administrador", "Control total, seguridad y gestión del sistema", usuario)
    {"Inicio": lambda: _inicio(usuario), "Gestión de Usuarios": _usuarios, "Control de Acceso": _acceso,
     "Configuración del Sistema": _config, "Reportes y Estadísticas": _reportes, "Seguridad Biométrica": _seguridad,
     "Respaldos y Mantenimiento": _respaldos, "Acerca de": pantalla_acerca,
     "Investigaciones": lambda: tabla(["Proyecto", "Autor", "Fecha", "Estado"], [[p["titulo"], p["autor"], p["fecha"], p["estado"]] for p in datos.proyectos()], 3),
     }.get(sec, lambda: en_construccion(sec))()
