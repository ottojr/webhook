import json
import logging
from typing import Dict, Any
import hashlib
from datetime import datetime
import pytz
from .config import settings

logger = logging.getLogger(__name__)

def sanitize_json_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitiza dados do JSON para prevenir injection"""
    sanitized = {}
    
    for key, value in data.items():
        if isinstance(value, str):
            # Remove caracteres potencialmente perigosos
            sanitized[key] = value.replace('\x00', '').strip()
        elif isinstance(value, dict):
            sanitized[key] = sanitize_json_data(value)
        elif isinstance(value, list):
            sanitized[key] = [sanitize_json_data(item) if isinstance(item, dict) else item for item in value]
        else:
            sanitized[key] = value
    
    return sanitized

def generate_request_hash(request_data: Dict[str, Any], client_ip: str) -> str:
    """Gera hash para verificação de duplicatas"""
    data_str = json.dumps(request_data, sort_keys=True) + client_ip
    return hashlib.sha256(data_str.encode()).hexdigest()

def get_fortaleza_time() -> datetime:
    """Retorna datetime atual no timezone America/Fortaleza"""
    return datetime.now(settings.timezone)

def format_to_fortaleza_time(dt: datetime) -> datetime:
    """Converte datetime para timezone America/Fortaleza"""
    if dt.tzinfo is None:
        # Assume que é UTC se não tiver timezone
        dt = pytz.utc.localize(dt)
    return dt.astimezone(settings.timezone)

def validate_container_timezone():
    """Valida se o timezone do container está correto"""
    current_tz = datetime.now().astimezone().tzinfo
    expected_tz = pytz.timezone('America/Fortaleza')
    
    if str(current_tz) != 'America/Fortaleza':
        logger.warning(f"Timezone incorreto! Esperado: America/Fortaleza, Encontrado: {current_tz}")
        return False
    
    logger.info("✅ Timezone configurado corretamente: America/Fortaleza")
    return True

def setup_logging():
    """Configura sistema de logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('webhook.log')
        ]
    )