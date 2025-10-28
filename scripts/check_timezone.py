#!/usr/bin/env python3
"""
Script para verificar se o timezone está correto no container
"""
import os
import datetime
import pytz

def check_container_timezone():
    print("=== VERIFICAÇÃO DE TIMEZONE NO CONTAINER ===")
    
    # Timezone do sistema
    print(f"1. Variável TZ: {os.environ.get('TZ', 'Não definida')}")
    
    # Timezone atual do Python
    print(f"2. Timezone Python: {datetime.datetime.now().astimezone().tzinfo}")
    
    # Hora atual em diferentes timezones
    now_utc = datetime.datetime.now(pytz.UTC)
    now_fortaleza = datetime.datetime.now(pytz.timezone('America/Fortaleza'))
    now_system = datetime.datetime.now()
    
    print(f"3. Hora UTC: {now_utc.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"4. Hora America/Fortaleza: {now_fortaleza.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"5. Hora do Sistema: {now_system.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    
    # Verifica se estão iguais
    if now_fortaleza.tzinfo == now_system.tzinfo:
        print("✅ TIMEZONE CONFIGURADO CORRETAMENTE!")
    else:
        print("❌ TIMEZONE INCORRETO!")
        print(f"   Esperado: America/Fortaleza")
        print(f"   Encontrado: {now_system.tzinfo}")

if __name__ == "__main__":
    check_container_timezone()