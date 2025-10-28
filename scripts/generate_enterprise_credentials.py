#!/usr/bin/env python3
"""
Gera credenciais CORPORATIVAS de longa duração
"""
import secrets
import string
from datetime import datetime
import json

def generate_enterprise_api_key(company_name: str):
    """Gera API Key corporativa de longa duração"""
    # Prefixo identificador + chave segura
    prefix = company_name[:4].upper().replace(" ", "")
    key = secrets.token_urlsafe(32)
    return f"{prefix}_{key}"

def create_enterprise_credentials(company_name: str, contact_email: str, allowed_ips: list = None):
    """Cria credenciais corporativas"""
    
    credentials = {
        "company": company_name,
        "contact_email": contact_email,
        "credentials": {
            "api_key": generate_enterprise_api_key(company_name),
            "type": "long_term",  # Indica que é de longa duração
            "expires": None  # Sem expiração definida
        },
        "security_settings": {
            "allowed_ips": allowed_ips or [],
            "rate_limit": "100/min",
            "webhook_urls": [
                "https://seuservidor.com.br/webhook/pedidos",
                "https://seuservidor.com.br/webhook/nfe"
            ]
        },
        "metadata": {
            "created_at": datetime.now().isoformat(),
            "created_by": "admin",
            "purpose": "Integração Tempo Certo - Webhook Pedidos/NFe"
        }
    }
    
    return credentials

def save_credentials_to_vault(credentials):
    """Salva credenciais de forma segura"""
    filename = f"credentials_{credentials['company'].replace(' ', '_').lower()}.json"
    
    with open(filename, 'w') as f:
        json.dump(credentials, f, indent=2, ensure_ascii=False)
    
    # Arquivo README com instruções
    readme_content = f"""
# CREDENCIAIS - {credentials['company']}

## Credencial Gerada em: {credentials['metadata']['created_at']}

## API KEY: {credentials['credentials']['api_key']}

## CONFIGURAÇÃO DE SEGURANÇA:
- IPs Permitidos: {', '.join(credentials['security_settings']['allowed_ips']) or 'A DEFINIR'}
- Rate Limit: {credentials['security_settings']['rate_limit']}
- Tipo: Credencial de Longa Duração

## INSTRUÇÕES:
1. Esta credencial NÃO tem data de expiração automática
2. Recomenda-se revisão anual de segurança
3. Em caso de suspeita de comprometimento, gerar nova credencial
4. Configurar whitelist de IPs para maior segurança

## CONTATO:
Email: {credentials['contact_email']}
"""
    
    with open(f"INSTRUCOES_{credentials['company'].replace(' ', '_').upper()}.txt", 'w') as f:
        f.write(readme_content)
    
    return filename

if __name__ == "__main__":
    # Credenciais para Tempo Certo
    company_info = {
        "name": "Tempo Certo",
        "email": "ti@tempocerto.com.br", 
        "ips": [
            "200.150.100.50",  # IP primário
            "200.150.100.51",  # IP secundário
            # Pedir para eles informarem os IPs de saída
        ]
    }
    
    credentials = create_enterprise_credentials(
        company_name=company_info["name"],
        contact_email=company_info["email"],
        allowed_ips=company_info["ips"]
    )
    
    filename = save_credentials_to_vault(credentials)
    
    print("✅ CREDENCIAIS CORPORATIVAS GERADAS")
    print("=====================================")
    print(f"Empresa: {credentials['company']}")
    print(f"API Key: {credentials['credentials']['api_key']}")
    print(f"IPs Permitidos: {credentials['security_settings']['allowed_ips']}")
    print(f"Arquivo salvo: {filename}")
    print("\n⚠️  ENVIAR PARA TEMPO CERTO:")
    print("1. A API Key acima")
    print("2. As URLs dos webhooks") 
    print("3. Solicitar confirmação dos IPs")