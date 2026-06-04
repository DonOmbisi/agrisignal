import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


@lru_cache
def get_settings():
    return {
        "weatherai_key": os.getenv("WEATHERAI_KEY", ""),
        "weatherai_base": "https://api.weather-ai.co",
        "open_meteo_base": os.getenv(
            "OPEN_METEO_BASE", "https://archive-api.open-meteo.com/v1/archive"
        ),
        "supabase_url": os.getenv("SUPABASE_URL", ""),
        "supabase_key": os.getenv("SUPABASE_KEY", ""),
        "redis_url": os.getenv("REDIS_URL", ""),
        "allowed_origins": [
            o.strip()
            for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
            if o.strip()
        ],
    }
