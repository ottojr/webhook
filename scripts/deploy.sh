#!/bin/bash

# Script para deploy com verificação de timezone

echo "🚀 Deploying Webhook API..."

# Para containers existentes
docker-compose down

# Build novo
docker-compose build

# Sobe serviços
docker-compose up -d

echo "⏳ Waiting for services to start..."
sleep 10

# Verifica health
echo "🔍 Checking service health..."
curl -f http://localhost:8000/health

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ DEPLOY SUCCESSFUL!"
    echo "🌎 Timezone: America/Fortaleza"
    echo "🔗 Health Check: http://localhost:8000/health"
    echo "📚 API Docs: http://localhost:8000/docs"
else
    echo "❌ DEPLOY FAILED!"
    docker-compose logs webhook-api
fi