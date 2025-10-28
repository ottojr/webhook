"""
Gerenciador de credenciais corporativas
"""
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class EnterpriseSecurityManager:
    def __init__(self, credentials_file: str = "enterprise_credentials.json"):
        self.credentials_file = credentials_file
        self.credentials = self._load_credentials()
    
    def _load_credentials(self) -> Dict:
        """Carrega credenciais do arquivo"""
        try:
            with open(self.credentials_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
    
    def _save_credentials(self):
        """Salva credenciais no arquivo"""
        with open(self.credentials_file, 'w') as f:
            json.dump(self.credentials, f, indent=2)
    
    def validate_enterprise_api_key(self, api_key: str, client_ip: str) -> bool:
        """Valida API Key corporativa com verificação de IP"""
        for company, data in self.credentials.items():
            if data.get('api_key') == api_key:
                # Verifica IP se estiver configurado
                allowed_ips = data.get('allowed_ips', [])
                if allowed_ips and client_ip not in allowed_ips:
                    logger.warning(f"IP não autorizado: {client_ip} para empresa {company}")
                    return False
                
                # Registra acesso
                self._log_access(company, client_ip)
                return True
        
        return False
    
    def _log_access(self, company: str, client_ip: str):
        """Registra acesso para auditoria"""
        logger.info(f"Acesso autorizado - Empresa: {company}, IP: {client_ip}")
    
    def add_enterprise_client(self, company: str, api_key: str, allowed_ips: List[str] = None):
        """Adiciona nova empresa cliente"""
        self.credentials[company] = {
            'api_key': api_key,
            'allowed_ips': allowed_ips or [],
            'created_at': datetime.now().isoformat(),
            'last_accessed': None
        }
        self._save_credentials()
        logger.info(f"Novo cliente empresarial adicionado: {company}")
    
    def revoke_enterprise_key(self, company: str):
        """Revoga credencial de empresa"""
        if company in self.credentials:
            del self.credentials[company]
            self._save_credentials()
            logger.info(f"Credencial revogada para: {company}")

# Instância global
security_manager = EnterpriseSecurityManager()