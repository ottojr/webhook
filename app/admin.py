from fastapi import APIRouter, HTTPException, Depends
from .models import EmpresaCreate, CredencialEmpresa
from .database import db
import secrets
import json

router = APIRouter(prefix="/admin", tags=["Administrativo"])

@router.post("/empresas")
async def criar_empresa(empresa: EmpresaCreate):
    """Cria nova empresa e seus webhooks"""
    with db.get_connection() as connection:
        with connection.cursor() as cursor:
            # Insere empresa
            cursor.execute("""
                INSERT INTO empresas (nome, cnpj, email_contato, config_json)
                VALUES (:nome, :cnpj, :email, :config)
                RETURNING id INTO :empresa_id
            """, {
                'nome': empresa.nome,
                'cnpj': empresa.cnpj,
                'email': empresa.email_contato,
                'config': json.dumps(empresa.config_json or {}),
                'empresa_id': cursor.var(int)
            })
            
            empresa_id = cursor.var.getvalue()
            
            # Cria webhooks
            for webhook in empresa.webhooks:
                cursor.execute("""
                    INSERT INTO empresa_webhooks (empresa_id, nome_webhook, endpoint_path, schema_validacao)
                    VALUES (:empresa_id, :nome, :path, :schema)
                """, {
                    'empresa_id': empresa_id,
                    'nome': webhook.nome_webhook,
                    'path': f"/webhook/{empresa_id}/{webhook.nome_webhook}",
                    'schema': json.dumps(webhook.schema_validacao)
                })
            
            # Gera credencial
            api_key = f"{empresa.nome[:4].upper()}_{secrets.token_urlsafe(32)}"
            cursor.execute("""
                INSERT INTO empresa_credenciais (empresa_id, api_key)
                VALUES (:empresa_id, :api_key)
            """, {
                'empresa_id': empresa_id,
                'api_key': api_key
            })
            
            connection.commit()
            
            return {
                "empresa_id": empresa_id,
                "api_key": api_key,
                "webhooks": [
                    f"/webhook/{empresa_id}/{wh.nome_webhook}" 
                    for wh in empresa.webhooks
                ]
            }

@router.get("/empresas/{empresa_id}/webhooks")
async def listar_webhooks_empresa(empresa_id: int):
    """Lista webhooks de uma empresa"""
    with db.get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT nome_webhook, endpoint_path, ativo
                FROM empresa_webhooks
                WHERE empresa_id = :empresa_id
            """, {'empresa_id': empresa_id})
            
            return [
                {
                    "nome": row[0],
                    "endpoint": row[1],
                    "ativo": row[2] == 'S'
                }
                for row in cursor
            ]