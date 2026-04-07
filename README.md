# 🛡️ Network Guardian v1.0

### 📝 Descrição
O **Network Guardian** é uma ferramenta de monitoramento de ativos de rede desenvolvida em Python. O software realiza varreduras periódicas em IPs predefinidos para garantir que dispositivos críticos (servidores, roteadores, câmeras) estejam online. Caso um dispositivo pare de responder, o sistema envia um alerta via Telegram em tempo real.

### 📁 Estrutura do Projeto
- `main.py`: Ponto de entrada e executor do monitoramento.
- `src/`: Lógica modular (Scanner de rede e Notificador).
- `data/`: Configurações e inventário de dispositivos em formato JSON.
- `requirements.txt`: Dependências do sistema.

### 🚀 Como executar
1. Instale as dependências:
   ```bash
   python -m pip install -r requirements.txt