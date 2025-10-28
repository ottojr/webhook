#!/usr/bin/env python3
"""
Script para migrar da arquitetura single-tenant para multi-tenant
"""
import json
from app.database import db
from app.admin_service import admin_service

def migrar_empresa_existente():
    """Migra a configuração atual para uma empresa"""
    
    empresa_tempo_certo = {
        "empresa": {
            "nome": "Tempo Certo",
            "cnpj": "00.000.000/0001-00",  # Atualizar com CNPJ real
            "email_contato": "ti@tempocerto.com.br",
            "config_json": {
                "timezone": "America/Fortaleza",
                "origem": "migracao_single_tenant"
            }
        },
        "webhooks": [
            {
                "nome_webhook": "pedidos",
                "schema_validacao": {
                    "type": "object",
                    "properties": {
                        "tipo": {"type": "string"},
                        "numero": {"type": "string"},
                        "data": {"type": "string", "format": "date-time"},
                        "dados": {"type": "object"}
                    },
                    "required": ["tipo", "numero", "data", "dados"]
                }
            },
            {
                "nome_webhook": "nfe", 
                "schema_validacao": {
                    "type": "object",
                    "properties": {
                        "tipo": {"type": "string"},
                        "numero": {"type": "string"},
                        "data": {"type": "string", "format": "date-time"},
                        "dados": {"type": "object"}
                    },
                    "required": ["tipo", "numero", "data", "dados"]
                }
            }
        ]
    }
    
    try:
        resultado = admin_service.criar_empresa(empresa_tempo_certo)
        print("Migração realizada com sucesso!")
        print(f"Empresa ID: {resultado.empresa_id}")
        print(f"API Key: {resultado.api_key}")
        print("Webhooks criados:")
        for wh in resultado.webhooks:
            print(f"  - {wh['nome']}: {wh['endpoint']}")
            
        return resultado
        
    except Exception as e:
        print(f"Erro na migração: {e}")
        return None

if __name__ == "__main__":
    print("Iniciando migração para multi-tenant...")
    migrar_empresa_existente()