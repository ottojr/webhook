from .database import db
import logging

logger = logging.getLogger(__name__)

async def validate_multi_enterprise_auth(request: Request):
    """Valida autenticação para múltiplas empresas"""
    client_ip = request.client.host
    api_key = request.headers.get("X-API-Key")
    
    if not api_key:
        raise HTTPException(status_code=401, detail="API Key necessária")
    
    with db.get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT e.id, e.nome, ec.ips_permitidos
                FROM empresa_credenciais ec
                JOIN empresas e ON ec.empresa_id = e.id
                WHERE ec.api_key = :api_key 
                AND ec.ativo = 'S'
                AND e.ativo = 'S'
            """, {'api_key': api_key})
            
            result = cursor.fetchone()
            
            if not result:
                logger.warning(f"Tentativa de acesso com API Key inválida: {api_key}")
                raise HTTPException(status_code=401, detail="Credencial inválida")
            
            empresa_id, empresa_nome, ips_permitidos = result
            
            # Verifica IP se configurado
            if ips_permitidos:
                allowed_ips = json.loads(ips_permitidos)
                if client_ip not in allowed_ips:
                    logger.warning(f"IP não autorizado: {client_ip} para empresa {empresa_nome}")
                    raise HTTPException(status_code=403, detail="IP não autorizado")
            
            # Adiciona empresa ao request state
            request.state.empresa_id = empresa_id
            request.state.empresa_nome = empresa_nome
            
            logger.info(f"Acesso autorizado - Empresa: {empresa_nome}, IP: {client_ip}")