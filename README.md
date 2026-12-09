# BioSeñal — Control de acceso por rostro y voz

Proyecto final de IEC470 — Tratamiento Digital de la Señal (Universidad de Panamá).

## Instalación (Windows, VS Code)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
Usa Python 3.10 o 3.11. Para mayor precisión (opcional, pesado): `pip install deepface resemblyzer`.

## Archivos
| Archivo | Función |
|---|---|
| `app.py` | Punto de entrada y enrutador por rol |
| `interfaz.py` | Tema claro/oscuro, componentes y barra lateral |
| `pantalla_acceso.py` | Control de Acceso, Registro, Consejos e Información |
| `inicio_estudiante.py` | Portal del Estudiante |
| `inicio_supervisor.py` | Portal del Supervisor |
| `inicio_administrador.py` | Panel de Administrador |
| `biometria.py` | Rostro, voz (MFCC en NumPy) y fusión |
| `datos.py` | Almacenamiento JSON en `Datos/` |

## Cómo funciona
1. **Registrarse:** el primer usuario queda como Administrador; después se elige Estudiante o Supervisor (el admin puede cambiarlo).
2. **Verificación:** foto + frase con el número aleatorio mostrado → puntuaciones de rostro y voz → `final = w1·rostro + w2·voz` → acceso si `final ≥ umbral`. El rol del usuario decide qué portal se abre.
3. **Configuración** (admin): pesos y umbral en *Configuración del Sistema*.

## Notas importantes
- **Modo de rostro:** sin DeepFace se usa un respaldo (OpenCV + LBP) solo para pruebas; calibra el umbral con tus datos reales o instala DeepFace.
- **Antisuplantación:** el número aleatorio se muestra, pero no se verifica por reconocimiento de habla.
- **Modo demostración:** en `pantalla_acceso.py` pon `DEMO = False` para quitar los accesos directos.
- **Privacidad:** solo se guardan vectores en `Datos/`; no fotos ni audios.
- `Recursos/img/login_claro.jpg` y `login_oscuro.jpg` son el fondo del login (tus mockups); los botones son zonas invisibles encima. Si cambias la imagen, ajusta las coordenadas `REF` en `pantalla_acceso.py`.
- La cámara y el micrófono solo se activan al pulsar «Iniciar Verificación» (ventana de verificación).
- Las secciones marcadas "en construcción" ya tienen navegación y estilo, falta su contenido.
