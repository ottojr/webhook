from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional, Dict, Any, List
from datetime import datetime
import re
from .utils import format_to_fortaleza_time

# =============================================================================
# SCHEMAS PARA WEBHOOKS (Mantidos do seu código atual)
# =============================================================================

class WebhookBase(BaseModel):
    tipo: str = Field(..., description="Tipo do evento (pedido, nfe, etc.)")
    numero: str = Field(..., description="Número do pedido/NFe")
    data: datetime = Field(..., description="Data do evento")
    dados: Dict[str, Any] = Field(..., description="Dados completos do evento")

    @validator('tipo')
    def validate_tipo(cls, v):
        allowed_types = ['pedido', 'nfe', 'nota_fiscal', 'order']
        if v.lower() not in allowed_types:
            raise ValueError(f'Tipo deve ser um dos: {allowed_types}')
        return v.lower()

    @validator('numero')
    def validate_numero(cls, v):
        if not re.match(r'^[A-Za-z0-9\-_]+$', v):
            raise ValueError('Número deve conter apenas letras, números, hífens e underscores')
        if len(v) > 100:
            raise ValueError('Número muito longo (máx. 100 caracteres)')
        return v

    @validator('data')
    def validate_timezone(cls, v):
        """Garante que a data está no timezone America/Fortaleza"""
        return format_to_fortaleza_time(v)

class WebhookCreate(WebhookBase):
    pass

class WebhookResponse(BaseModel):
    id: int
    status: str
    data_cadastro: datetime
    message: str

    class Config:
        from_attributes = True


# =============================================================================
# SCHEMAS PARA MULTI-TENANT (NOVOS)
# =============================================================================

class EmpresaBase(BaseModel):
    nome: str = Field(..., description="Nome da empresa", min_length=2, max_length=255)
    cnpj: str = Field(..., description="CNPJ da empresa (apenas números)")
    email_contato: EmailStr = Field(..., description="Email para contato técnico")
    
    @validator('cnpj')
    def validate_cnpj(cls, v):
        # Remove caracteres não numéricos
        cnpj_clean = re.sub(r'\D', '', v)
        
        if len(cnpj_clean) != 14:
            raise ValueError('CNPJ deve conter 14 dígitos')
        
        # Validação básica de CNPJ
        if cnpj_clean == cnpj_clean[0] * 14:
            raise ValueError('CNPJ inválido')
        
        return cnpj_clean

class WebhookConfig(BaseModel):
    nome_webhook: str = Field(
        ..., 
        description="Nome interno do webhook (ex: pedidos, nfe, estoque)",
        regex=r'^[a-z_]+$',
        min_length=2,
        max_length=50
    )
    schema_validacao: Dict[str, Any] = Field(
        ..., 
        description="Schema JSON para validação dos dados"
    )
    
    @validator('nome_webhook')
    def validate_nome_webhook(cls, v):
        allowed_webhooks = ['pedidos', 'nfe', 'nota_fiscal', 'estoque', 'rastreamento', 'cliente']
        if v not in allowed_webhooks:
            raise ValueError(f'Nome de webhook deve ser um dos: {allowed_webhooks}')
        return v

class EmpresaCreate(BaseModel):
    empresa: EmpresaBase
    webhooks: List[WebhookConfig] = Field(
        ..., 
        description="Lista de webhooks configurados para a empresa",
        min_items=1
    )
    
    @validator('webhooks')
    def validate_webhooks_unique(cls, v):
        nomes = [wh.nome_webhook for wh in v]
        if len(nomes) != len(set(nomes)):
            raise ValueError('Nomes de webhooks devem ser únicos')
        return v

class CredencialResponse(BaseModel):
    empresa_id: int
    api_key: str
    webhooks: List[Dict[str, str]]

class EmpresaResponse(BaseModel):
    id: int
    nome: str
    cnpj: str
    email_contato: str
    ativo: bool
    data_cadastro: datetime

    class Config:
        from_attributes = True

class WebhookInfo(BaseModel):
    nome: str
    endpoint: str
    ativo: bool
    schema_exemplo: Optional[Dict[str, Any]] = None

class EmpresaDetailResponse(BaseModel):
    id: int
    nome: str
    cnpj: str
    email_contato: str
    ativo: bool
    data_cadastro: datetime
    webhooks: List[WebhookInfo]


# =============================================================================
# SCHEMAS PARA ATUALIZAÇÃO (OPCIONAIS - FUTURO)
# =============================================================================

class EmpresaUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=2, max_length=255)
    email_contato: Optional[EmailStr] = None
    ativo: Optional[bool] = None

class WebhookUpdate(BaseModel):
    schema_validacao: Optional[Dict[str, Any]] = None
    ativo: Optional[bool] = None


# =============================================================================
# SCHEMAS PARA RESPOSTAS DE SISTEMA
# =============================================================================

class HealthResponse(BaseModel):
    status: str
    database: str
    timezone: str
    architecture: str
    auth_method: str

class SystemInfoResponse(BaseModel):
    version: str
    architecture: str
    auth_method: str
    timezone: str
    environment: str
    rate_limit: str
    endpoints_available: Dict[str, str]
    requirements: Dict[str, str]


# =============================================================================
# SCHEMAS PARA LOGS E MONITORAMENTO (FUTURO)
# =============================================================================

class LogEntry(BaseModel):
    id: int
    empresa_id: int
    endpoint: str
    ip_cliente: str
    data_requisicao: datetime
    status_code: int
    mensagem: str

    class Config:
        from_attributes = True

class StatsResponse(BaseModel):
    total_empresas: int
    empresas_ativas: int
    total_webhooks: int
    webhooks_ativos: int
    requisicoes_hoje: int