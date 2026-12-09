"""
biometria.py
Módulos de reconocimiento de rostro y voz, y fusión de puntuaciones.

- Rostro: DeepFace (Facenet512) si está instalado; si no, modo de respaldo con
  OpenCV (Haar + histogramas LBP) para poder probar la aplicación.
- Voz: preénfasis, recorte de silencios y MFCC programados en NumPy
  (banco de filtros Mel + DCT). Si Resemblyzer está instalado se usa también.
- Fusión: puntuación_final = w1·rostro + w2·voz  (pesos y umbral en Datos/config.json)
"""
import io
import numpy as np
import cv2
import soundfile as sf
from scipy.fft import dct
from scipy.signal import resample_poly

SR = 16000


# ======================================================================= ROSTRO
def _deepface():
    try:
        from deepface import DeepFace
        return DeepFace
    except Exception:
        return None


import os
MODELOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Recursos", "modelos")
_SF = None


_URL = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
_MODELOS = {"face_detection_yunet_2023mar.onnx": "face_detection_yunet/",
            "face_recognition_sface_2021dec_int8.onnx": "face_recognition_sface/"}


def _unir_partes(ruta):
    """Si el modelo viene partido en trozos (.part1, .part2…), los une en un solo archivo."""
    partes = sorted(f for f in os.listdir(MODELOS) if f.startswith(os.path.basename(ruta) + ".part"))
    if not partes:
        return
    with open(ruta, "wb") as out:
        for p in partes:
            with open(os.path.join(MODELOS, p), "rb") as f:
                out.write(f.read())


def _descargar_modelos():
    """Prepara los modelos: une los trozos incluidos o, si faltan, los descarga una sola vez."""
    import urllib.request
    os.makedirs(MODELOS, exist_ok=True)
    for nombre, carpeta in _MODELOS.items():
        ruta = os.path.join(MODELOS, nombre)
        if not os.path.exists(ruta) or os.path.getsize(ruta) < 100_000:
            _unir_partes(ruta)
        if not os.path.exists(ruta) or os.path.getsize(ruta) < 100_000:
            print(f"[BioSeñal] Descargando modelo {nombre} (solo la primera vez)…")
            urllib.request.urlretrieve(_URL + carpeta + nombre, ruta)


SF_ERROR = ""


def _ruta_ascii(ruta):
    """OpenCV en Windows no abre archivos cuya ruta tiene tildes o ñ (p. ej. «BioSeñal», «Panamá»):
    en ese caso usa una copia del modelo en una carpeta de ruta ASCII."""
    try:
        ruta.encode("ascii")
        return ruta
    except UnicodeEncodeError:
        pass
    import shutil
    import tempfile
    unidad = os.path.splitdrive(os.path.abspath(ruta))[0] + os.sep
    for d in (tempfile.gettempdir(), os.path.join(unidad, "BioSenal_cache"), os.environ.get("PUBLIC", "")):
        try:
            if not d:
                continue
            d.encode("ascii")
            os.makedirs(d, exist_ok=True)
            dest = os.path.join(d, "biosenal_" + os.path.basename(ruta))
            if not os.path.exists(dest) or os.path.getsize(dest) != os.path.getsize(ruta):
                shutil.copyfile(ruta, dest)
            return dest
        except Exception:
            continue
    return ruta



def _sface():
    """Detector YuNet + reconocedor SFace de OpenCV (Recursos/modelos)."""
    global _SF, SF_ERROR
    if _SF is None:
        try:
            _descargar_modelos()
            det = cv2.FaceDetectorYN.create(_ruta_ascii(os.path.join(MODELOS, "face_detection_yunet_2023mar.onnx")), "", (320, 320), 0.7)
            rec = cv2.FaceRecognizerSF.create(_ruta_ascii(os.path.join(MODELOS, "face_recognition_sface_2021dec_int8.onnx")), "")
            _SF = (det, rec)
        except Exception as err:
            SF_ERROR = f"{type(err).__name__}: {err}"
            print("[BioSeñal] SFace no disponible:", SF_ERROR)
            return None                      # no se guarda el fallo: se reintenta en la próxima llamada
    return _SF


def _caras_yunet(img):
    det, _ = _sface()
    h, w = img.shape[:2]
    det.setInputSize((w, h))
    _, caras = det.detect(img)
    return caras


def modo_rostro():
    if _sface() is not None:
        return "sface"
    return "deepface" if _deepface() is not None else "opencv-lbp"


def recorte_rostro(img, lado=220):
    """Miniatura JPEG del rostro (para que el administrador pueda verificar quién es)."""
    h, w = img.shape[:2]
    x0, y0, x1, y1 = 0, 0, w, h
    try:
        if _sface() is not None:
            c = _caras_yunet(img)
            if c is not None and len(c):
                f = max(c, key=lambda r: r[2] * r[3])
                cx, cy, s = f[0] + f[2] / 2, f[1] + f[3] / 2, max(f[2], f[3]) * 0.85
                x0, y0, x1, y1 = int(cx - s), int(cy - s), int(cx + s), int(cy + s)
        else:
            caja = _detectar(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
            if caja is not None:
                x, y, ww, hh = caja; m = int(0.25 * max(ww, hh))
                x0, y0, x1, y1 = x - m, y - m, x + ww + m, y + hh + m
    except Exception:
        pass
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    rec = img[y0:y1, x0:x1] if x1 > x0 and y1 > y0 else img
    rec = cv2.resize(rec, (lado, int(lado * rec.shape[0] / rec.shape[1])))
    ok, buf = cv2.imencode(".jpg", rec, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buf.tobytes() if ok else b""


_HAAR = None
CV_ROTO = False


def _detectar(gray):
    """Detecta el rostro más grande. Si OpenCV está mal instalado (sin CascadeClassifier),
    usa el recuadro central de la imagen para no detener la aplicación."""
    global _HAAR, CV_ROTO
    if _HAAR is None and not CV_ROTO:
        try:
            _HAAR = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
            if _HAAR.empty():
                raise RuntimeError("cascada vacía")
        except Exception:
            CV_ROTO = True
            print("[BioSeñal] OpenCV sin CascadeClassifier: reinstala con  pip uninstall -y opencv-python opencv-python-headless opencv-contrib-python  y luego  pip install opencv-python")
    if CV_ROTO:
        h, w = gray.shape[:2]
        lado = int(min(h, w) * 0.7)
        return (w // 2 - lado // 2, h // 2 - lado // 2, lado, lado)
    caras = _HAAR.detectMultiScale(gray, 1.2, 5, minSize=(80, 80))
    if len(caras) == 0:
        return None
    return max(caras, key=lambda r: r[2] * r[3])


def _lbp_hist(rostro):
    g = cv2.resize(rostro, (96, 96))
    g = cv2.equalizeHist(g)
    c = g[1:-1, 1:-1]
    codigo = np.zeros_like(c, dtype=np.uint8)
    vec = [g[0:-2, 0:-2], g[0:-2, 1:-1], g[0:-2, 2:], g[1:-1, 2:], g[2:, 2:], g[2:, 1:-1], g[2:, 0:-2], g[1:-1, 0:-2]]
    for i, v in enumerate(vec):
        codigo |= ((v >= c).astype(np.uint8) << i)
    h, w = codigo.shape
    partes = []
    for i in range(4):
        for j in range(4):
            bloque = codigo[i * h // 4:(i + 1) * h // 4, j * w // 4:(j + 1) * w // 4]
            hist = np.bincount(bloque.ravel(), minlength=256).astype(float)
            partes.append(hist / (hist.sum() + 1e-9))
    return np.concatenate(partes) / 16.0


def decodificar_imagen(archivo):
    datos = archivo.getvalue() if hasattr(archivo, "getvalue") else archivo.read()
    img = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("No se pudo leer la imagen.")
    return img


def embedding_rostro(img_bgr):
    """Devuelve (vector, modo). Lanza ValueError si no hay rostro."""
    DF = _deepface() if _sface() is None else None
    if DF is not None:
        try:
            r = DF.represent(img_path=img_bgr, model_name="Facenet512", detector_backend="opencv",
                             enforce_detection=True, align=True)
            v = np.array(r[0]["embedding"], float)
            return v / (np.linalg.norm(v) + 1e-9), "deepface"
        except Exception as e:
            raise ValueError("No se detectó un rostro claro. Mejora la iluminación y mira a la cámara.") from e
    if _sface() is not None:
        caras = _caras_yunet(img_bgr)
        if caras is None or len(caras) == 0:
            raise ValueError("No se detectó un rostro claro. Mejora la iluminación y mira a la cámara.")
        cara = max(caras, key=lambda r: r[2] * r[3])
        f = _sface()[1].feature(_sface()[1].alignCrop(img_bgr, cara)).flatten().astype(float)
        return f / (np.linalg.norm(f) + 1e-9), "sface"
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    caja = _detectar(gray)
    if caja is None:
        raise ValueError("No se detectó un rostro claro. Mejora la iluminación y mira a la cámara.")
    x, y, w, h = caja
    return _lbp_hist(gray[y:y + h, x:x + w]), "opencv-lbp"


def similitud_rostro(a, b, modo):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if modo == "deepface":
        return float(np.clip(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9), 0, 1))
    if modo == "sface":      # coseno: 0.363 es el umbral recomendado de SFace para «misma persona»
        c = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
        return float(np.interp(c, [0.0, 0.363, 0.7, 1.0], [0.0, 0.75, 0.95, 1.0]))
    chi = 0.5 * np.sum((a - b) ** 2 / (a + b + 1e-9))        # distancia chi-cuadrado entre histogramas
    return float(np.exp(-8.0 * chi))                          # 1 = idéntico; calibrar con datos reales


def perfil_rostro(vectores, modo):
    """Perfil = vector medio + galería de todas las referencias (se compara con la más parecida)."""
    m = np.mean(vectores, axis=0)
    if modo in ("deepface", "sface"):
        m = m / (np.linalg.norm(m) + 1e-9)
    return dict(modo=modo, v=m.tolist(), gal=[np.asarray(v, float).tolist() for v in vectores], n=len(vectores))


def similitud_perfil_rostro(emb, perfil, modo):
    """Mayor similitud entre el vector medio y cada referencia de la galería."""
    mejor = similitud_rostro(emb, perfil["v"], modo)
    for g in perfil.get("gal", []):
        mejor = max(mejor, similitud_rostro(emb, g, modo))
    return mejor


def analizar_rostro(img):
    """Solo SFace: devuelve dict(emb, yaw, ancho, nitidez, brillo) o None si no hay rostro.
    yaw = desplazamiento de la nariz respecto al centro de los ojos (≈0 de frente; >0 = gira a su izquierda)."""
    if _sface() is None:
        return None
    caras = _caras_yunet(img)
    if caras is None or len(caras) == 0:
        return None
    c = max(caras, key=lambda r: r[2] * r[3])
    rec = _sface()[1]
    emb = rec.feature(rec.alignCrop(img, c)).flatten().astype(float)
    emb /= (np.linalg.norm(emb) + 1e-9)
    ojo_d, ojo_i, nariz = c[4:6], c[6:8], c[8:10]
    sep = max(abs(ojo_i[0] - ojo_d[0]), 1e-6)
    yaw = float((nariz[0] - (ojo_d[0] + ojo_i[0]) / 2) / sep)
    x, y, w, h = [int(max(v, 0)) for v in c[:4]]
    rostro = cv2.cvtColor(img[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY) if w > 5 and h > 5 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return dict(emb=emb, yaw=yaw, ancho=float(c[2]), nitidez=float(cv2.Laplacian(rostro, cv2.CV_64F).var()), brillo=float(rostro.mean()))


def evaluar_vivacidad(por_fase, min_giro=0.12):
    """por_fase = {'frente': [analisis...], 'izquierda': [...], 'derecha': [...]}.
    Comprueba que la persona gira la cabeza como se le pidió (un retrato o una foto fija no lo hace)
    y que es la misma persona en todos los cuadros. Devuelve (ok, mensaje, emb_frontal)."""
    frente = [a for a in por_fase.get("frente", []) if a]
    if not frente:
        return False, "No se detectó tu rostro de frente. Mejora la luz y mira a la cámara.", None
    ref = min(frente, key=lambda a: abs(a["yaw"]))
    emb_f = np.mean([a["emb"] for a in frente], axis=0)
    emb_f /= (np.linalg.norm(emb_f) + 1e-9)
    for fase, signo in (("izquierda", 1), ("derecha", -1)):
        if fase not in por_fase:
            continue
        cuadros = [a for a in por_fase[fase] if a]
        if not cuadros:
            return False, f"No se vio tu rostro al girar a la {fase}.", None
        mejor = max(cuadros, key=lambda a: a["yaw"] * signo)
        if mejor["yaw"] * signo < min_giro:
            return False, f"No se detectó el giro a la {fase}. Gira la cabeza un poco más, despacio.", None
        if float(np.dot(mejor["emb"], emb_f)) < 0.2:
            return False, "El rostro cambió durante la prueba. Inténtalo de nuevo.", None
    return True, "Prueba de vida superada.", emb_f


# ======================================================================= VOZ
def leer_audio(archivo):
    datos = archivo.getvalue() if hasattr(archivo, "getvalue") else archivo.read()
    x, sr = sf.read(io.BytesIO(datos), dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    x = x - float(np.mean(x))
    pico = float(np.max(np.abs(x))) if len(x) else 0.0
    if pico > 1e-4:
        x = (x / pico * 0.9).astype(np.float32)          # normaliza el nivel del micrófono
    if sr != SR:
        g = np.gcd(int(sr), SR)
        x = resample_poly(x, SR // g, int(sr) // g).astype(np.float32)
    return x, SR


def preprocesar(x, sr=SR, preenfasis=0.97):
    """Preénfasis y recorte de silencios por energía en tramas de 25 ms."""
    x = np.append(x[0], x[1:] - preenfasis * x[:-1])
    n = int(0.025 * sr)
    tramas = len(x) // n
    if tramas == 0:
        return x
    e = np.array([np.sum(x[i * n:(i + 1) * n] ** 2) for i in range(tramas)])
    activa = e > 0.1 * np.median(e[e > 0]) if np.any(e > 0) else np.ones(tramas, bool)
    activa &= e > 0.02 * e.max()
    y = np.concatenate([x[i * n:(i + 1) * n] for i in range(tramas) if activa[i]]) if activa.any() else x
    return y / (np.max(np.abs(y)) + 1e-9)


def banco_mel(n_mels, n_fft, sr):
    def hz2mel(f):
        return 2595 * np.log10(1 + f / 700)

    def mel2hz(m):
        return 700 * (10 ** (m / 2595) - 1)

    puntos = mel2hz(np.linspace(hz2mel(0), hz2mel(sr / 2), n_mels + 2))
    bins = np.floor((n_fft + 1) * puntos / sr).astype(int)
    fb = np.zeros((n_mels, n_fft // 2 + 1))
    for m in range(1, n_mels + 1):
        a, b, c = bins[m - 1], bins[m], bins[m + 1]
        for k in range(a, b):
            fb[m - 1, k] = (k - a) / max(b - a, 1)
        for k in range(b, c):
            fb[m - 1, k] = (c - k) / max(c - b, 1)
    return fb


def espectrograma(x, sr=SR, n_fft=512, hop=160, win=400):
    ventana = np.hamming(win)
    if len(x) < win:
        x = np.pad(x, (0, win - len(x)))
    n = 1 + (len(x) - win) // hop
    tramas = np.stack([x[i * hop:i * hop + win] * ventana for i in range(n)])
    return np.abs(np.fft.rfft(tramas, n_fft, axis=1)) ** 2          # (n, n_fft/2+1)


def mfcc(x, sr=SR, n_mfcc=13, n_mels=26, n_fft=512):
    P = espectrograma(x, sr, n_fft)
    mel = np.log(P @ banco_mel(n_mels, n_fft, sr).T + 1e-10)
    return dct(mel, type=2, axis=1, norm="ortho")[:, :n_mfcc]       # (tramas, n_mfcc)


def _resemblyzer():
    try:
        from resemblyzer import VoiceEncoder
        return VoiceEncoder()
    except Exception:
        return None


def modo_voz():
    try:
        import resemblyzer  # noqa: F401
        return "resemblyzer"
    except Exception:
        return "mfcc"


def validar_audio(x, sr=SR):
    if len(x) / sr < 1.2:
        raise ValueError("La grabación es muy corta (mínimo ~1.5 s).")
    if np.max(np.abs(x)) < 0.05:
        raise ValueError("Se escucha muy bajo o vacío. Acércate al micrófono.")


def embedding_voz(x, sr=SR):
    """Devuelve (vector, modo)."""
    validar_audio(x, sr)
    if modo_voz() == "resemblyzer":
        enc = _resemblyzer()
        if enc is not None:
            from resemblyzer import preprocess_wav
            v = enc.embed_utterance(preprocess_wav(x, source_sr=sr))
            return np.asarray(v, float), "resemblyzer"
    y = preprocesar(x, sr)
    m = mfcc(y, sr)[:, 1:]                                           # sin c0 (energía)
    return np.concatenate([m.mean(axis=0), m.std(axis=0)]), "mfcc"


def similitud_voz(a, b, modo):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if modo == "resemblyzer":
        return float(np.clip(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9), 0, 1))
    d = np.linalg.norm(a - b) / (np.linalg.norm(a) + np.linalg.norm(b) + 1e-9)
    return float(np.clip(1.0 - 2.0 * d, 0, 1))


def perfil_voz(vectores, modo):
    return dict(modo=modo, v=np.mean(vectores, axis=0).tolist())


# ======================================================================= FUSIÓN
def evaluar(emb_r, modo_r, emb_v, modo_v, usuarios, cfg):
    """Compara con todos los perfiles y devuelve el mejor candidato."""
    mejor = None
    for u in usuarios.values():
        sr = similitud_perfil_rostro(emb_r, u["rostro"], modo_r) if u["rostro"]["modo"] == modo_r else 0.0
        sv = similitud_voz(emb_v, u["voz"]["v"], modo_v) if u["voz"]["modo"] == modo_v else 0.0
        final = cfg["w_rostro"] * sr + cfg["w_voz"] * sv
        if mejor is None or final > mejor["final"]:
            mejor = dict(usuario=u, rostro=sr, voz=sv, final=final)
    if mejor is not None:
        mm = cfg.get("min_modal", 0.35)    # cada modalidad debe aportar un mínimo (evita entrar solo con la foto)
        mejor["acceso"] = mejor["final"] >= cfg["umbral"] and mejor["rostro"] >= mm and mejor["voz"] >= mm
    return mejor
