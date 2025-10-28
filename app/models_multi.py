from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime

class EmpresaBase(BaseModel):
    nome: str = Field(..., description="Nome da empresa")
    cnpj: str = Field(..., description="CNPJ da empresa")
    email_contato: str = Field(..., description="Email para contato")
    config_json: Optional[Dict[str, Any]] = Field(None, description="Configurações customizadas")

class WebhookConfig(BaseModel):
    nome_webhook: str = Field(..., description="Nome interno do webhook")
    schema_validacao: Dict[str, Any] = Field(..., description="Schema JSON para validação")

class EmpresaCreate(BaseModel):
    empresa: EmpresaBase
    webhooks: List[WebhookConfig]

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