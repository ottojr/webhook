from fastapi import APIRouter, Request, Depends, HTTPException, BackgroundTasks
from pydantic import ValidationError
import jsonschema
from .database import db
from .security import get_empresa_atual
import json
import logging
from typing import Dict, Set, Optional
import asyncio

logger = logging.getLogger(__name__)

class DynamicRouteManager:
    def __init__(self):
        self.router = APIRouter()
        self.registered_routes: Set[str] = set()
        self.webhook_cache: Dict[str, Dict] = {}
        self._initialized = False
    
    async def setup_dynamic_routes(self, app):
        """Configura todas as rotas dinâmicas no startup com segurança"""
        if self._initialized:
            logger.warning("Rotas dinâmicas já inicializadas")
            return
        
        logger.info("🔄 Iniciando configuração de rotas dinâmicas...")
        
        try:
            # Pequena delay para garantir que o pool de DB está pronto
            await asyncio.sleep(0.1)
            
            webhooks_ativos = await self._get_webhooks_ativos()
            
            if not webhooks_ativos:
                logger.warning("⚠️ Nenhum webhook ativo encontrado")
                self._initialized = True
                return
            
            routes_count = 0
            for webhook in webhooks_ativos:
                endpoint_path = webhook["endpoint_path"]
                if endpoint_path not in self.registered_routes:
                    success = await self._create_dynamic_route(app, webhook)
                    if success:
                        self.registered_routes.add(endpoint_path)
                        routes_count += 1
            
            self._initialized = True
            logger.info(f"✅ Rotas dinâmicas configuradas: {routes_count} endpoints ativos")
            
        except Exception as e:
            logger.error(f"❌ Erro crítico ao configurar rotas dinâmicas: {e}")
            # Marca como inicializado mesmo com erro para evitar loops
            self._initialized = True
            raise
    
    async def _get_webhooks_ativos(self) -> list:
        """Obtém webhooks ativos com tratamento robusto de erro"""
        try:
            with db.get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute("""
                        SELECT endpoint_path, nome_webhook, empresa_id, schema_validacao
                        FROM empresa_webhooks 
                        WHERE ativo = 'S'
                        ORDER BY empresa_id, nome_webhook
                    """)
                    
                    webhooks = []
                    for endpoint_path, nome_webhook, empresa_id, schema_validacao in cursor:
                        try:
                            schema = json.loads(schema_validacao) if schema_validacao else None
                        except json.JSONDecodeError as e:
                            logger.warning(f"Schema inválido para {nome_webhook}: {e}")
                            schema = None
                        
                        webhook_data = {
                            "endpoint_path": endpoint_path,
                            "nome_webhook": nome_webhook,
                            "empresa_id": empresa_id,
                            "schema": schema
                        }
                        webhooks.append(webhook_data)
                        
                        # Cache do schema
                        cache_key = f"{empresa_id}_{nome_webhook}"
                        self.webhook_cache[cache_key] = webhook_data
                    
                    return webhooks
                    
        except Exception as e:
            logger.error(f"❌ Erro ao buscar webhooks ativos: {e}")
            return []
    
    async def _create_dynamic_route(self, app, webhook_config: dict) -> bool:
        """Cria uma rota dinâmica no FastAPI com tratamento de erro"""
        endpoint_path = webhook_config["endpoint_path"]
        nome_webhook = webhook_config["nome_webhook"]
        empresa_id = webhook_config["empresa_id"]
        schema = webhook_config["schema"]
        
        try:
            # Valida se o endpoint_path é válido
            if not endpoint_path.startswith('/'):
                endpoint_path = '/' + endpoint_path
            
            async def dynamic_webhook_handler(
                request: Request,
                background_tasks: BackgroundTasks,
                empresa_data: dict = Depends(get_empresa_atual)
            ):
                # Verifica se a empresa tem acesso a este endpoint
                if empresa_data["empresa_id"] != empresa_id:
                    raise HTTPException(
                        status_code=403, 
                        detail="Empresa não autorizada para este endpoint"
                    )
                
                try:
                    # Obtém e valida JSON
                    webhook_data = await request.json()
                    
                    # Valida schema se existir
                    if schema:
                        await self._validate_with_jsonschema(webhook_data, schema)
                    
                    # Processa webhook em background para melhor performance
                    background_tasks.add_task(
                        self._process_webhook,
                        empresa_data, 
                        nome_webhook, 
                        webhook_data, 
                        request.client.host
                    )
                    
                    return {
                        "status": "success",
                        "message": "Webhook recebido e sendo processado",
                        "empresa": empresa_data["empresa_nome"],
                        "webhook_type": nome_webhook
                    }
                    
                except json.JSONDecodeError:
                    raise HTTPException(status_code=400, detail="JSON inválido")
                except ValidationError as e:
                    raise HTTPException(status_code=422, detail=f"Dados inválidos: {str(e)}")
                except HTTPException:
                    raise
                except Exception as e:
                    logger.error(f"Erro no webhook {endpoint_path}: {e}")
                    raise HTTPException(status_code=500, detail="Erro interno no processamento")
            
            # Adiciona rota ao FastAPI
            app.add_api_route(
                endpoint_path,
                dynamic_webhook_handler,
                methods=["POST"],
                summary=f"Webhook {nome_webhook}",
                description=f"Endpoint dinâmico para {nome_webhook} da empresa {empresa_id}",
                tags=["Webhooks Dinâmicos"]
            )
            
            logger.debug(f"✅ Rota dinâmica registrada: {endpoint_path} para empresa {empresa_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Falha ao criar rota {endpoint_path}: {e}")
            return False
    
    async def _validate_with_jsonschema(self, data: dict, schema: dict):
        """Valida dados usando jsonschema"""
        try:
            jsonschema.validate(instance=data, schema=schema)
        except jsonschema.ValidationError as e:
            raise HTTPException(
                status_code=422,
                detail=f"Erro de validação no campo {e.path[-1] if e.path else 'root'}: {e.message}"
            )
        except Exception as e:
            logger.error(f"Erro na validação do schema: {e}")
            raise HTTPException(
                status_code=500,
                detail="Erro interno na validação de dados"
            )
    
    async def _process_webhook(self, empresa_data: dict, nome_webhook: str, data: dict, client_ip: str):
        """Processa webhook e salva no banco (assíncrono)"""
        try:
            with db.get_connection() as connection:
                with connection.cursor() as cursor:
                    # Prepara dados para inserção
                    json_dados = json.dumps({
                        "empresa_id": empresa_data["empresa_id"],
                        "empresa_nome": empresa_data["empresa_nome"],
                        "webhook_type": nome_webhook,
                        "dados": data,
                        "ip_cliente": client_ip,
                        "timestamp": asyncio.get_event_loop().time()
                    })
                    
                    # Insere na tabela principal
                    cursor.execute("""
                        INSERT INTO PTC_Agenda_Eventos (Status, JSON_Dados)
                        VALUES ('I', :json_dados)
                        RETURNING id INTO :id
                    """, {
                        'json_dados': json_dados,
                        'id': cursor.var(int)
                    })
                    
                    # Obtém o ID inserido - forma compatível com cx_Oracle
                    if cursor.fetchone():
                        inserted_id = cursor.fetchone()[0]
                    else:
                        inserted_id = cursor.var.getvalue()
                    
                    # Log específico da empresa
                    cursor.execute("""
                        INSERT INTO empresa_logs 
                        (empresa_id, endpoint, ip_cliente, status_code, mensagem, webhook_id)
                        VALUES (:empresa_id, :endpoint, :ip, :status, :msg, :webhook_id)
                    """, {
                        'empresa_id': empresa_data["empresa_id"],
                        'endpoint': nome_webhook,
                        'ip': client_ip,
                        'status': 201,
                        'msg': f"Webhook processado com sucesso",
                        'webhook_id': inserted_id
                    })
                    
                    connection.commit()
                    
                    logger.info(
                        f"📨 Webhook {nome_webhook} processado - "
                        f"Empresa: {empresa_data['empresa_nome']} - "
                        f"ID: {inserted_id}"
                    )
                    
        except Exception as e:
            logger.error(f"❌ Erro ao processar webhook no banco: {e}")
            # Não levanta exceção para não quebrar o background task
    
    async def refresh_routes(self, app):
        """Atualiza rotas dinâmicas (útil para desenvolvimento/hot reload)"""
        logger.info("🔄 Atualizando rotas dinâmicas...")
        
        # Limpa estado
        self.registered_routes.clear()
        self.webhook_cache.clear()
        self._initialized = False
        
        # Recarrega rotas
        await self.setup_dynamic_routes(app)
        
        return {
            "status": "success", 
            "rotas_ativas": len(self.registered_routes),
            "initialized": self._initialized
        }
    
    def get_status(self):
        """Retorna status atual do gerenciador de rotas"""
        return {
            "initialized": self._initialized,
            "registered_routes": len(self.registered_routes),
            "cached_schemas": len(self.webhook_cache)
        }

# Instância global
dynamic_route_manager = DynamicRouteManager()

# Endpoint para verificação de status (opcional)
@dynamic_route_manager.router.get("/status/dynamic-routes")
async def get_dynamic_routes_status():
    """Endpoint para verificar status das rotas dinâmicas"""
    return dynamic_route_manager.get_status()