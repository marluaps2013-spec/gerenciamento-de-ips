import json
import time
from src.scanner import verificar_dispositivo
from src.notifier import enviar_alerta_telegram

def monitorar():
    print("--- MONITORAMENTO ATIVO ---")
    with open('data/inventory.json', 'r') as f:
        dispositivos = json.load(f)

    for item in dispositivos:
        print(f"Testando {item['nome']} ({item['ip']})...")
        if not verificar_dispositivo(item['ip']):
            msg = f"⚠️ ALERTA: {item['nome']} ({item['ip']}) CADE?"
            print(msg)
            enviar_alerta_telegram(msg)
        else:
            print(f"✅ {item['nome']} está OK.")

if __name__ == "__main__":
    monitorar()