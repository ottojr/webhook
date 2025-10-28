import json
import secrets
import logging
from .database import db
from .models_multi import EmpresaCreate, CredencialResponse

logger = logging.getLogger(__name__)

class AdminService:
    
    async def criar_empresa(self, empresa_data: EmpresaCreate) -> CredencialResponse:
        """Cria nova empresa com webhooks e credenciais"""
        try:
            with db.get_connection() as connection:
                with connection.cursor() as cursor:
                    # Insere empresa
                    cursor.execute("""
                        INSERT INTO empresas (nome, cnpj, email_contato, config_json)
                        VALUES (:nome, :cnpj, :email, :config)
                        RETURNING id INTO :empresa_id
                    """, {
                        'nome': empresa_data.empresa.nome,
                        'cnpj': empresa_data.empresa.cnpj,
                        'email': empresa_data.empresa.email_contato,
                        'config': json.dumps(empresa_data.empresa.config_json or {}),
                        'empresa_id': cursor.var(int)
                    })
                    
                    empresa_id = cursor.var.getvalue()
                    
                    # Cria webhooks
                    webhook_endpoints = []
                    for webhook in empresa_data.webhooks:
                        endpoint_path = f"/webhook/{empresa_id}/{webhook.nome_webhook}"
                        cursor.execute("""
                            INSERT INTO empresa_webhooks 
                            (empresa_id, nome_webhook, endpoint_path, schema_validacao)
                            VALUES (:empresa_id, :nome, :path, :schema)
                        """, {
                            'empresa_id': empresa_id,
                            'nome': webhook.nome_webhook,
                            'path': endpoint_path,
                            'schema': json.dumps(webhook.schema_validacao)
                        })
                        webhook_endpoints.append({
                            'nome': webhook.nome_webhook,
                            'endpoint': endpoint_path
                        })
                    
                    # Gera API Key
                    api_key = self._gerar_api_key(empresa_data.empresa.nome)
                    cursor.execute("""
                        INSERT INTO empresa_credenciais (empresa_id, api_key)
                        VALUES (:empresa_id, :api_key)
                    """, {
                        'empresa_id': empresa_id,
                        'api_key': api_key
                    })
                    
                    connection.commit()
                    
                    logger.info(f"Empresa criada: {empresa_data.empresa.nome} (ID: {empresa_id})")
                    
                    return CredencialResponse(
                        empresa_id=empresa_id,
                        api_key=api_key,
                        webhooks=webhook_endpoints
                    )
                    
        except Exception as e:
            logger.error(f"Erro ao criar empresa: {e}")
            raise
    
    def _gerar_api_key(self, nome_empresa: str) -> str:
        """Gera API Key única para empresa"""
        prefix = nome_empresa[:4].upper().replace(" ", "")
        key = secrets.token_urlsafe(32)
        return f"{prefix}_{key}"
    
    async def listar_empresas(self):
        """Lista todas as empresas"""
        with db.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT id, nome, cnpj, email_contato, ativo, data_cadastro
                    FROM empresas
                    ORDER BY nome
                """)
                
                return [
                    {
                        "id": row[0],
                        "nome": row[1],
                        "cnpj": row[2],
                        "email_contato": row[3],
                        "ativo": row[4] == 'S',
                        "data_cadastro": row[5]
                    }
                    for row in cursor
                ]

admin_service = AdminService()