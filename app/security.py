from fastapi import HTTPException, status, Request, Depends
import logging
from .config import settings
import json
from .database import db

logger = logging.getLogger(__name__)

class MultiTenantAuth:
    async def validate_enterprise_request(self, request: Request) -> dict:
        """
        Valida requisição APENAS via API Key (Multi-Tenant)
        """
        client_ip = request.client.host
        
        # ✅ APENAS API Key é aceita
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            logger.warning(f"Tentativa de acesso sem API Key - IP: {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API Key necessária (X-API-Key header)"
            )
        
        # Valida API Key
        empresa_data = await self._validate_api_key(api_key, client_ip)
        if not empresa_data:
            logger.warning(f"API Key inválida ou empresa inativa - IP: {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API Key inválida ou empresa inativa"
            )
        
        logger.info(f"Acesso autorizado - Empresa: {empresa_data['empresa_nome']}, IP: {client_ip}")
        return empresa_data
    
    async def _validate_api_key(self, api_key: str, client_ip: str) -> dict:
        """Valida API Key específica da empresa"""
        try:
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
                        return None
                    
                    empresa_id, empresa_nome, ips_permitidos = result
                    
                    # Verifica IP se configurado
                    if ips_permitidos:
                        try:
                            allowed_ips = json.loads(ips_permitidos)
                            if allowed_ips and client_ip not in allowed_ips:
                                logger.warning(f"IP não autorizado: {client_ip} para empresa {empresa_nome}")
                                return None
                        except json.JSONDecodeError:
                            logger.warning(f"IPs permitidos com formato inválido para empresa {empresa_nome}")
                    
                    return {
                        "empresa_id": empresa_id,
                        "empresa_nome": empresa_nome,
                        "api_key": api_key
                    }
                    
        except Exception as e:
            logger.error(f"Erro na validação da API Key: {e}")
            return None

# Instância global
multi_auth = MultiTenantAuth()

# Função de dependência
async def get_empresa_atual(request: Request):
    """Dependency para obter empresa atual"""
    return await multi_auth.validate_enterprise_request(request)