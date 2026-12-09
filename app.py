"""
app.py — punto de entrada de BioSeñal.
Ejecutar:  streamlit run app.py
"""
import os

import streamlit as st
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
try:
    icono = Image.open(os.path.join(BASE, "Recursos", "img", "favicon.png"))
except Exception:
    icono = "🛡️"
st.set_page_config(page_title="BioSeñal", page_icon=icono, layout="wide", initial_sidebar_state="expanded")

import datos                                                  # noqa: E402
import inicio_administrador                                   # noqa: E402
import inicio_estudiante                                      # noqa: E402
import inicio_supervisor                                      # noqa: E402
import pantalla_acceso                                        # noqa: E402
from interfaz import aplicar_estilo                           # noqa: E402

import streamlit.components.v1 as components               # noqa: E402
components.html("""<script>
const d = window.parent.document;
d.documentElement.setAttribute('translate', 'no'); d.documentElement.lang = 'es';
if (!d.querySelector('meta[name=google]')) { const m = d.createElement('meta'); m.name = 'google'; m.content = 'notranslate'; d.head.appendChild(m); }
d.body.classList.add('notranslate');
</script>""", height=0)

st.session_state.setdefault("tema", "claro")
aplicar_estilo()

usuario = st.session_state.get("usuario")
if usuario:                                  # refresca datos (nombre/cédula pueden haberse corregido)
    _f = getattr(datos, "buscar_usuario", lambda i: None)(usuario["id"])
    if _f:
        usuario = st.session_state["usuario"] = {k: _f[k] for k in ("id", "nombre", "rol")}
if not usuario:
    pantalla_acceso.mostrar()
else:
    rol = st.session_state.get("portal", "Administrador") if usuario["rol"] == "Administrador" else usuario["rol"]
    {"Estudiante": inicio_estudiante, "Supervisor": inicio_supervisor, "Administrador": inicio_administrador}[rol].mostrar(usuario)
