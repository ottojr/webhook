#!/usr/bin/env python3
"""
Testa a nova arquitetura multi-tenant
"""
import requests
import json

BASE_URL = "http://localhost:8070"

def test_nova_empresa():
    """Testa criação de nova empresa"""
    
    nova_empresa = {
        "empresa": {
            "nome": "Empresa Teste",
            "cnpj": "11.222.333/0001-44",
            "email_contato": "teste@empresa.com"
        },
        "webhooks": [
            {
                "nome_webhook": "estoque",
                "schema_validacao": {
                    "type": "object",
                    "properties": {
                        "produto_id": {"type": "string"},
                        "quantidade": {"type": "number"}
                    },
                    "required": ["produto_id", "quantidade"]
                }
            }
        ]
    }
    
    response = requests.post(f"{BASE_URL}/admin/empresas", json=nova_empresa)
    
    if response.status_code == 200:
        data = response.json()
        print("Empresa criada com sucesso!")
        print(f"API Key: {data['api_key']}")
        return data
    else:
        print(f"Erro: {response.status_code} - {response.text}")
        return None

def test_webhook_dinamico(api_key: str, endpoint: str):
    """Testa webhook dinâmico"""
    
    payload = {
        "produto_id": "PROD123",
        "quantidade": 50
    }
    
    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json"
    }
    
    response = requests.post(f"{BASE_URL}{endpoint}", json=payload, headers=headers)
    
    if response.status_code == 200:
        print("Webhook dinâmico funcionando!")
        print(f"Resposta: {response.json()}")
    else:
        print(f"Erro no webhook: {response.status_code} - {response.text}")

if __name__ == "__main__":
    print("Testando arquitetura multi-tenant...")
    
    # Teste criação de empresa
    resultado = test_nova_empresa()
    
    if resultado:
        # Teste webhook dinâmico
        endpoint = resultado['webhooks'][0]['endpoint']
        test_webhook_dinamico(resultado['api_key'], endpoint)