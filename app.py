"""
Página web de Soluciones Empresariales El Monarca.

En producción se ejecuta con Gunicorn (ver Dockerfile), nunca con el servidor
de desarrollo de Flask. Para probar en tu equipo:
    python app.py              -> http://127.0.0.1:5000
"""
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

from flask import Flask, redirect, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
# La página recibe las peticiones a través de un proxy (Caddy en el servidor de Google): así Flask sabe que va por HTTPS
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# Los archivos estáticos (CSS, imágenes) se guardan en caché del navegador 7 días.
# Si cambias una imagen o el CSS, sube el número de VERSION_ESTATICOS para forzar la recarga.
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 60 * 60 * 24 * 7
VERSION_ESTATICOS = "16"

# ==========================================
# DATOS DE LA EMPRESA (se repiten en toda la web)
# ==========================================
EMPRESA_INFO = {
    "nombre": "El Monarca Soluciones Empresariales",
    "ciudad": "Bogotá, Colombia",
    # Zona donde se hacen visitas en sitio (26 nov 2026: la web sí menciona la ubicación; las piezas de promoción no)
    "zona": "Bogotá y la Sabana",
    "zona_detalle": "Bogotá y la Sabana (Chía, Cota, Mosquera y Funza)",
    # Formulario de solicitud (Google Forms)
    "formulario": "https://forms.gle/pNUa2vyz7UVZYxSu7",
    # Cuando la herramienta digital esté publicada, pon aquí su dirección y aparecerá
    # el botón «Ingresar a la herramienta» en el menú. Vacío = no se muestra.
    "herramienta_url": os.getenv("HERRAMIENTA_URL", ""),
    # Contacto por WhatsApp: número con indicativo de país, solo dígitos (sin +, espacios ni guiones)
    "whatsapp": "573144347001",
    "whatsapp_visible": "+57 314 434 7001",
    # Mensaje que aparece escrito al abrir el chat (la persona lo puede cambiar antes de enviarlo)
    "whatsapp_mensaje": "Hola, quiero información sobre los servicios de El Monarca Soluciones Empresariales.",
}
# Video de la herramienta en YouTube (sección «La herramienta en acción» de Inicio).
# Pega aquí el enlace del video tal como lo copias de YouTube (https://youtu.be/… o https://www.youtube.com/watch?v=… o /shorts/…).
# Vacío = la sección muestra la pantalla de la herramienta sin el botón de reproducir.
VIDEO_HERRAMIENTA_YOUTUBE = "https://www.youtube.com/shorts/ja2Pq9I4wXU"
# Video de los controles nuevos (temperaturas, BPM y auditoría interna), sección «Lo que tu equipo registra» de La herramienta (9 dic 2026).
VIDEO_CONTROLES_YOUTUBE = "https://www.youtube.com/shorts/4DxYu3kpW-Y"


def id_youtube(enlace: str) -> str:
    """Saca el identificador de 11 caracteres de un enlace de YouTube; si no lo reconoce, devuelve vacío."""
    m = re.search(r"(?:youtu\.be/|v=|/shorts/|/embed/|/live/)([A-Za-z0-9_-]{11})", enlace or "")
    if m:
        return m.group(1)
    return enlace if re.fullmatch(r"[A-Za-z0-9_-]{11}", enlace or "") else ""


# Enlace oficial de WhatsApp «clic para chatear» (abre la app en el celular o WhatsApp Web en el computador)
EMPRESA_INFO["whatsapp_url"] = (f"https://wa.me/{EMPRESA_INFO['whatsapp']}?text="
                                + quote(EMPRESA_INFO["whatsapp_mensaje"]))


def logo_whatsapp() -> str:
    """
    Logo oficial de WhatsApp para el botón «Escríbenos». Se descarga de los recursos de marca de Meta
    (https://www.meta.com/brand/resources/whatsapp/whatsapp-brand/) y se guarda sin modificar como
    static/img/whatsapp.svg o static/img/whatsapp.png. Si no está, el botón muestra una burbuja de chat.
    """
    for nombre in ("whatsapp.svg", "whatsapp.png"):
        if (Path(__file__).resolve().parent / "static" / "img" / nombre).exists():
            return f"img/{nombre}"
    return ""

# Los cuatro programas que exige la Resolución 2674 de 2013 (imagen = nombre base en static/img)
PROGRAMAS = [
    {"nombre": "Limpieza y desinfección", "imagen": "limpieza", "evidencia": "Manual, cronograma anual y registro diario",
     "detalle": "Procedimientos por área, sustancias y diluciones, cronograma anual y registro diario."},
    {"nombre": "Control de plagas", "imagen": "plagas", "evidencia": "Proveedor con concepto sanitario e inspecciones",
     "detalle": "Metodos pasivos, métodos activos, proveedor certificado, inspecciones y cronograma."},
    {"nombre": "Gestión de residuos", "imagen": "residuos", "evidencia": "Separación en la fuente, ruta y gestores",
     "detalle": "Separación en la fuente por colores, acopio, ruta interna y gestores autorizados."},
    {"nombre": "Abastecimiento de agua potable", "imagen": "agua", "evidencia": "Registro de pH y cloro, limpieza del tanque",
     "detalle": "Control de pH y cloro, características del agua y limpieza del tanque."},
]

# Lo que hace la herramienta digital (sección «La herramienta en acción» de Inicio). imagen = static/img/tel-<imagen>-300/600.webp
FUNCIONES = [
    {"titulo": "Un toque por cada limpieza", "texto": "Queda la fecha, la hora y quién lo hizo.", "imagen": "ld-registro"},
    {"titulo": "Dilución exacta", "texto": "Escribes los litros de agua y te dice cuánto producto usar, según tu manual.", "imagen": "dilucion"},
    {"titulo": "Trampas por grupo", "texto": "Plano de control de plagas y revisión de trampas con capturas por tipo.", "imagen": "plagas-insp"},
    {"titulo": "Estado de mi plan", "texto": "Indicadores en verde, amarillo o rojo para saber qué te falta antes de la visita.", "imagen": "avance"},
]

# Controles que se llevan en la herramienta (1 dic 2026: nuevo estilo con íconos, Inicio y Servicios).
# icono = nombre del ícono en templates/_controles.html. «detalle» se despliega al tocar el ícono.
CONTROLES = [
    {"nombre": "Temperatura", "icono": "temperatura", "detalle": "Control de temperaturas de tus equipos, con fecha, hora y responsable."},
    {"nombre": "BPM", "icono": "bpm", "detalle": "Inspección de buenas prácticas de manufactura desde el celular."},
    {"nombre": "Limpieza", "icono": "limpieza", "detalle": "Un toque por cada limpieza y la dilución exacta según tu manual."},
    {"nombre": "Plagas", "icono": "plagas", "detalle": "Plano de control y revisión de trampas con capturas por tipo."},
    {"nombre": "Residuos", "icono": "residuos", "detalle": "Separación en la fuente, ruta interna y gestores autorizados."},
    {"nombre": "Agua", "icono": "agua", "detalle": "Registro de pH y cloro, y limpieza del tanque."},
]

# El Monarca Times (sección de Inicio con formato de periódico). La primera es la noticia principal.
# Solo hechos del servicio: no inventar cifras, testimonios ni noticias externas.
TIMES_EDICION = "Edición de diciembre de 2026"
NOTICIAS = [
    {"titulo": "Las planillas de papel se quedan sin trabajo en la cocina",
     "texto": "Temperaturas, inspección de BPM, limpieza y desinfección: ahora se registran desde el celular, con fecha, hora y responsable, y salen en PDF para la visita sanitaria."},
    {"titulo": "Curso de manipulación: sesiones virtuales todos los jueves",
     "texto": "Dos horarios el mismo día y certificado con las horas de cada persona."},
    {"titulo": "Mes a mes, sin permanencia",
     "texto": "La herramienta y el curso se pagan cada mes y puedes terminar cuando quieras."},
    {"titulo": "Paga con Bre-B",
     "texto": "Desde la app de tu banco o billetera, con nuestra llave o código QR."},
]

# Por qué El Monarca (sección de Inicio). Lo que nos diferencia de quien solo entrega el documento.
VENTAJAS = [
    {"titulo": "Acompañamiento en tu local",
     "texto": "Vamos a tu establecimiento a dejar el plan andando: entregamos la herramienta, capacitamos a tu equipo y dictamos la primera sesión del curso de manipulación."},
    {"titulo": "No te dejamos solo con un documento",
     "texto": "Un plan guardado en una carpeta no pasa la visita. Tu equipo lo lleva en la herramienta, con los registros de cada día."},
    {"titulo": "Tus registros en el celular",
     "texto": "Cada registro queda con fecha, hora y responsable, y sale en PDF listo para mostrarle al inspector."},
    {"titulo": "Capacitación cada mes, con certificado",
     "texto": "Si lo tomas, el curso de manipulación de alimentos tiene una sesión virtual al mes y certificado con las horas de cada persona."},
    {"titulo": "Mes a mes, sin permanencia",
     "texto": "La herramienta y el curso se pagan cada mes y puedes terminar cuando quieras. Te quedas porque te sirve."},
]

# Preguntas frecuentes (Inicio). Ojo: el precio no se publica; se presenta en la reunión.
# 27 nov 2026: modelo nuevo (pago único del plan con una visita + herramienta mensual + curso mensual opcional); se retira solo herramienta.
PREGUNTAS = [
    {"pregunta": "¿Qué es el plan de saneamiento básico?",
     "respuesta": "Es el conjunto de programas que la Resolución 2674 de 2013 exige a todo establecimiento de alimentos: limpieza y desinfección, control de plagas, manejo de residuos y abastecimiento de agua potable. Cada programa debe estar escrito, implementado y con registros que prueben que se cumple; eso es lo que revisa la autoridad sanitaria en la visita."},
    {"pregunta": "¿En qué se diferencia de comprar solo el documento?",
     "respuesta": "Un documento entregado por correo no te deja cumpliendo: lo que pide el inspector son los registros del día a día. Nosotros escribimos el plan con la información de tu negocio en la herramienta, vamos a tu establecimiento a entregarlo y capacitar a tu equipo, y los registros quedan en el celular."},
    {"pregunta": "¿Qué incluye y cómo se paga?",
     "respuesta": "El plan de saneamiento básico se paga una sola vez e incluye una visita a tu establecimiento. Después pagas cada mes la herramienta, para hasta cinco usuarios, y, si lo quieres, el curso de manipulación de alimentos. No hay permanencia: puedes terminar avisando con 30 días."},
    {"pregunta": "¿Y si necesito otra visita?",
     "respuesta": "La visita incluida es para dejar el plan funcionando. Si necesitas que volvamos a tu establecimiento, la visita adicional se paga aparte. Para cualquier falla de la herramienta tienes soporte virtual por WhatsApp y correo."},
    {"pregunta": "¿En qué zonas hacen visitas?",
     "respuesta": "Visitamos establecimientos en Bogotá y la Sabana (Chía, Cota, Mosquera y Funza)."},
    {"pregunta": "¿Cómo funciona el curso de manipulación de alimentos?",
     "respuesta": "La primera sesión es presencial, durante la visita del plan. Después, si tomas el curso, hay una sesión virtual en vivo de una hora cada mes. Cada persona presenta evaluación y recibe un certificado virtual con las horas que asistió, para sumar las 10 horas anuales que pide el artículo 12 de la Resolución 2674 de 2013."},
    {"pregunta": "¿Cuánto cuesta?",
     "respuesta": "Depende de cuántos usuarios y cuántas personas en el curso necesites. En una reunión te presentamos el valor y las condiciones. El diagnóstico del establecimiento se hace al iniciar el contrato."},
    {"pregunta": "¿Cómo puedo pagar?",
     "respuesta": "Por transferencia o con Bre-B, desde la app de tu banco o billetera, con nuestra llave o el código QR que te enviamos al firmar el contrato."},
]

# Planes: cada uno incluye todo lo del anterior. "disponible": False muestra «Próximamente» (23 nov 2026: solo se
# contrata el plan de saneamiento básico; calidad y ambiental se abren cuando estén en la herramienta).
PLANES = [
    {"clave": "saneamiento", "titulo": "Plan de saneamiento básico", "imagen": "saneamiento",
     "resumen": "Lo que exige la norma para obtener y mantener el concepto sanitario favorable. Lo escribimos contigo en la herramienta y vamos a tu establecimiento a dejarlo funcionando: entregamos la herramienta, capacitamos a tu equipo y dictamos la primera sesión del curso de manipulación. Después, tu equipo sigue con la herramienta mes a mes.",
     "disponible": True},
    {"clave": "calidad", "titulo": "Saneamiento + gestión de calidad", "imagen": "calidad",
     "resumen": "Suma estándares para tus productos y la medición de lo que piensan tus clientes.",
     "disponible": False},
    {"clave": "ambiental", "titulo": "Programa de saneamiento básico + Calidad + gestión ambiental", "imagen": "ambiental",
     "resumen": "Suma buenas prácticas ambientales y control de consumos de agua y energía.",
     "disponible": False},
]
COMPONENTES = [
    ("Programa de limpieza y desinfección", 1),
    ("Programa de control de plagas", 1),
    ("Programa de gestión de residuos", 1),
    ("Programa de abastecimiento de agua potable", 1),
    ("Curso de manipulación de alimentos (opcional, mes a mes)", 1),
    ("Fichas técnicas y estandarización de productos", 2),
    ("Encuesta e informe de satisfacción del cliente", 2),
    ("Indicadores de gestión y tablero de seguimiento", 2),
    ("Pesaje y disminución de residuos", 3),
    ("Control de consumo de agua y energía", 3),
    ("Buenas prácticas ambientales", 3),
]


# Profesionales del equipo (página Conócenos). Se editan en datos/profesionales.json:
# una entrada por profesional; agregar o quitar personas no requiere tocar el código.
# Fotos: static/img/profesionales/<slug>-320.webp y <slug>-640.webp (scripts/preparar_foto.py).
# Si un profesional aún no tiene foto se muestran sus iniciales.
BASE = Path(__file__).resolve().parent
CARPETA_FOTOS = BASE / "static" / "img" / "profesionales"


def cargar_profesionales() -> list[dict]:
    datos = json.loads((BASE / "datos" / "profesionales.json").read_text(encoding="utf-8"))
    lista = []
    for p in datos.get("profesionales", []):
        if not p.get("nombre") or not p.get("slug"):
            continue
        p["hay_foto"] = (CARPETA_FOTOS / f"{p['slug']}-320.webp").exists()
        partes = p["nombre"].split()
        p["iniciales"] = (partes[0][0] + (partes[1][0] if len(partes) > 1 else "")).upper()
        lista.append(p)
    return lista


# ==========================================
# SEGURIDAD: cabeceras HTTP en todas las respuestas
# ==========================================
POLITICA_CONTENIDO = "; ".join([
    "default-src 'self'",
    "img-src 'self' data:",
    # El video de la herramienta se carga desde YouTube en modo de privacidad mejorada, solo cuando la persona toca reproducir
    "frame-src https://www.youtube-nocookie.com",
    "style-src 'self' https://fonts.googleapis.com",
    "font-src https://fonts.gstatic.com",
    "script-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])


@app.after_request
def cabeceras_seguridad(respuesta):
    https = request.scheme == "https"
    respuesta.headers["Content-Security-Policy"] = POLITICA_CONTENIDO + ("; upgrade-insecure-requests" if https else "")
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    respuesta.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
    respuesta.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    # HSTS solo cuando la página llega por HTTPS (el proxy pone X-Forwarded-Proto)
    if https:
        respuesta.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    respuesta.headers.pop("Server", None)
    return respuesta


# ==========================================
# REDIRECCIÓN DESDE LA DIRECCIÓN ANTERIOR (Render)
# ==========================================
# La página se trasladó al servidor de Google. En Render se define la variable REDIRIGIR_A con la
# dirección nueva (ej. https://elmonarca.duckdns.org) y toda visita a la dirección vieja se envía
# a la misma página en la dirección nueva. En el servidor de Google esta variable NO se define.
REDIRIGIR_A = os.getenv("REDIRIGIR_A", "").strip().rstrip("/")


@app.before_request
def redirigir_direccion_anterior():
    if REDIRIGIR_A:
        destino = REDIRIGIR_A + request.path
        if request.query_string:
            destino += "?" + request.query_string.decode("utf-8", "ignore")
        return redirect(destino, code=301)
    return None


@app.context_processor
def datos_globales():
    return {"empresa": EMPRESA_INFO, "v": VERSION_ESTATICOS, "logo_whatsapp": logo_whatsapp()}


# ==========================================
# PÁGINAS
# ==========================================
def pagina_inicio(origen=""):
    return render_template("inicio.html", ventajas=VENTAJAS, controles=CONTROLES, origen=origen, pagina="inicio")


@app.route("/")
def inicio():
    return pagina_inicio()


@app.route("/brochure")
def brochure():
    """Destino del QR del brochure impreso (1 dic 2026). Muestra el Inicio con un saludo; las visitas a /brochure
    quedan en el registro del servidor (Caddy) y así se cuenta cuántas personas llegan desde el brochure."""
    return pagina_inicio(origen="brochure")


@app.route("/servicios")
def servicios():
    return render_template("servicios.html", planes=PLANES, componentes=COMPONENTES, preguntas=PREGUNTAS, pagina="servicios")


@app.route("/herramienta")
def herramienta():
    """La herramienta digital (1 dic 2026: pestaña nueva para que el Inicio sea corto)."""
    return render_template("herramienta.html", programas=PROGRAMAS, funciones=FUNCIONES, controles=CONTROLES,
                           video_id=id_youtube(VIDEO_HERRAMIENTA_YOUTUBE),
                           video_controles_id=id_youtube(VIDEO_CONTROLES_YOUTUBE), pagina="herramienta")


@app.route("/novedades")
def novedades():
    """El Monarca Times (1 dic 2026). Las noticias se editan en NOTICIAS."""
    return render_template("novedades.html", noticias=NOTICIAS, times_edicion=TIMES_EDICION, pagina="novedades")


@app.route("/conocenos")
def conocenos():
    return render_template("conocenos.html", profesionales=cargar_profesionales(), pagina="conocenos")


@app.route("/politica-de-datos")
def politica_datos():
    """Política de tratamiento de datos personales (Ley 1581 de 2012). La enlazan el formulario de Google y la herramienta."""
    return render_template("politica.html", pagina="politica")


@app.errorhandler(404)
def no_encontrada(_error):
    return render_template("404.html", pagina=""), 404


# ==========================================
# SOLO PARA PROBAR EN TU EQUIPO
# ==========================================
if __name__ == "__main__":
    # El modo depuración solo se activa si lo pides: FLASK_DEBUG=1 python app.py
    # Nunca lo actives en el servidor: expone una consola que permite ejecutar código.
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG") == "1")
