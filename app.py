import openai
from flask import Flask
from dotenv import load_dotenv
from pathlib import Path
import pytz
from adiumpy.db_pool import get_db_connection, release_db_connection
from adiumpy.config import OPENAI_API_KEY
from adiumpy.user import user_bp
from adiumpy.adium_chat import adium_chat_bp
from adiumpy.auth import require_auth

env_path = Path(__file__).parent / "adium.env"
load_dotenv(dotenv_path=env_path)

openai.api_key = OPENAI_API_KEY

app = Flask(__name__)
app.register_blueprint(adium_chat_bp)
app.register_blueprint(user_bp)

@app.route("/")
def index():
    return "Adium POC BE Activo"

def init_db_users():
    conn = get_db_connection()
    if not conn:
        print("❌ No se pudo conectar a la BD para inicializar.")
        return
    try:
        with conn:
            with conn.cursor() as cur:

                # ENUMS primero, con IF NOT EXISTS usando DO $$
                cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT UNIQUE,
                    password_hash TEXT NOT NULL,

                    profile_picture TEXT,               -- URL a la imagen
                    bio TEXT,                           -- Descripción del usuario
                    birthdate DATE,                     -- Para calcular edad

                    verified_email BOOLEAN DEFAULT FALSE,
                    verified_phone BOOLEAN DEFAULT FALSE,
                    gov_id_verified BOOLEAN DEFAULT FALSE,  -- Verificación de identidad

                    is_host BOOLEAN DEFAULT FALSE,      -- Si tiene alojamientos publicados
                    user_type TEXT DEFAULT 'guest',     -- 'guest', 'host', 'admin', etc.
                    host_category TEXT DEFAULT 'Cippry', -- Categoría de anfitrión (ej: Local Experto, Eco-Friendly, etc.)
                            
                    rating FLOAT DEFAULT 0.0,           -- Promedio de reseñas
                    number_of_reviews INTEGER DEFAULT 0,

                    location TEXT,                      -- Ubicación base del usuario
                    language TEXT DEFAULT 'es',         -- Idioma preferido
                    preferred_currency TEXT DEFAULT 'CLP',

                    accepts_terms BOOLEAN DEFAULT FALSE,
                    email_notifications_enabled BOOLEAN DEFAULT TRUE,

                    referral_code TEXT,                 -- Código de referido si aplica

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP
                );
                                    
                """)

    except Exception as e:
        print(f"❌ Error al inicializar la base de datos de usuarios: {e}")
    finally:
        release_db_connection(conn)



if __name__ == '__main__':
    timezone = pytz.timezone('America/Santiago')  # Por si luego usas datetime con zona horaria
    init_db_users()
    print("✅ Base de datos de usuarios y propiedades inicializada.")
    app.run(host='0.0.0.0', port=5002)

