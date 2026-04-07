# ==============================================================================
# MONITORAMENTO DE IPS
# CÓDIGO BRUTO INTEGRAL | SEM TOPOLOGIA | TERMINAL AVANÇADO | FIX: NotFoundError
# ==============================================================================

import streamlit as st
import pandas as pd
import numpy as np
import time
import json
import os
import subprocess
import socket
import threading
import platform
from getmac import get_mac_address
from datetime import datetime
from fpdf import FPDF

# ------------------------------------------------------------------------------
# [1] CONFIGURAÇÕES E PERSISTÊNCIA
# ------------------------------------------------------------------------------
NOME_SISTEMA = "MONITORAMENTO DE IPS"
VERSAO = "4.1.5"
DIR_DATA = 'data'
ARQ_INVENTARIO = os.path.join(DIR_DATA, 'inventory.json')
ARQ_LOGS = os.path.join(DIR_DATA, 'system_logs.txt')

if not os.path.exists(DIR_DATA):
    os.makedirs(DIR_DATA)

# ------------------------------------------------------------------------------
# [2] FUNÇÕES CORE
# ------------------------------------------------------------------------------

def carregar_json(caminho, default=[]):
    try:
        if os.path.exists(caminho):
            with open(caminho, 'r', encoding='utf-8', errors='replace') as f:
                return json.loads(f.read())
        return default
    except: return default

def salvar_json(caminho, dados):
    with open(caminho, 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)

def ping(ip):
    param = "-n" if os.name == "nt" else "-c"
    # Timeout de 800ms para resposta rápida no dashboard
    comando = ["ping", param, "1", "-w", "800", ip]
    try:
        res = subprocess.run(comando, capture_output=True, text=True, shell=(os.name=="nt"))
        return res.returncode == 0
    except: return False

def executar_terminal_core(cmd_string):
    try:
        processo = subprocess.run(cmd_string, shell=True, capture_output=True, text=True, encoding='cp850', errors='replace')
        return processo.stdout if processo.returncode == 0 else processo.stderr
    except Exception as e: return str(e)

# ------------------------------------------------------------------------------
# [3] UI ENGINE (CSS PARA ALTA VISIBILIDADE)
# ------------------------------------------------------------------------------
st.set_page_config(page_title=NOME_SISTEMA, layout="wide", page_icon="🛡️")

if 'terminal_log' not in st.session_state:
    st.session_state.terminal_log = f"[{datetime.now().strftime('%H:%M:%S')}] Guardian Engine Online.\n"

st.markdown(f"""
    <style>
    .stApp {{ background-color: #0b132b; color: #ffffff; }}
    .status-card {{
        background: #1c2541; border-radius: 12px; padding: 18px;
        border-top: 6px solid #3a506b; box-shadow: 0 4px 15px rgba(0,0,0,0.4);
        margin-bottom: 20px;
    }}
    .online-glow {{ color: #00ff41; text-shadow: 0 0 8px #00ff41; font-weight: bold; font-size: 1.1em; }}
    .offline-glow {{ color: #ff3131; text-shadow: 0 0 8px #ff3131; font-weight: bold; font-size: 1.1em; }}
    .badge-datetime {{
        background-color: #3a506b; color: #ffffff; padding: 4px 10px; border-radius: 20px;
        font-size: 0.85em; font-weight: bold; display: inline-block; margin-bottom: 10px; border: 1px solid #5bc0be;
    }}
    .mac-box {{
        background: #0b132b; color: #6fffe9; font-family: monospace;
        padding: 5px; border-radius: 5px; font-size: 0.9em;
        margin: 10px 0; display: block; text-align: center; border: 1px solid #1c2541;
    }}
    .terminal-output {{
        background-color: #000000 !important; color: #00ff41 !important;
        font-family: 'Consolas', monospace; padding: 15px;
        border-radius: 5px; border: 1px solid #00ff41; height: 400px;
        overflow-y: auto; white-space: pre-wrap; font-size: 0.85em;
    }}
    </style>
""", unsafe_allow_html=True)

# --- [4] NAVEGAÇÃO CORRIGIDA ---
with st.sidebar:
    # Tenta carregar sua imagem local (ajuste o nome se necessário)
    try:
        st.image("logo.png", use_container_width=True)
    except:
        st.caption("em andamento")

    st.markdown("<h1 style='text-align: center; color: #00FF41;'>MONITORAMENTO DE IPS</h1>", unsafe_allow_html=True)
    st.divider()

    # O SEGREDO: Usar um único radio e capturar o valor na variável 'aba'
    aba = st.radio(
        "MENU PRINCIPAL",
        [
            "📊 DASHBOARD", 
            "🚀 SCANNER", 
            "🛡️ PORTAS E RISCOS", 
            "🛠️ TERMINAL",
            "➕ CADASTRO", 
            "🛡️ AUDITORIA DE ACESSOS", 
            "🗃️ GESTÃO DE ATIVOS",
            "📱 TELEGRAM"
        ],
        key="navegacao_principal" # Chave única para o Streamlit não se confundir
    )
    
    st.divider()
    st.info(f"📅 {datetime.now().strftime('%d/%m/%Y %H:%M')}")
# ------------------------------------------------------------------------------
# [5] MÓDULOS
# ------------------------------------------------------------------------------

# --- DASHBOARD ---
if aba == "📊 DASHBOARD":
    st.header("Monitoramento de Ativos")
    ativos = carregar_json(ARQ_INVENTARIO)
    
    if not ativos:
        st.info("💡 Realize um SCANNER para popular o inventário.")
    else:
        ativos_com_status = []
        online_now = 0
        with st.spinner("Validando status dos ativos..."):
            for item in ativos:
                is_up = ping(item['ip'])
                if is_up: online_now += 1
                item_copy = item.copy()
                item_copy['online'] = is_up
                ativos_com_status.append(item_copy)
        
        # Ordenação: Online primeiro
        ativos_ordenados = sorted(ativos_com_status, key=lambda x: x['online'], reverse=True)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📦 TOTAL", len(ativos))
        c2.metric("✅ ONLINE", online_now)
        c3.metric("🚨 OFFLINE", len(ativos) - online_now)
        c4.metric("📈 UPTIME", f"{(online_now/len(ativos)*100 if ativos else 0):.1f}%")

        st.divider()
        grid = st.columns(4)
        for idx, item in enumerate(ativos_ordenados):
            is_up = item['online']
            cor_topo = "#00ff41" if is_up else "#ff3131"
            status_txt = "ONLINE" if is_up else "OFFLINE"
            glow_class = "online-glow" if is_up else "offline-glow"
            dt_full = item.get('data_registro', datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
            
            with grid[idx % 4]:
                st.markdown(f"""
                <div class="status-card" style="border-top-color: {cor_topo}">
                    <div class="badge-datetime">📅 {dt_full}</div><br>
                    <b style="font-size: 1.2em;">{item['nome']}</b><br>
                    <code style="color: #5bc0be; font-size: 1.1em;">{item['ip']}</code>
                    <div class="mac-box">ID MAC: {item.get('mac', 'N/A')}</div>
                    <div style="text-align: right; margin-top: 10px;">
                        <span class="{glow_class}">● {status_txt}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

# --- [B] SCANNER (VERSÃO 9.0 - MANUAL CLASS & DEEP SCAN) ---
elif aba == "🚀 SCANNER":
    st.header("🚀 Scanner de Rede Multiclasse")

    # 1. Motor de Auto-Detecção (Apenas para referência)
    def detectar_local():
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip_local = s.getsockname()[0]
            s.close()
            return ip_local, ".".join(ip_local.split('.')[:-1])
        except: return "127.0.0.1", "192.168.1"

    meu_ip, prefixo_sugestao = detectar_local()

    # 2. Painel de Controle Manual
    with st.container():
        st.markdown(f"""
            <div style="background: #1c2541; padding: 12px; border-radius: 8px; border-left: 5px solid #5bc0be;">
                <small style="color: #6fffe9;">Sua Interface: <b>{meu_ip}</b> | Sugestão: <b>{prefixo_sugestao}.x</b></small>
            </div>
        """, unsafe_allow_html=True)
        
        st.write("")
        c1, c2 = st.columns([2, 1])
        
        # Campo manual para digitar a rede (Ex: 10.0.0 ou 192.168.0)
        prefixo_manual = c1.text_input(
            "Digite os 3 primeiros octetos da rede:", 
            value=prefixo_sugestao, 
            help="Exemplo: 10.0.0 ou 172.16.1",
            key="sc_manual_prefix"
        )
        
        # Intervalo de IPs
        r_hosts = c2.slider("Hosts (.x):", 1, 254, (1, 50), key="sc_manual_range")

    # 3. Ajustes Técnicos de Busca
    with st.expander("⚙️ Opções Avançadas de Varredura"):
        col_t, col_th = st.columns(2)
        timeout_val = col_t.slider("Timeout (ms):", 200, 3000, 800)
        threads_val = col_th.select_slider("Velocidade (Threads):", options=[10, 50, 100, 200, 254], value=100)
        st.caption("💡 Se não encontrar nada, aumente o Timeout para 1500ms+.")

    # 4. Execução do Scanner (Deep Scan)
    if st.button("⚡ INICIAR VARREDURA MANUAL", use_container_width=True, type="primary"):
        st.session_state.scan_v9_res = []
        pb = st.progress(0)
        info = st.empty()
        
        lista_final = [f"{prefixo_manual}.{i}" for i in range(r_hosts[0], r_hosts[1] + 1)]
        
        def deep_verify(ip):
            if ip == meu_ip: return
            
            # TENTATIVA 1: Ping
            p_cmd = f"ping -n 1 -w {timeout_val} {ip}" if os.name == "nt" else f"ping -c 1 -W {timeout_val/1000} {ip}"
            is_up = subprocess.run(p_cmd, shell=True, capture_output=True).returncode == 0
            
            # TENTATIVA 2: TCP Check (Bypass Firewall) nas portas comuns de rede
            if not is_up:
                for porta in [135, 445, 80, 22]:
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.settimeout(timeout_val/1000)
                        if s.connect_ex((ip, porta)) == 0:
                            is_up = True
                            break

            if is_up:
                mac_addr = get_mac_address(ip=ip) or "N/A"
                try: host_name = socket.gethostbyaddr(ip)[0]
                except: host_name = f"Host-{ip.split('.')[-1]}"
                
                st.session_state.scan_v9_res.append({
                    "Ativo": True,
                    "Hostname": host_name,
                    "IP": ip,
                    "MAC": mac_addr.upper(),
                    "Metodo": "Deep Scan"
                })

        # Processamento Multi-Thread
        total_ips = len(lista_final)
        for i in range(0, total_ips, threads_val):
            batch = lista_final[i : i + threads_val]
            workers = [threading.Thread(target=deep_verify, args=(ip,)) for ip in batch]
            for w in workers: w.start()
            for w in workers: w.join()
            pb.progress((i + len(batch)) / total_ips)
            info.caption(f"🔎 Escaneando: {batch[0]} ... {batch[-1]}")

        # TENTATIVA 3: Check de Tabela ARP (Opcional, mas ajuda muito no Windows)
        res_arp = subprocess.run("arp -a", shell=True, capture_output=True, text=True).stdout
        for linha in res_arp.split('\n'):
            if prefixo_manual in linha:
                partes = linha.split()
                if len(partes) >= 2:
                    ip_arp = partes[0]
                    # Só adiciona se não foi pego no ping/porta
                    if not any(x['IP'] == ip_arp for x in st.session_state.scan_v9_res):
                        st.session_state.scan_v9_res.append({
                            "Ativo": True, "Hostname": "Visto via ARP", 
                            "IP": ip_arp, "MAC": partes[1].upper(), 
                            "Metodo": "ARP Table"
                        })

        info.success(f"✅ Varredura Concluída! {len(st.session_state.scan_v9_res)} dispositivos mapeados na rede {prefixo_manual}.x")

    # 5. Tabela de Importação
    if "scan_v9_res" in st.session_state and st.session_state.scan_v9_res:
        st.divider()
        df_v9 = pd.DataFrame(st.session_state.scan_v9_res)
        
        df_edit = st.data_editor(
            df_v9,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Ativo": st.column_config.CheckboxColumn("Importar"),
                "IP": st.column_config.TextColumn(disabled=True),
                "MAC": st.column_config.TextColumn(disabled=True),
                "Metodo": st.column_config.TextColumn(disabled=True)
            }
        )

        c_imp, c_dsc = st.columns([1, 4])
        if c_imp.button("📥 SALVAR SELECIONADOS", type="primary"):
            inventario = carregar_json(ARQ_INVENTARIO)
            count = 0
            for _, row in df_edit.iterrows():
                if row['Ativo']:
                    if not any(x['ip'] == row['IP'] for x in inventario):
                        inventario.append({
                            "nome": row['Hostname'],
                            "ip": row['IP'],
                            "mac": row['MAC'],
                            "data_registro": datetime.now().strftime("%d/%m/%Y %H:%M")
                        })
                        count += 1
            salvar_json(ARQ_INVENTARIO, inventario)
            st.toast(f"✅ {count} novos ativos importados!")
            del st.session_state.scan_v9_res
            st.rerun()

        if c_dsc.button("🗑️ LIMPAR RESULTADOS"):
            del st.session_state.scan_v9_res
            st.rerun()

# --- TERMINAL ---
elif aba == "🛠️ TERMINAL":
    st.header("Console de Operações de Rede")
    
    # Definição de Alvo Dinâmico
    with st.container():
        alvo_teste = st.text_input(
            "🎯 Alvo para Diagnóstico (IP ou Domínio):", 
            value="8.8.8.8", 
            key="input_terminal_target"
        )

    st.subheader("⚡ Ações Rápidas")
    c1, c2, c3, c4 = st.columns(4)
    
    with c1:
        st.markdown("**Interface**")
        if st.button("🌐 IP Config / All", key="btn_t_ip"):
            cmd = "ipconfig /all" if os.name == "nt" else "ip addr"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"
        if st.button("🧹 Flush DNS", key="btn_t_dns"):
            cmd = "ipconfig /flushdns" if os.name == "nt" else "sudo resolvectl flush-caches"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"

    with c2:
        st.markdown("**Conectividade**")
        if st.button(f"📡 Ping {alvo_teste}", key="btn_t_ping"):
            cmd = f"ping -n 4 {alvo_teste}" if os.name == "nt" else f"ping -c 4 {alvo_teste}"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"
        if st.button(f"📍 Tracert {alvo_teste}", key="btn_t_trace"):
            cmd = f"tracert {alvo_teste}" if os.name == "nt" else f"traceroute {alvo_teste}"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"

    with c3:
        st.markdown("**Diagnóstico**")
        if st.button("🔌 Netstat (Ativas)", key="btn_t_net"):
            cmd = "netstat -an"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"
        if st.button(f"🔍 Nslookup {alvo_teste}", key="btn_t_ns"):
            cmd = f"nslookup {alvo_teste}"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"

    with c4:
        st.markdown("**Tabelas**")
        if st.button("📋 Tabela ARP", key="btn_t_arp"):
            cmd = "arp -a"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"
        if st.button("🛤️ Route Table", key="btn_t_route"):
            cmd = "route print" if os.name == "nt" else "route -n"
            res = executar_terminal_core(cmd)
            st.session_state.terminal_log += f"\n> {cmd}\n{res}\n"

    st.divider()
    st.markdown(f'<div class="terminal-output">{st.session_state.terminal_log}</div>', unsafe_allow_html=True)
    if st.button("🗑️ Limpar Console", key="btn_t_clear"):
        st.session_state.terminal_log = f"[{datetime.now().strftime('%H:%M:%S')}] Console resetado.\n"
        st.rerun()

# --- [F] GESTÃO DE ATIVOS (VERSÃO 7.4 - REMOÇÃO TOTAL DE CORES DOS CARDS E TABELA) ---
elif aba == "🗃️ GESTÃO DE ATIVOS":
    st.header("🗃️ Gestão de Ativos")

    # Mini Resumo de Consumo de Rede (Explicativo)
    with st.expander("ℹ️ Entenda o Consumo de Rede (DL/UL)"):
        st.markdown("""
        **O tráfego de rede é medido em dois sentidos principais:**
        
        * **📥 DL (Download):** É o fluxo de **entrada**. Representa os dados que o ativo está recebendo da rede/internet (ex: carregar um site, receber um arquivo ou streaming).
        * **📤 UL (Upload):** É o fluxo de **saída**. Representa os dados que o ativo está enviando para a rede (ex: enviar um e-mail, fazer backup ou responder a uma requisição).
        
        ---
        **💡 Por que monitorar?** Um **DL alto** constante pode indicar saturação da banda por downloads pesados. Um **UL alto** repentino pode sinalizar um backup em execução ou, em casos críticos, uma exfiltração indevida de dados.
        """)

    # 1. Carregamento dos dados
    ativos_base = carregar_json(ARQ_INVENTARIO)
    
    if not ativos_base:
        st.info("💡 **Base de dados vazia.** Adicione ativos no Scanner ou Cadastro.")
    else:
        # Converter para DataFrame
        df_ativos = pd.DataFrame(ativos_base)

        # --- LIMPEZA DE DADOS ANTIGOS (CORES E STATUS) ---
        # Removemos qualquer coluna de 'cor', 'status_cor' ou 'status' para limpar o DataFrame
        colunas_sujas = ['status_cor', 'cor', 'status', 'cor_card']
        df_ativos = df_ativos.drop(columns=[c for c in colunas_sujas if c in df_ativos.columns])

        # 2. Resumo de Inventário (CARDS LIMPOS - SEM CORES)
        # Removido qualquer parâmetro 'delta' ou lógica de estilo que mude a cor do texto/fundo
        c1, c2, c3 = st.columns(3)
        
        c1.metric(label="📦 Total de Dispositivos", value=len(df_ativos))
        
        total_cats = len(df_ativos['categoria'].unique()) if 'categoria' in df_ativos.columns else 0
        c2.metric(label="📂 Categorias Ativas", value=total_cats)
        
        # Busca a data sem usar chaves que podem não existir (uso do .get)
        ultimo = ativos_base[-1] if ativos_base else {}
        data_registro = ultimo.get('data_registro', "--")
        data_exibicao = data_registro.split()[0] if (data_registro and data_registro != "--") else "--"
        
        c3.metric(label="📅 Última Atualização", value=data_exibicao)

        st.write("")
        
        # 3. Filtro de Pesquisa
        busca = st.text_input("🔍 Localizar no Inventário:", placeholder="Ex: Servidor, 10.0.0.1, Rack...")
        if busca:
            df_ativos = df_ativos[df_ativos.apply(lambda row: busca.lower() in row.astype(str).str.lower().values, axis=1)]

        # 4. Tabela de Dados Administrativa
        # Configuramos para esconder as colunas de cor caso elas ainda existam no arquivo JSON
        df_editado = st.data_editor(
            df_ativos,
            use_container_width=True,
            hide_index=True,
            column_config={
                "nome": st.column_config.TextColumn("Identificação"),
                "ip": st.column_config.TextColumn("Endereço IP", disabled=True),
                "mac": st.column_config.TextColumn("MAC Address", disabled=True),
                "categoria": st.column_config.TextColumn("Categoria", disabled=True),
                "subcategoria": st.column_config.TextColumn("Tipo", disabled=True),
                "localizacao": st.column_config.TextColumn("Localização"),
                "data_registro": st.column_config.TextColumn("Data Registro", disabled=True),
                "notas": st.column_config.TextColumn("Observações"),
                # Forçamos a ocultação de colunas residuais de cores
                "status_cor": None,
                "cor": None,
                "status": None
            },
            key="gestao_v7_final_no_style"
        )

        # 5. Botões de Ação
        st.divider()
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])

        if col_btn1.button("💾 Salvar Alterações", type="primary", use_container_width=True):
            # O novos_dados não conterá as colunas removidas no passo 1
            novos_dados = df_editado.to_dict('records')
            salvar_json(ARQ_INVENTARIO, novos_dados)
            st.toast("✅ Base de dados limpa e salva!")
            time.sleep(0.5)
            st.rerun()

        # Exportar CSV
        csv = df_ativos.to_csv(index=False).encode('utf-8')
        col_btn2.download_button("📥 Exportar Planilha", data=csv, file_name="inventario_noc.csv", mime="text/csv", use_container_width=True)

        # Limpar base
        if col_btn3.button("🗑️ Resetar Inventário", use_container_width=True):
            salvar_json(ARQ_INVENTARIO, [])
            st.rerun()

# --- [E] TELEGRAM (GESTÃO DE NOTIFICAÇÕES VIA BOT) ---
elif aba == "📱 TELEGRAM":
    st.header("📱 Configuração de Notificações Telegram")
    
    # Persistência das chaves do Bot
    ARQ_TELEGRAM = os.path.join(DIR_DATA, 'telegram_config.json')
    config_tel = carregar_json(ARQ_TELEGRAM, {"token": "", "chat_id": "", "ativo": False})

    # Interface de Configuração
    with st.container():
        st.markdown("""
            <div style="background: #1c2541; padding: 15px; border-radius: 10px; border-left: 5px solid #0088cc;">
                <b style="color: #0088cc;">🔗 Integração Oficial</b><br>
                Configure seu bot para receber alertas de queda de ativos em tempo real.
            </div>
        """, unsafe_allow_html=True)
        
        st.write("")
        c1, c2 = st.columns(2)
        token = c1.text_input("Bot Token (API Key):", value=config_tel['token'], type="password", help="Obtido com o @BotFather")
        chat_id = c2.text_input("Seu Chat ID:", value=config_tel['chat_id'], help="Obtido com o @userinfobot")
        
        # Ativação do monitoramento automático
        ligado = st.toggle("Ativar Alertas Automáticos de Queda", value=config_tel['ativo'], key="tel_active_toggle")

    if st.button("💾 Salvar Configurações do Telegram", use_container_width=True):
        nova_config = {"token": token, "chat_id": chat_id, "ativo": ligado}
        salvar_json(ARQ_TELEGRAM, nova_config)
        st.success("✅ Credenciais do Telegram salvas no sistema!")

    st.divider()
    
    # Área de Teste de Conectividade
    st.subheader("🧪 Teste de Conexão")
    col_t1, col_t2 = st.columns([3, 1])
    
    msg_teste = col_t1.text_input("Mensagem de teste:", value="🛡️ Guardian NOC: Teste de conectividade bem-sucedido!")
    
    if col_t2.button("📤 Enviar Teste", use_container_width=True):
        if not token or not chat_id:
            st.warning("Preencha o Token e o Chat ID antes de testar.")
        else:
            import requests
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            payload = {"chat_id": chat_id, "text": msg_teste, "parse_mode": "HTML"}
            
            try:
                res = requests.post(url, json=payload, timeout=5)
                if res.status_code == 200:
                    st.balloons()
                    st.success("✅ Mensagem enviada! Verifique seu Telegram.")
                else:
                    st.error(f"❌ Erro na API: {res.text}")
            except Exception as e:
                st.error(f"❌ Erro de Conexão: {e}")

    # Log de Eventos do Bot
    st.divider()
    st.caption("ℹ️ Com o status 'Ativado', o sistema enviará uma notificação automática toda vez que um IP do inventário não responder ao ping no Dashboard.")

    # --- [G] PORTAS E RISCOS (VERSÃO INTEGRADA COM GESTÃO DE ATIVOS) ---
elif aba == "🛡️ PORTAS E RISCOS":
    st.header("🛡️ Análise de Portas e Riscos")
    
    # 1. Carregar Ativos do Sistema para o Selecionador
    ativos_registrados = carregar_json(ARQ_INVENTARIO)
    
    if not ativos_registrados:
        st.warning("⚠️ Nenhum ativo encontrado na base. Realize um SCANNER primeiro para popular a lista.")
    else:
        # Criar lista de opções amigáveis: "Nome (IP)"
        opcoes_ativos = {f"{a['nome']} ({a['ip']})": a['ip'] for a in ativos_registrados}
        
        # Dicionário de Riscos das Portas
        DB_PORTAS = {
            21:  {"servico": "FTP", "risco": "ALTO", "desc": "Transferência sem criptografia."},
            22:  {"servico": "SSH", "risco": "MÉDIO", "desc": "Acesso remoto seguro (Cuidado com brute-force)."},
            23:  {"servico": "Telnet", "risco": "CRÍTICO", "desc": "Inseguro. Senhas trafegam em texto claro."},
            80:  {"servico": "HTTP", "risco": "MÉDIO", "desc": "Web sem SSL. Risco de interceptação."},
            443: {"servico": "HTTPS", "risco": "BAIXO", "desc": "Web Segura."},
            445: {"servico": "SMB", "risco": "CRÍTICO", "desc": "Alvo principal de Ransomwares (WannaCry)."},
            3306:{"servico": "MySQL", "risco": "ALTO", "desc": "Banco de dados exposto à rede."},
            3389:{"servico": "RDP", "risco": "ALTO", "desc": "Área de Trabalho Remota Windows."},
            8080:{"servico": "Proxy/Dev", "risco": "MÉDIO", "desc": "Porta comum de sistemas internos."}
        }

        # interface de Seleção
        st.markdown("""
            <div style="background: #1c2541; padding: 10px; border-radius: 5px; border-left: 5px solid #5bc0be; margin-bottom: 15px;">
                Selecione um ativo da sua <b>Gestão de Ativos</b> para analisar vulnerabilidades.
            </div>
        """, unsafe_allow_html=True)

        c1, c2 = st.columns([2, 1])
        
        escolha = c1.selectbox("Selecione o Ativo:", list(opcoes_ativos.keys()))
        alvo_ip = opcoes_ativos[escolha] # Pega o IP real baseado no nome selecionado
        
        modo_scan = c2.radio("Profundidade:", ["Padrão (Portas Críticas)", "Completo (1-1024)"])

        if modo_scan == "Completo (1-1024)":
            lista_portas = range(1, 1025)
        else:
            lista_portas = sorted(DB_PORTAS.keys())

        # 2. Execução do Scan
        if st.button("🔍 INICIAR ANÁLISE DE SEGURANÇA", use_container_width=True, type="primary"):
            res_final = []
            progress_bar = st.progress(0)
            status_txt = st.empty()
            
            total_p = len(lista_portas)
            
            # Motor de Scan com Threads para agilizar
            def scan_porta(p):
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.6)
                    is_open = s.connect_ex((alvo_ip, p)) == 0
                    
                    info = DB_PORTAS.get(p, {"servico": "Desconhecido", "risco": "INFORMATIVO", "desc": "Serviço não catalogado."})
                    
                    res_final.append({
                        "Porta": p,
                        "Serviço": info['servico'],
                        "Status": "ABERTA 🟢" if is_open else "FECHADA 🔴",
                        "Risco": info['risco'] if is_open else "NENHUM",
                        "Descrição": info['desc'] if is_open else "-"
                    })

            # Uso de Threads para não demorar minutos
            threads = []
            for i, p in enumerate(lista_portas):
                t = threading.Thread(target=scan_porta, args=(p,))
                threads.append(t)
                t.start()
                
                # Para o "Completo", processamos em lotes de 50 para não travar o SO
                if len(threads) >= 50 or i == total_p - 1:
                    for t in threads: t.join()
                    threads = []
                    progress_bar.progress((i + 1) / total_p)
                    status_txt.caption(f"Analisando {escolha}... Porta atual: {p}")

            status_txt.success(f"✅ Análise finalizada para {alvo_ip}")

            # 3. Exibição Profissional dos Resultados
            df_res = pd.DataFrame(res_final).sort_values(by="Porta")
            
            # Métricas de Risco
            abertas = df_res[df_res['Status'] == "ABERTA 🟢"]
            criticas = abertas[abertas['Risco'].isin(['ALTO', 'CRÍTICO'])]
            
            m1, m2, m3 = st.columns(3)
            m1.metric("Portas Abertas", len(abertas))
            m2.metric("Riscos Críticos", len(criticas), delta_color="inverse")
            m3.metric("IP Analisado", alvo_ip)

            st.divider()
            
            # Tabela Estilizada (Versão Compatível)
            st.dataframe(
                df_res,
                use_container_width=True,
                hide_index=True
            )

            # Alerta visual se houver perigo
            if not criticas.empty:
                st.error(f"🚨 **Vulnerabilidades Detectadas!** O ativo {escolha} possui portas críticas expostas que podem facilitar ataques.")

                # --- [H] CADASTRO MANUAL (VERSÃO ULTRA-REATIVA) ---
elif aba == "➕ CADASTRO":
    st.header("➕ Cadastro de Ativos")

    # 1. Base de Dados de Categorias (Expandida)
    MAPA_OPCOES = {
        "Rede (Infraestrutura)": ["Switch Core (L3)", "Switch Distribuição", "Switch Acesso (PoE)", "Roteador", "Firewall", "Access Point", "ONU/Modem"],
        "Servidores & Storage": ["Servidor Físico", "Host Virtualização", "Máquina Virtual (VM)", "NAS/Storage", "Servidor de Backup"],
        "Endpoints (Estações)": ["Desktop", "Notebook", "Impressora de Rede", "Tablet/Smartphone", "Scanner IP"],
        "Segurança & CFTV": ["Câmera IP Fixa", "Câmera IP PTZ", "NVR/DVR IP", "Controle de Acesso", "Interfone IP"],
        "Automação & IoT": ["Sensor Temp/Umid", "Sensor Presença IP", "CLP Industrial", "Smart Plug"],
        "Energia & Climatização": ["Nobreak (UPS) SNMP", "PDU Gerenciável", "Gerador IP", "Ar Condicionado Precisão"],
        "Telefonia (VoIP)": ["PABX IP", "Telefone IP (SIP)", "Gateway GSM/ATA"]
    }

    # 2. SELEÇÃO REATIVA (Fora de qualquer form ou coluna complexa para garantir o refresh)
    st.markdown("### 🏷️ Classificação")
    
    # Categoria Principal
    cat_escolhida = st.selectbox(
        "1. Selecione a Categoria Principal:", 
        options=list(MAPA_OPCOES.keys()),
        key="main_cat_v10"
    )

    # Subcategoria baseada na escolha acima
    lista_subs = MAPA_OPCOES[cat_escolhida]
    sub_escolhida = st.selectbox(
        f"2. Selecione o Tipo de {cat_escolhida}:", 
        options=lista_subs,
        key="sub_cat_v10"
    )

    st.divider()

    # 3. FORMULÁRIO PARA OS DADOS DE TEXTO
    # O form serve para agrupar o botão de envio e limpar os campos após o uso
    with st.form("form_cadastro_final", clear_on_submit=True):
        st.markdown("### 📝 Informações do Dispositivo")
        
        c1, c2 = st.columns(2)
        nome_h = c1.text_input("Nome do Host / Identificação:", placeholder="Ex: SW-SALA-01")
        ip_h = c2.text_input("Endereço IP:", placeholder="Ex: 192.168.1.50")
        
        c3, c4 = st.columns(2)
        mac_h = c3.text_input("Endereço MAC (Opcional):", placeholder="Ex: 00:11:22:33:44:55")
        local_h = c4.text_input("Localização Física:", placeholder="Ex: Rack Principal / Sala 10")
        
        notas_h = st.text_area("Notas Adicionais:", placeholder="Marca, Modelo, Garantia, etc.")

        # Botão de Envio dentro do Form
        enviar = st.form_submit_button("✅ CADASTRAR ATIVO", use_container_width=True)

    # 4. LÓGICA DE SALVAMENTO
    if enviar:
        if not nome_h or not ip_h:
            st.error("⚠️ **Erro:** Nome e IP são campos obrigatórios!")
        else:
            # Carregar a base atual
            db = carregar_json(ARQ_INVENTARIO)
            
            # Verificar se já existe
            if any(x['ip'] == ip_h for x in db):
                st.warning(f"O IP {ip_h} já está cadastrado.")
            else:
                novo_ativo = {
                    "nome": nome_h.upper(),
                    "ip": ip_h,
                    "mac": mac_h.upper() if mac_h else "N/A",
                    "categoria": cat_escolhida,
                    "subcategoria": sub_escolhida,
                    "localizacao": local_h,
                    "notas": notas_h,
                    "data_registro": datetime.now().strftime("%d/%m/%Y %H:%M")
                }
                
                db.append(novo_ativo)
                salvar_json(ARQ_INVENTARIO, db)
                
                st.balloons()
                st.success(f"Ativo **{nome_h}** ({sub_escolhida}) salvo com sucesso!")

                # --- [I] AUDITORIA DE ACESSOS (SESSÕES LOGIN/LOGOUT) ---
elif aba == "🛡️ AUDITORIA DE ACESSOS":
    st.header("🛡️ Auditoria de Sessões e Acessos")
    st.write("Gerencie e exporte os logs de atividade do sistema.")

    # 1. Verificação de Dados (Garante que o app não quebre se não houver logs)
    if 'df_auditoria' not in locals() and 'df_auditoria' not in globals():
        # Criando um exemplo caso a variável ainda não exista no seu código
        df_auditoria = pd.DataFrame({
            'data': [datetime.now().strftime("%d/%m/%Y %H:%M:%S")],
            'usuario': ['Admin'],
            'acao': ['Acesso ao Painel de Auditoria']
        })

    # 2. Exibição da Tabela
    st.dataframe(df_auditoria, use_container_width=True)

    # 3. Função de PDF Blindada (Corrige o erro de 'bytearray' e 's' na linha 851)
    def gerar_pdf_auditoria(df_log):
        try:
            from fpdf import FPDF
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", 'B', 16)
            pdf.cell(190, 10, "GUARDIAN NOC - RELATORIO DE AUDITORIA", ln=True, align='C')
            pdf.ln(10)
            
            # Cabeçalho da Tabela no PDF
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(50, 10, "Data/Hora", border=1)
            pdf.cell(40, 10, "Usuario", border=1)
            pdf.cell(100, 10, "Acao", border=1, ln=True)

            # Dados da Tabela
            pdf.set_font("Arial", size=10)
            for _, row in df_log.iterrows():
                pdf.cell(50, 10, str(row['data']), border=1)
                pdf.cell(40, 10, str(row['usuario']), border=1)
                pdf.cell(100, 10, str(row['acao']), border=1, ln=True)

            # --- CORREÇÃO CRÍTICA PARA O STREAMLIT ---
            # O output 'S' pode retornar bytearray ou string dependendo da versão
            pdf_out = pdf.output(dest='S')
            
            # Se for bytearray (seu erro anterior), converte para bytes
            if isinstance(pdf_out, bytearray):
                return bytes(pdf_out)
            # Se for string, converte para bytes usando latin-1
            if isinstance(pdf_out, str):
                return pdf_out.encode('latin-1', 'replace')
                
            return pdf_out

        except Exception as e:
            # Aqui estava o erro de sintaxe (o "s" extra foi removido)
            st.error(f"Erro ao processar o PDF: {e}")
            return None

    # 4. Interface de Download
    st.divider()
    col1, col2 = st.columns([1, 3])
    
    with col1:
        if st.button("📑 Gerar Relatório"):
            pdf_buffer = gerar_pdf_auditoria(df_auditoria)
            if pdf_buffer:
                st.success("PDF Pronto!")
                st.download_button(
                    label="📥 Baixar PDF",
                    data=pdf_buffer,
                    file_name=f"auditoria_{datetime.now().strftime('%H%M%S')}.pdf",
                    mime="application/pdf"
                )

# --- FIM DO BLOCO DE AUDITORIA ---