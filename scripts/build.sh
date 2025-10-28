#!/bin/bash

# Script para build da imagem Docker com timezone correto

echo "🔨 Building Docker image with timezone America/Fortaleza..."

# Build da imagem
docker build -t webhook-oracle-api:latest .

# Verifica se build foi bem sucedido
if [ $? -eq 0 ]; then
    echo "✅ Build completed successfully!"
    
    # Testa timezone
    echo "🧪 Testing timezone configuration..."
    docker run --rm webhook-oracle-api:latest python -c "
import datetime
import pytz
tz = datetime.datetime.now().astimezone().tzinfo
print(f'Container Timezone: {tz}')
expected = pytz.timezone('America/Fortaleza')
print(f'Expected Timezone: {expected}')
print('✅ TIMEZONE CORRECT!' if str(tz) == 'America/Fortaleza' else '❌ TIMEZONE WRONG!')
"
else
    echo "❌ Build failed!"
    exit 1
fi