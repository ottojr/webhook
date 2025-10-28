#!/usr/bin/env python3
"""
Script para configuração segura inicial
"""
import os
import secrets
import string

def generate_secret_key():
    """Gera secret key segura para JWT"""
    return secrets.token_urlsafe(32)

def generate_env_file():
    """Gera arquivo .env com valores seguros"""
    env_content = f"""# Database
ORACLE_USER=seu_usuario
ORACLE_PASSWORD=sua_senha_super_secreta
ORACLE_DSN=host:1521/service_name

# Security - GERAR NOVOS VALORES PARA PRODUÇÃO!
JWT_SECRET_KEY={generate_secret_key()}
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30
API_KEY={secrets.token_urlsafe(32)}

# API Settings
RATE_LIMIT_PER_MINUTE=100
MAX_CONTENT_LENGTH=5242880

# Environment
ENVIRONMENT=production
LOG_LEVEL=INFO
"""
    
    with open(".env.production", "w") as f:
        f.write(env_content)
    
    print("Arquivo .env.production gerado com sucesso!")
    print("⚠️  ATENÇÃO: Configure as credenciais do Oracle antes de usar!")
    print("⚠️  ATENÇÃO: Mantenha o JWT_SECRET_KEY e API_KEY em segredo!")

if __name__ == "__main__":
    generate_env_file()