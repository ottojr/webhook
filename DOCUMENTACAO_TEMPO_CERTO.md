
## 📄 **24. DOCUMENTACAO_TEMPO_CERTO.md**
```markdown
# Documentação de Integração - Tempo Certo

## 📋 Informações Gerais
- **Base URL**: `https://seuservidor.com.br`
- **Timezone**: America/Fortaleza
- **Content-Type**: `application/json`
- **Timeout**: 30 segundos

## 🔐 Credenciais
**API Key**: `[GERAR_USANDO_SCRIPTS]`

## 🌐 Endpoints

### Webhook Pedidos
```http
POST https://seuservidor.com.br/webhook/pedidos
X-API-Key: [SUA_API_KEY]
Content-Type: application/json



### Python Example
import requests
import json
from datetime import datetime
import pytz

class TempoCertoWebhook:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.headers = {
            "Content-Type": "application/json",
            "X-API-Key": api_key
        }
        self.timezone = pytz.timezone("America/Fortaleza")
    
    def enviar_pedido(self, numero_pedido, dados_pedido):
        payload = {
            "tipo": "pedido",
            "numero": numero_pedido,
            "data": datetime.now(self.timezone).isoformat(),
            "dados": dados_pedido
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhook/pedidos",
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Erro ao enviar webhook: {e}")
            raise
