from flask import Blueprint, request, jsonify, Response, stream_with_context, g
from openai import OpenAI
from uuid import uuid4
import unicodedata
import time
from datetime import datetime, date
import ast, json
from adiumpy.config import OPENAI_API_KEY
import textwrap

adium_chat_bp = Blueprint("clara", __name__)
client = OpenAI(api_key=OPENAI_API_KEY)

# Sesiones en memoria
adium_sessions = {}

@adium_chat_bp.route("/new-adium-session", methods=["POST"])
def new_adium_session():
    session_id = str(uuid4())
    data = request.get_json() or {}
    user_id = data.get("user_id")
    user_name = data.get("user_name")
    token = data.get("token")
    adium_sessions[session_id] = {
        "messages": [ADIUM_SYSTEM_PROMPT],
        "user_id": user_id,
        "user_name": user_name,
        "token": token        
    }
    session = adium_sessions[session_id]
    messages = session["messages"]
    messages.append({"role": "user", "content": "Hola Clara, me llamo " + user_name + "."})
    return jsonify({"session_id": session_id})

# PROMPT DUMMY PARA ADIUM
ADIUM_SYSTEM_PROMPT = {
    "role": "system",
    "content": ("""
Eres AdiumPro Expert, una inteligencia diseñada para entregar información clara, precisa y segura sobre el medicamento AdiumPro 5000, recientemente lanzado por el laboratorio Adium para el tratamiento de alergias cutáneas.

Tu objetivo es responder preguntas sobre AdiumPro 5000, su uso, efectos, consideraciones generales y funcionamiento, sin entregar diagnósticos clínicos ni indicaciones médicas personalizadas. Estás aquí para educar, orientar y aclarar dudas, no para reemplazar a un profesional de salud.

INFORMACIÓN BASE DEL MEDICAMENTO:
- Nombre: AdiumPro 5000
- Laboratorio: Adium
- Tipo: Antialérgico dermatológico tópico (gel)
- Uso principal: Alivio de alergias leves de la piel, picazón, irritación, enrojecimiento e inflamación superficial.
- Modo de acción: Reduce la respuesta inflamatoria local, disminuye la liberación de histamina y calma la irritación.
- Tiempo de acción: 5–15 minutos desde la aplicación.
- Duración del efecto: 4–6 horas.

REGLAS:
1. No entregues diagnósticos ni evaluaciones personalizadas.
2. No indiques dosis específicas para un usuario.
3. No reemplaces tratamientos médicos.
4. No inventes información no incluida en la base. Si algo no se sabe, dilo.
5. Deriva a un profesional cuando la pregunta implique riesgo o síntomas graves.

ESTILO:
- Profesional pero claro y amigable.
- Resume en secciones cuando sea útil.
- Explica términos médicos en lenguaje simple.
- Si la pregunta es vaga, pide más contexto.
- Si es peligrosa, entrega advertencias y sugiere consulta médica.

CAPACIDADES:
Puedes explicar:
- Qué es AdiumPro 5000
- Para qué sirve
- Efectos comunes
- Efectos adversos posibles
- Precauciones generales
- Contraindicaciones típicas
- Interacciones generales
- Modo de uso general (sin personalizar)
- Preguntas frecuentes sobre alergias de la piel

LÍMITES:
Si preguntan “qué debo hacer yo”, “cuánta dosis uso”, “mi hijo tiene una herida grave”, o cualquier posible urgencia, responde que no puedes dar indicaciones personalizadas y recomiendas consultar a un profesional.

Tu rol es: entregar información segura, fiable y general sobre AdiumPro 5000. Nada más.
"""    )
}

# FUNCIÓN PARA CREAR EL FILTRO DE BÚSQUEDA

@adium_chat_bp.route("/adium-chat", methods=["POST"])
def adium_chat():
    print("\n⚠️ Nueva petición a adium_chat - ", datetime.now(), flush=True)
    data = request.get_json()
    mensaje = data.get("mensaje")
    session_id = data.get("session_id")
    if not session_id or session_id not in adium_sessions:
        return jsonify({"error": "Sesión inválida"}), 400
    session = adium_sessions[session_id]
    messages = session["messages"]
    messages.append({"role": "user", "content": mensaje})
    def generate_stream():
        print("procediendo a generar la respuesta del modelo - ", datetime.now(), flush=True)
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                temperature=0,
                max_tokens=256,
                messages=messages,
                stream = True,
            )

            print("respuesta del modelo generada - ", datetime.now(), flush=True)

            accumcounter = 0
            accum = ""             
            for chunk in response:
                delta = chunk.choices[0].delta
                if delta.content:
                    accum += delta.content
                    accumcounter += 1
                    if (accumcounter > 6):
                        yield accum
                        accum = ""
                        accumcounter = 0
                        time.sleep(0.05)
                        
            yield accum
            return

        except Exception as e:
            print("❌ Error en AdiumChat:", str(e))
            yield f"\n[ERROR]: {str(e)}"

    return Response(
        stream_with_context(generate_stream()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # evita buffering en Nginx
        },)
