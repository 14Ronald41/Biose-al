"""
interfaz.py
Estilo (tema claro/oscuro), componentes visuales y barra lateral compartidos
por todas las pantallas de BioSeñal.
"""
import base64
import html
import os

import streamlit as st

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "Recursos", "img")

PALETAS = {
    "claro": dict(bg="#EEF6FD", card="rgba(255,255,255,.78)", card2="#FFFFFF", texto="#0B1F4B", suave="#4A6385",
                  acento="#0E8FA8", acento2="#6C4DE0", borde="#BFD9EE", tabla="#E6F1FA", side="rgba(255,255,255,.72)",
                  head1="#0A3D6B", head2="#17A9C4", fondo="fondo_claro.jpg", logo="logo_claro.png", adn="adn_claro.jpg", mezcla="multiply",
                  ok="#0F9D6B", okbg="#D7F5E8", warn="#B5651D", warnbg="#FDE9CF", info="#1D5FB8", infobg="#DCEBFF",
                  neutro="#555", neutrobg="#E8E8E8", morado="#5B3FC4", moradobg="#E6DEFF"),
    "oscuro": dict(bg="#050B1E", card="rgba(10,26,58,.72)", card2="#0C1E42", texto="#E8F1FF", suave="#9DB6DA",
                   acento="#19D3E8", acento2="#8B5CF6", borde="#1B4B8A", tabla="#0A1F44", side="rgba(5,14,36,.85)",
                   head1="#06305E", head2="#0E8FB0", fondo="fondo_oscuro.jpg", logo="logo_oscuro.png", adn="adn_oscuro.jpg", mezcla="screen",
                   ok="#34D399", okbg="#0C3B2E", warn="#FBBF24", warnbg="#3F2F0A", info="#7DB8FF", infobg="#0F2E5E",
                   neutro="#C5CFDD", neutrobg="#27324A", morado="#C4B5FD", moradobg="#2B1B66"),
}


@st.cache_data(show_spinner=False)
def b64(nombre):
    try:
        with open(os.path.join(IMG, nombre), "rb") as f:
            return base64.b64encode(f.read()).decode()
    except OSError:
        return ""


def uri(nombre):
    ext = "png" if nombre.endswith(".png") else "jpeg"
    return f"data:image/{ext};base64,{b64(nombre)}"


def tema():
    return st.session_state.get("tema", "claro")


def paleta():
    return PALETAS[tema()]


def _cambiar_tema():
    st.session_state["tema"] = "oscuro" if st.session_state.get("tg_tema") else "claro"


def aplicar_estilo():
    p = paleta()
    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Italianno&family=EB+Garamond:ital,wght@0,400;0,600;1,400&display=swap');
:root {{ --bg:{p['bg']}; --card:{p['card']}; --card2:{p['card2']}; --txt:{p['texto']}; --suave:{p['suave']};
  --ac:{p['acento']}; --ac2:{p['acento2']}; --bor:{p['borde']}; --tab:{p['tabla']}; --h1:{p['head1']}; --h2:{p['head2']}; }}
html, body, [data-testid="stAppViewContainer"], .stApp {{ font-family:'EB Garamond','Times New Roman',serif; color:var(--txt); }}
.stApp {{ background: var(--bg) url({uri(p['fondo'])}) center/cover fixed; }}
[data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"], [data-testid="stDecoration"], footer, #MainMenu {{ display:none !important; }}
[data-testid="stHeader"] {{ background:transparent !important; height:0 !important; min-height:0 !important; }}
[data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] {{ display:flex !important; position:fixed !important; top:14px; left:14px; z-index:1200;
  background:var(--card2) !important; border:1px solid var(--bor); border-radius:999px; padding:.25rem .4rem; box-shadow:0 0 14px rgba(25,211,232,.35); }}
[data-testid="stSidebarCollapsedControl"] *, [data-testid="stExpandSidebarButton"] * {{ color:var(--txt) !important; fill:var(--txt) !important; }}
.block-container {{ padding-top:1.6rem; padding-bottom:1rem; max-width:1500px; }}
p, li, label, span, div {{ color:var(--txt); }}
h1,h2,h3 {{ font-family:'EB Garamond',serif; color:var(--txt); }}
.titulo {{ font-family:'Italianno',cursive; font-size:3.1rem; line-height:1; margin:0; color:var(--txt); }}
.subtitulo {{ font-style:italic; font-size:1.05rem; color:var(--suave); margin:.1rem 0 .4rem 0; }}
/* popover (Limpiar historial, ver…) legible en ambos temas */
[data-testid="stPopover"] > button, [data-testid="stPopover"] button {{ background:var(--card2) !important; border:1px solid var(--bor) !important; color:var(--txt) !important; }}
[data-testid="stPopover"] button *, [data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label, [data-testid="stPopoverBody"] span {{ color:var(--txt) !important; }}
/* al abrir la ventana de verificación, el popover que la originó se oculta (si no, se queda encima) */
body:has([data-testid="stDialog"]) [data-baseweb="popover"]:has([data-testid="stPopoverBody"]), body:has([data-testid="stDialog"]) [data-testid="stPopoverBody"] {{ display:none !important; visibility:hidden !important; }}
[data-testid="stDialog"] {{ z-index:1000100 !important; }}
/* contenido del popover (Limpiar historial): botones, casillas y textos siempre legibles */
[data-testid="stPopoverBody"] button {{ background:var(--card2) !important; border:1px solid var(--ac) !important; opacity:1 !important; }}
[data-testid="stPopoverBody"] button:disabled {{ opacity:.8 !important; border-color:var(--bor) !important; }}
[data-testid="stPopoverBody"] button:disabled p, [data-testid="stPopoverBody"] button p {{ color:var(--txt) !important; opacity:1 !important; }}
[data-testid="stPopoverBody"] [data-testid="stCaptionContainer"], [data-testid="stPopoverBody"] [data-testid="stCaptionContainer"] *, [data-testid="stPopoverBody"] [data-testid="stCheckbox"] * {{ color:var(--txt) !important; opacity:1 !important; }}
[data-testid="stPopoverBody"] [data-baseweb="checkbox"] > span:first-child {{ border-color:var(--ac) !important; background:transparent !important; }}
[data-testid="stElementToolbar"], [data-testid="StyledFullScreenButton"], button[title="View fullscreen"] {{ display:none !important; }}
/* alertas y cargador legibles en ambos temas */
[data-testid="stAlert"], [data-testid="stAlert"] * {{ color:#0b1b33 !important; }}
[data-testid="stFileUploaderDropzone"] button, [data-testid="stFileUploaderDropzone"] button * {{ color:#0b1b33 !important; }}
[data-testid="stFileUploaderDropzone"] small, [data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzone"] div {{ color:var(--txt) !important; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * , [data-testid="stCaptionContainer"], [data-testid="stCheckbox"] * {{ color:var(--txt) !important; }}
/* barra lateral */
[data-testid="stSidebar"] {{ background:{p['side']}; backdrop-filter:blur(8px); border-right:1px solid var(--bor); }}
[data-testid="stSidebar"] .stButton>button {{ justify-content:flex-start; border-radius:999px; border:1px solid var(--bor);
  background:var(--card2); color:var(--txt); font-size:1.05rem; padding:.45rem 1rem; box-shadow:0 2px 8px rgba(30,100,170,.10); }}
[data-testid="stSidebar"] .stButton>button p {{ color:inherit; }}
[data-testid="stSidebar"] .stButton>button[kind="primary"] {{ background:linear-gradient(90deg,#0B86B0,#3CC8DC); color:#fff; border:1px solid #7FE3F2; box-shadow:0 0 14px rgba(40,190,220,.45); }}
[data-testid="stSidebar"] .stButton>button[kind="primary"] p {{ color:#fff; }}
/* botones generales */
.stButton>button, .stDownloadButton>button, .stFormSubmitButton>button {{ border-radius:999px; border:1px solid var(--bor);
  background:var(--card2); color:var(--txt); font-family:'EB Garamond',serif; font-size:1.05rem; }}
.stButton>button:hover {{ border-color:var(--ac); color:var(--ac); }}
.stButton>button[kind="primary"], .stFormSubmitButton>button[kind="primary"] {{ background:linear-gradient(90deg,var(--h1),var(--h2)); color:#fff; border:1px solid var(--ac); }}
.stButton>button[kind="primary"] p, .stFormSubmitButton>button[kind="primary"] p {{ color:#fff; }}
/* paneles */
[data-testid="stVerticalBlockBorderWrapper"]:has(.ph) {{ background:var(--card); border:1px solid var(--bor); border-radius:18px;
  box-shadow:0 6px 24px rgba(20,80,150,.12); backdrop-filter:blur(6px); overflow:hidden; }}
.ph {{ margin:-1rem -1rem .7rem -1rem; padding:.5rem 1.1rem; background:linear-gradient(90deg,var(--h1),var(--h2));
  display:flex; align-items:center; justify-content:space-between; }}
.ph span, .ph b, .ph i {{ color:#fff !important; font-family:'Italianno',cursive; font-size:1.9rem; line-height:1.2; }}
[class*="st-key-ph_"] {{ position:relative; }}
[class*="st-key-ver_"] {{ position:absolute !important; top:-.7rem; right:-.6rem; width:auto !important; z-index:5; }}
[class*="st-key-ver_"] button {{ background:transparent !important; border:none !important; box-shadow:none !important; padding:.35rem .8rem !important; }}
[class*="st-key-ver_"] button, [class*="st-key-ver_"] button * {{ color:#D6F3FF !important; font-size:1.02rem !important; }}
[class*="st-key-ver_"] button:hover * {{ text-decoration:underline; color:#fff !important; }}
.ph small {{ color:#D6F3FF !important; font-size:.95rem; }}
/* banner */
.banner {{ border-radius:18px; padding:1.6rem 2rem; background:url({uri('banner.jpg')}) right center/cover;
  display:flex; align-items:center; gap:1.5rem; min-height:128px; background-position:right center; box-shadow:0 6px 24px rgba(10,60,120,.25); margin-bottom:.8rem; }}
.banner .ic {{ font-size:3rem; border-right:1px solid rgba(255,255,255,.5); padding-right:1.4rem; color:#fff; }}
.banner .t {{ font-family:'Italianno',cursive; font-size:3.2rem; color:#fff; line-height:1; text-shadow:0 2px 10px rgba(0,0,0,.6); }}
.banner .s {{ font-style:italic; font-size:1.15rem; color:#E8F6FF; }}
/* estadísticas */
.stat {{ background:var(--card); border:1px solid var(--bor); border-radius:16px; padding:.8rem 1rem; display:flex; gap:.9rem; align-items:center;
  box-shadow:0 4px 16px rgba(20,80,150,.10); }}
.stat .i {{ font-size:2.1rem; }} .stat .v {{ font-size:2.3rem; line-height:1; font-weight:600; }} .stat .l {{ color:var(--suave); font-size:1rem; }}
/* tabla */
table.t {{ width:100%; border-collapse:collapse; font-size:1rem; }}
table.t th {{ background:var(--tab); text-align:left; padding:.35rem .6rem; font-weight:600; }}
table.t td {{ padding:.38rem .6rem; border-bottom:1px solid var(--bor); }}
.chip {{ padding:.12rem .7rem; border-radius:999px; font-size:.92rem; display:inline-block; }}
.c-ok {{ background:{p['okbg']}; color:{p['ok']}; }} .c-warn {{ background:{p['warnbg']}; color:{p['warn']}; }}
.c-info {{ background:{p['infobg']}; color:{p['info']}; }} .c-neu {{ background:{p['neutrobg']}; color:{p['neutro']}; }}
.c-mor {{ background:{p['moradobg']}; color:{p['morado']}; }}
.pie {{ text-align:center; font-style:italic; color:var(--suave); margin-top:.6rem; }}
.pie b {{ font-family:'Italianno',cursive; font-size:1.7rem; font-style:normal; color:var(--txt); }}
.pill {{ background:var(--card); border:1px solid var(--bor); border-radius:999px; padding:.35rem 1rem; display:flex; align-items:center; gap:.7rem; }}
.libro img {{ width:100%; border-radius:12px 12px 0 0; display:block; }}
.libro {{ background:var(--card2); border:1px solid var(--bor); border-radius:14px; overflow:hidden; margin-bottom:.4rem; }}
.libro .c {{ padding:.5rem .7rem; }} .libro .c b {{ font-size:1.05rem; }} .libro .c small {{ color:var(--suave); display:block; }}
input, textarea {{ color:var(--txt) !important; }}
div:has(> input), [data-testid="stSelectbox"] div:has(> div > input), [data-testid="stTextArea"] textarea {{ background-color:var(--card2) !important; color:var(--txt) !important; border-color:var(--bor) !important; }}
[data-testid="stSelectbox"] *, [data-testid="stTextInput"] input, [data-testid="stRadio"] p {{ color:var(--txt) !important; }}
[data-testid="stSelectbox"] svg {{ fill:var(--txt) !important; }}
[role="listbox"], [role="listbox"] li, [role="option"], ul[data-testid="stSelectboxVirtualDropdown"] {{ background:var(--card2) !important; color:var(--txt) !important; }}
[data-testid="stDialog"] {{ align-items:center !important; justify-content:center !important; }}
[data-testid="stDialog"] > div {{ margin:auto !important; max-width:780px !important; width:94vw !important; max-height:96vh; overflow-y:auto; }}
[data-testid="stDialog"] > div {{ background:{'linear-gradient(160deg,#061023 0%,#0a2147 55%,#1b1050 100%)' if tema() == 'oscuro' else 'linear-gradient(160deg,#E6F5FF 0%,#F3F7FF 50%,#EFE8FF 100%)'} !important;
  border:1.5px solid #19D3E8; border-radius:22px; box-shadow:0 0 44px rgba(25,211,232,.35), 0 0 80px rgba(139,92,246,.25); }}
[data-testid="stDialog"] h2 {{ font-family:'Italianno',cursive !important; font-size:2.4rem !important; font-weight:400 !important; line-height:1.1; padding-bottom:0 !important; margin-bottom:0 !important; color:var(--txt) !important;
  background:linear-gradient(90deg,{'#5FEAF7,#B79BFF' if tema() == 'oscuro' else '#0A7C99,#6D3FD8'}); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }}
[data-testid="stDialog"] p, [data-testid="stDialog"] label, [data-testid="stDialog"] span, [data-testid="stDialog"] b {{ color:var(--txt); }}
[data-testid="stDialog"] button[aria-label="Close"] svg, [data-testid="stDialog"] [data-testid="stBaseButton-headerNoPadding"] svg {{ color:var(--txt) !important; }}
[data-testid="stDialog"] .stButton>button[kind="primary"] p {{ color:#fff; }}
[data-testid="stDialog"] .stButton>button[kind="primary"] {{ background:linear-gradient(90deg,#0E8FB0,#19D3E8 50%,#8B5CF6); border:none; border-radius:999px; padding:.6rem 1rem; font-size:1.2rem; box-shadow:0 0 22px rgba(25,211,232,.55); }}
.dlg-sub {{ font-style:italic; font-size:1.05rem; color:var(--suave); margin:-.6rem 0 .4rem 0; }}
.st-key-dlg_cara {{ background:linear-gradient(145deg,rgba(25,211,232,{'.22' if tema() == 'oscuro' else '.18'}),rgba(14,143,176,.05)); border:1.5px solid #19D3E8; border-radius:18px; padding:.9rem 1rem;
  box-shadow:0 0 24px rgba(25,211,232,.35), inset 0 0 28px rgba(25,211,232,.12); }}
.st-key-dlg_voz {{ background:linear-gradient(145deg,rgba(139,92,246,{'.30' if tema() == 'oscuro' else '.18'}),rgba(236,72,153,.07)); border:1.5px solid #8B5CF6; border-radius:18px; padding:.9rem 1rem;
  box-shadow:0 0 24px rgba(139,92,246,.45), inset 0 0 28px rgba(139,92,246,.14); }}
.dlg-h {{ font-family:'Italianno',cursive; font-size:2.1rem; line-height:1.35; padding-bottom:.3rem; color:var(--txt); }}
.st-key-dlg_cara .dlg-h {{ color:{'#5FEAF7' if tema() == 'oscuro' else '#0A7C99'}; }}
.st-key-dlg_voz .dlg-h {{ color:{'#C4B0FF' if tema() == 'oscuro' else '#6D3FD8'}; }}
.tuts {{ display:grid; grid-template-columns:1fr 1fr; gap:.8rem; margin:.4rem 0 .8rem 0; }}
.tut {{ display:flex; gap:.8rem; align-items:center; padding:.9rem 1rem; border-radius:16px; color:var(--txt);
  background:linear-gradient(145deg,rgba(25,211,232,.18),rgba(139,92,246,.16)); border:1.5px solid rgba(25,211,232,.7); box-shadow:0 0 18px rgba(25,211,232,.22); }}
.tut .ic {{ font-size:2.1rem; min-width:3.1rem; height:3.1rem; display:flex; align-items:center; justify-content:center; border-radius:50%; background:rgba(25,211,232,.2); }}
.tut small {{ color:var(--suave); font-size:.95rem; }}
.stps {{ display:flex; gap:.6rem; margin:.2rem 0 .6rem 0; }}
.stp {{ padding:.25rem .9rem; border-radius:999px; border:1px solid var(--bor); color:var(--suave); font-size:1rem; }}
.stp.on {{ background:linear-gradient(90deg,#0E8FB0,#19D3E8); color:#fff; border-color:#19D3E8; box-shadow:0 0 12px rgba(25,211,232,.6); }}
.stp.ok {{ background:rgba(53,208,127,.2); color:#35D07F; border-color:#35D07F; }}
[data-testid="stSidebarCollapseButton"] {{ opacity:1 !important; visibility:visible !important; }}
[data-testid="stSidebarCollapseButton"] button {{ background:var(--card2) !important; border:1px solid var(--bor) !important; border-radius:999px !important; padding:.25rem .4rem !important;
  box-shadow:0 0 14px rgba(25,211,232,.35); }}
[data-testid="stSidebarCollapseButton"] *, [data-testid="stSidebarCollapseButton"] svg {{ color:var(--txt) !important; fill:var(--txt) !important; opacity:1 !important; }}
.bloque {{ display:flex; gap:.8rem; align-items:center; flex-wrap:wrap; }}
.bloque img {{ width:64px; height:64px; object-fit:cover; border-radius:12px; border:2px solid var(--bor); }}
.bloque img.mal {{ border-color:#FF6B6B; }} .bloque img.bien {{ border-color:#35D07F; }}
@media (max-width:760px) {{ .tuts {{ grid-template-columns:1fr; }} }}
.reto {{ display:flex; gap:.5rem; align-items:center; margin:.2rem 0 .7rem 0; font-style:italic; }}
.reto .dg {{ display:inline-block; min-width:2.2rem; text-align:center; font-size:1.9rem; padding:.05rem .4rem; border-radius:12px;
  background:linear-gradient(145deg,rgba(25,211,232,.30),rgba(139,92,246,.30)); border:1.5px solid #8B5CF6; color:var(--txt) !important; text-shadow:0 0 10px rgba(25,211,232,.8); }}
[data-testid="stCameraInput"] button, [data-testid="stCameraInput"] button * {{ background:var(--card2) !important; color:var(--txt) !important; }}
[data-testid="stCameraInput"] > div {{ background:var(--card2) !important; }}
[data-testid="stDialog"] [data-testid="stCameraInput"] {{ border-radius:14px; overflow:hidden; }}
[data-testid="stElementContainer"]:has(style) {{ display:none !important; }}
[data-testid="stPopoverBody"], [data-testid="stExpander"] {{ background:var(--card2) !important; border-color:var(--bor) !important; }}
[data-testid="stExpander"] summary p {{ color:var(--txt); }}
[data-testid="stAudioInput"], [data-testid="stFileUploaderDropzone"] {{ background:var(--card2) !important; }}
[data-testid="stElementContainer"]:has(iframe[height="0"]) {{ position:absolute !important; height:0 !important; overflow:hidden; margin:0 !important; }}
/* audio: solo micrófono y tiempo (sin barra de reproducción) */
[data-testid="stAudioInput"] {{ background:transparent !important; }}
[data-testid="stAudioInput"] > div:last-child {{ width:fit-content !important; min-width:0 !important; border-radius:999px !important; background:var(--card2) !important;
  border:1px solid var(--bor); padding:.15rem 1rem !important; gap:.8rem !important; align-items:center; }}
[data-testid="stAudioInput"] > div:last-child > div:nth-child(3) {{ display:none !important; }}
[data-testid="stAudioInput"] [data-testid="stAudioInputActionButton"] svg {{ transform:scale(1.5); }}
[data-testid="stAudioInput"] svg {{ opacity:1 !important; {'filter:invert(1) brightness(1.4);' if tema() == 'oscuro' else ''} }}
[data-testid="stAudioInput"] [data-testid="stAudioInputWaveformTimeCode"] {{ color:var(--suave) !important; opacity:1 !important; }}
[data-testid="stAudioInput"] [data-testid="stAudioInputWaveformTimeCode"] {{ background:transparent !important; }}
/* cámara en miniventana fija */
.st-key-cam_fija {{ position:fixed; right:22px; bottom:22px; width:300px; z-index:1000; background:var(--card2); border:1px solid var(--bor);
  border-radius:16px; padding:.6rem; box-shadow:0 10px 34px rgba(0,0,0,.35); }}
.st-key-cam_fija [data-testid="stCameraInput"] {{ width:100%; }}
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{ color:var(--txt) !important; }}
[data-testid="stSidebar"] img {{ margin:auto; }}
</style>""", unsafe_allow_html=True)


# ============================================================== componentes
def e(t):
    return html.escape(str(t))


def encabezado(titulo, subtitulo, usuario=None):
    """Título de la página, datos del usuario y selector de tema."""
    c1, c2, c3 = st.columns([5, 2.6, .9], vertical_alignment="center")
    with c1:
        st.markdown(f"<div class='titulo'>{e(titulo)}</div><div class='subtitulo'>{e(subtitulo)}</div>", unsafe_allow_html=True)
    with c2:
        if usuario:
            st.markdown(f"<div class='pill'><span style='font-size:1.8rem'>👤</span><div><b>{e(usuario['nombre'])}</b><br>"
                        f"<small>ID: {e(usuario['id'])} · {e(usuario['rol'])}</small></div></div>", unsafe_allow_html=True)
    with c3:
        st.toggle("🌙", value=tema() == "oscuro", key="tg_tema", on_change=_cambiar_tema)


def banner(titulo, subtitulo, icono="🎓"):
    st.markdown(f"<div class='banner'><div class='ic'>{icono}</div><div><div class='t'>{e(titulo)}</div>"
                f"<div class='s'>{e(subtitulo)}</div></div></div>", unsafe_allow_html=True)


def panel(titulo, derecha="", destino=None, clave="seccion"):
    """Contenedor con encabezado degradado. Con `destino`, el texto de la derecha es un enlace
    que cambia a esa sección del portal."""
    import re
    c = st.container(border=True)
    if destino and derecha:
        slug = re.sub(r"\W+", "_", titulo.lower())
        with c.container(key=f"ph_{slug}"):
            st.markdown(f"<div class='ph'><span>{e(titulo)}</span></div>", unsafe_allow_html=True)
            st.button(derecha, key=f"ver_{slug}", on_click=destino if callable(destino) else (lambda: st.session_state.__setitem__(clave, destino)))
    else:
        c.markdown(f"<div class='ph'><span>{e(titulo)}</span><small>{derecha}</small></div>", unsafe_allow_html=True)
    return c


def estadisticas(items):
    cols = st.columns(len(items))
    for c, (ic, v, l) in zip(cols, items):
        c.markdown(f"<div class='stat'><div class='i'>{ic}</div><div><div class='v'>{e(v)}</div><div class='l'>{e(l)}</div></div></div>",
                   unsafe_allow_html=True)


ESTADO_CLASE = {"Completado": "c-ok", "Aprobado": "c-info", "Pendiente": "c-warn", "En progreso": "c-mor", "En revisión": "c-warn",
                "Revisado": "c-info", "Sin cambios": "c-neu", "Rechazado": "c-neu", "Fallido": "c-warn", "Acceso": "c-ok"}


def chip(texto):
    return f"<span class='chip {ESTADO_CLASE.get(texto, 'c-neu')}'>{e(texto)}</span>"


class H(str):
    """Cadena que ya es HTML seguro (no se escapa en tabla)."""


def tabla(columnas, filas, col_estado=None):
    """Tabla HTML. `filas` = lista de listas; col_estado = índice de la columna con chip."""
    h = "<table class='t'><tr>" + "".join(f"<th>{e(c)}</th>" for c in columnas) + "</tr>"
    for f in filas:
        h += "<tr>" + "".join(f"<td>{chip(v) if i == col_estado else (v if isinstance(v, H) else e(v))}</td>" for i, v in enumerate(f)) + "</tr>"
    if not filas:
        h += f"<tr><td colspan='{len(columnas)}' style='text-align:center;color:var(--suave)'><i>Sin registros todavía.</i></td></tr>"
    st.markdown(h + "</table>", unsafe_allow_html=True)


def tarjeta_libro(item):
    st.markdown(f"<div class='libro'><img src='{uri(item['img'])}'><div class='c'><b>{e(item['titulo'])}</b>"
                f"<small>{e(item['desc'][:70])}…</small><small>📄 {item['tipo']} · {item['mb']} MB</small></div></div>", unsafe_allow_html=True)


def pie(frase):
    st.markdown(f"<div class='pie'><b>BioSeñal</b> · {e(frase)}</div>", unsafe_allow_html=True)


# ============================================================== barra lateral
def barra_lateral(items, clave="seccion"):
    """items = [(nombre, icono_material)]; guarda la sección elegida en session_state."""
    p = paleta()
    if clave not in st.session_state:
        st.session_state[clave] = items[0][0]
    with st.sidebar:
        st.markdown(f"<div style='text-align:center'><img src='{uri(p['logo'])}' width='190'></div>", unsafe_allow_html=True)
        st.write("")
        for nombre, icono in items:
            st.button(nombre, key=f"nav_{nombre}", icon=f":material/{icono}:", use_container_width=True,
                      type="primary" if st.session_state[clave] == nombre else "secondary",
                      on_click=lambda n=nombre: st.session_state.__setitem__(clave, n))
        st.write("")
        if (st.session_state.get("usuario") or {}).get("rol") == "Administrador":
            st.markdown("<small style='color:var(--suave)'>Vista de administrador: ver como…</small>", unsafe_allow_html=True)
            st.session_state.setdefault("portal", "Administrador")
            st.selectbox("Portal", ["Administrador", "Supervisor", "Estudiante"], key="portal", label_visibility="collapsed",
                         on_change=lambda: st.session_state.pop(clave, None))
        st.button("Cerrar sesión", key="salir", icon=":material/logout:", use_container_width=True,
                  on_click=lambda: [st.session_state.pop(k, None) for k in ("usuario", clave, "portal")])
        st.markdown(f"<img src='{uri(p['adn'])}' style='width:100%;mix-blend-mode:{p['mezcla']};margin-top:.5rem;-webkit-mask-image:linear-gradient(to bottom,transparent,#000 30%);mask-image:linear-gradient(to bottom,transparent,#000 30%)'>", unsafe_allow_html=True)
    return st.session_state[clave]


def pantalla_acerca():
    st.markdown("<div class='titulo'>Acerca de BioSeñal</div>", unsafe_allow_html=True)
    with panel("BioSeñal"):
        st.markdown("""
**BioSeñal** es un sistema web de control de acceso por reconocimiento facial y de voz, desarrollado como proyecto final de
**IEC470 — Tratamiento Digital de la Señal** (Universidad de Panamá).

- **Rostro:** detección, alineación y similitud coseno entre embeddings.
- **Voz:** preénfasis, recorte de silencios, banco Mel y MFCC (NumPy).
- **Fusión:** `puntuación_final = w1·rostro + w2·voz`, con umbral ajustable.
- **Privacidad:** solo se almacenan vectores de características, no fotos ni audios.

Integrantes: Ronald Pineda · Juan Serrano — Profesora: Yanzely Ng.
""")


def en_construccion(nombre):
    with panel(nombre):
        st.info("Esta sección está en construcción. La estructura y la navegación ya están listas para completarla.")
