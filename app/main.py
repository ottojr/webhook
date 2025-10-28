from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
import logging
import oracledb
import json
from datetime import datetime

from .config import settings
from .database import db
from .schemas import WebhookCreate, WebhookResponse
from .security import get_empresa_atual
from .utils import setup_logging, sanitize_json_data, generate_request_hash, validate_container_timezone

# Configura logging PRIMEIRO
setup_logging()
logger = logging.getLogger(__name__)

# Rate Limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Webhook Oracle API - Multi Tenant",
    description="API EXCLUSIVAMENTE multi-empresa para recebimento de webhooks",
    version="2.0.0",
    docs_url="/docs" if settings.environment == "development" else None,
    redoc_url="/redoc" if settings.environment == "development" else None
)

# 🔄 IMPORTAÇÃO SEGURA PARA EVITAR CIRCULAR IMPORTS
def load_multi_tenant_modules():
    """Carrega módulos multi-tenant de forma segura"""
    try:
        from .admin_router import router as admin_router
        app.include_router(admin_router)
        logger.info("✅ Admin router carregado")
        
        # Dynamic routes são carregadas no startup
        return True
    except ImportError as e:
        logger.error(f"❌ Erro ao carregar módulos multi-tenant: {e}")
        return False

# Carrega módulos admin (rotas estáticas)
MULTI_TENANT_LOADED = load_multi_tenant_modules()

# Configura rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middlewares de segurança
if settings.environment == "production":
    app.add_middleware(HTTPSRedirectMiddleware)

app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "development" else ["https://seusite.com"],
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Inicialização da aplicação"""
    # Valida timezone
    validate_container_timezone()
    
    # Inicializa pool de conexões
    await db.create_pool()
    logger.info("✅ Connection pool criado")
    
    # 🔄 CONFIGURA ROTAS DINÂMICAS DE FORMA SEGURA
    try:
        from .dynamic_routes import dynamic_route_manager
        await dynamic_route_manager.setup_dynamic_routes(app)
        logger.info("✅ Rotas dinâmicas configuradas")
    except Exception as e:
        logger.error(f"❌ Erro ao configurar rotas dinâmicas: {e}")
        # Não quebra a aplicação, apenas loga o erro
    
    logger.info("🚀 Application started - EXCLUSIVAMENTE Multi-Tenant")

@app.on_event("shutdown")
async def shutdown_event():
    await db.close_pool()
    logger.info("Application shutdown")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        with db.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM DUAL")
                result = cursor.fetchone()
                if result and result[0] == 1:
                    return {
                        "status": "healthy", 
                        "database": "connected", 
                        "timezone": "America/Fortaleza",
                        "architecture": "multi-tenant-only",
                        "auth_method": "api-key-only",
                        "multi_tenant_loaded": MULTI_TENANT_LOADED
                    }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service unavailable"
        )

# 🎯 ROTAS GLOBAIS
@app.post("/webhook/pedidos", response_model=WebhookResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def webhook_pedidos_global(
    request: Request,
    webhook_data: WebhookCreate,
    empresa_data: dict = Depends(get_empresa_atual)
):
    """
    Webhook global para pedidos - APENAS Multi-Tenant
    """
    return await _process_webhook_generic(request, webhook_data, empresa_data, "pedidos")

@app.post("/webhook/nfe", response_model=WebhookResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def webhook_nfe_global(
    request: Request,
    webhook_data: WebhookCreate,
    empresa_data: dict = Depends(get_empresa_atual)
):
    """
    Webhook global para NFe - APENAS Multi-Tenant
    """
    return await _process_webhook_generic(request, webhook_data, empresa_data, "nfe")

async def _process_webhook_generic(request: Request, webhook_data: WebhookCreate, empresa_data: dict, webhook_type: str):
    """Processamento genérico para webhooks"""
    client_ip = get_remote_address(request)
    
    try:
        empresa_id = empresa_data["empresa_id"]
        empresa_nome = empresa_data["empresa_nome"]
        
        logger.info(f"Webhook {webhook_type} - Empresa: {empresa_nome} - IP: {client_ip}")
        
        # Sanitiza dados
        sanitized_data = sanitize_json_data(webhook_data.dados)
        
        # Prepara JSON para inserção
        json_com_metadata = {
            "empresa_id": empresa_id,
            "empresa_nome": empresa_nome,
            "tipo_webhook": webhook_type,
            "webhook_data": {
                "tipo": webhook_data.tipo,
                "numero": webhook_data.numero,
                "data": webhook_data.data.isoformat()
            },
            "dados_originais": sanitized_data
        }
        
        json_dados = json.dumps(json_com_metadata, ensure_ascii=False)
        
        # Gera hash para idempotência
        request_hash = generate_request_hash(
            {**webhook_data.dict(), "empresa_id": empresa_id}, 
            client_ip
        )
        
        with db.get_connection() as connection:
            with connection.cursor() as cursor:
                # Verifica duplicata
                cursor.execute("""
                    SELECT id FROM PTC_Agenda_Eventos 
                    WHERE JSON_Dados LIKE :hash_pattern
                """, hash_pattern=f'%{request_hash}%')
                
                if cursor.fetchone():
                    logger.warning(f"Duplicate request from {empresa_nome}")
                    return WebhookResponse(
                        id=0,
                        status="D",
                        data_cadastro=datetime.now(),
                        message="Request já processado anteriormente"
                    )
                
                # Insere dados
                cursor.execute("""
                    INSERT INTO PTC_Agenda_Eventos (Status, JSON_Dados)
                    VALUES ('I', :json_dados)
                    RETURNING id, Data_Cadastro, Status INTO :id, :data_cadastro, :status
                """, {
                    'json_dados': json_dados,
                    'id': cursor.var(oracledb.NUMBER),
                    'data_cadastro': cursor.var(oracledb.DATETIME),
                    'status': cursor.var(oracledb.STRING)
                })
                
                inserted_id = cursor.var.getvalue()
                data_cadastro = cursor.data_cadastro.getvalue()
                inserted_status = cursor.status.getvalue()
                
                # 🔄 REGISTRA LOG EMPRESARIAL (COM FALLBACK)
                try:
                    # Verifica se a tabela empresa_logs existe
                    cursor.execute("""
                        SELECT COUNT(*) FROM user_tables 
                        WHERE table_name = 'EMPRESA_LOGS'
                    """)
                    tabela_existe = cursor.fetchone()[0] > 0
                    
                    if tabela_existe:
                        cursor.execute("""
                            INSERT INTO empresa_logs 
                            (empresa_id, endpoint, ip_cliente, status_code, mensagem)
                            VALUES (:empresa_id, :endpoint, :ip, :status, :msg)
                        """, {
                            'empresa_id': empresa_id,
                            'endpoint': webhook_type,
                            'ip': client_ip,
                            'status': 201,
                            'msg': f"Webhook processado - ID: {inserted_id}"
                        })
                        logger.debug(f"Log empresarial registrado para empresa {empresa_id}")
                    else:
                        logger.warning("Tabela empresa_logs não encontrada - pulando log empresarial")
                        
                except Exception as log_error:
                    logger.warning(f"Erro ao registrar log empresarial: {log_error}")
                    # Não quebra o fluxo principal
                
                connection.commit()
                
                logger.info(f"Webhook {webhook_type} processado - Empresa: {empresa_nome}, ID: {inserted_id}")
                
                return WebhookResponse(
                    id=inserted_id,
                    status=inserted_status,
                    data_cadastro=data_cadastro,
                    message=f"Dados recebidos e armazenados com sucesso - Empresa: {empresa_nome}"
                )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing webhook {webhook_type}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )

# Middleware para headers de segurança
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    return response

# Rota de informações do sistema
@app.get("/system/info")
async def system_info():
    """Retorna informações do sistema"""
    return {
        "version": "2.0.0",
        "architecture": "multi-tenant-only",
        "auth_method": "api-key-only",
        "timezone": "America/Fortaleza",
        "environment": settings.environment,
        "rate_limit": f"{settings.rate_limit_per_minute}/minute",
        "multi_tenant_loaded": MULTI_TENANT_LOADED,
        "endpoints_available": {
            "health": "/health",
            "webhook_pedidos": "/webhook/pedidos",
            "webhook_nfe": "/webhook/nfe",
            "admin_empresas": "/admin/empresas" if MULTI_TENANT_LOADED else "disabled",
            "system_info": "/system/info"
        },
        "requirements": {
            "authentication": "X-API-Key header obrigatório",
            "content_type": "application/json",
            "timezone": "America/Fortaleza"
        }
    }

# Rota de boas-vindas
@app.get("/")
async def root():
    """Rota raiz com informações básicas"""
    return {
        "message": "Webhook Oracle API - Multi Tenant",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health"
    }