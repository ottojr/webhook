from fastapi import APIRouter, HTTPException, Depends
from .admin_service import admin_service
from .models_multi import EmpresaCreate, CredencialResponse, EmpresaResponse
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Administrativo"])

# Simples autenticação básica para admin (em produção usar JWT)
def verificar_auth_admin(admin_token: str = Depends(lambda: "")):
    # Em produção, implementar autenticação JWT para admin
    if not admin_token:
        raise HTTPException(status_code=401, detail="Token admin necessário")
    return True

@router.post("/empresas", response_model=CredencialResponse)
async def criar_empresa(
    empresa_data: EmpresaCreate,
    auth: bool = Depends(verificar_auth_admin)
):
    """
    Cria nova empresa com webhooks customizados
    """
    try:
        return await admin_service.criar_empresa(empresa_data)
    except Exception as e:
        logger.error(f"Erro no endpoint criar_empresa: {e}")
        raise HTTPException(status_code=500, detail="Erro interno ao criar empresa")

@router.get("/empresas", response_model=list[EmpresaResponse])
async def listar_empresas(auth: bool = Depends(verificar_auth_admin)):
    """
    Lista todas as empresas cadastradas
    """
    try:
        return await admin_service.listar_empresas()
    except Exception as e:
        logger.error(f"Erro ao listar empresas: {e}")
        raise HTTPException(status_code=500, detail="Erro interno ao listar empresas")

@router.get("/empresas/{empresa_id}/webhooks")
async def listar_webhooks_empresa(
    empresa_id: int,
    auth: bool = Depends(verificar_auth_admin)
):
    """
    Lista webhooks de uma empresa específica
    """
    try:
        with db.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT nome_webhook, endpoint_path, ativo, schema_validacao
                    FROM empresa_webhooks
                    WHERE empresa_id = :empresa_id
                    ORDER BY nome_webhook
                """, {'empresa_id': empresa_id})
                
                webhooks = []
                for nome, endpoint, ativo, schema in cursor:
                    webhooks.append({
                        "nome": nome,
                        "endpoint": endpoint,
                        "ativo": ativo == 'S',
                        "schema": json.loads(schema) if schema else None
                    })
                
                return webhooks
                
    except Exception as e:
        logger.error(f"Erro ao listar webhooks: {e}")
        raise HTTPException(status_code=500, detail="Erro interno")

@router.post("/empresas/{empresa_id}/reativar-credencial")
async def reativar_credencial(
    empresa_id: int,
    auth: bool = Depends(verificar_auth_admin)
):
    """
    Gera nova API Key para empresa (revoga a anterior)
    """
    try:
        with db.get_connection() as connection:
            with connection.cursor() as cursor:
                # Desativa credencial atual
                cursor.execute("""
                    UPDATE empresa_credenciais 
                    SET ativo = 'N' 
                    WHERE empresa_id = :empresa_id AND ativo = 'S'
                """, {'empresa_id': empresa_id})
                
                # Gera nova credencial
                cursor.execute("SELECT nome FROM empresas WHERE id = :empresa_id", 
                             {'empresa_id': empresa_id})
                nome_empresa = cursor.fetchone()[0]
                
                nova_api_key = admin_service._gerar_api_key(nome_empresa)
                
                cursor.execute("""
                    INSERT INTO empresa_credenciais (empresa_id, api_key)
                    VALUES (:empresa_id, :api_key)
                """, {
                    'empresa_id': empresa_id,
                    'api_key': nova_api_key
                })
                
                connection.commit()
                
                return {"nova_api_key": nova_api_key}
                
    except Exception as e:
        logger.error(f"Erro ao reativar credencial: {e}")
        raise HTTPException(status_code=500, detail="Erro interno")