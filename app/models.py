from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from datetime import datetime

class EmpresaBase(BaseModel):
    nome: str
    cnpj: str
    email_contato: str
    config_json: Optional[Dict[str, Any]] = None

class WebhookConfig(BaseModel):
    nome_webhook: str
    endpoint_path: str
    schema_validacao: Dict[str, Any]
    ativo: bool = True

class EmpresaCreate(EmpresaBase):
    webhooks: List[WebhookConfig]

class CredencialEmpresa(BaseModel):
    api_key: str
    ips_permitidos: List[str]
    data_expiracao: Optional[datetime] = None