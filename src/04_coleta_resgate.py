# -*- coding: utf-8 -*-
"""
Módulo: 04_coleta_resgate.py
Descrição: 
    Script auxiliar para coleta cirúrgica de metadados do YouTube.
    Utilizado para "resgatar" canais que falharam na coleta massiva ou 
    que foram adicionados posteriormente ao escopo do projeto.
    
    Este script varre as abas 'videos', 'shorts' e 'streams' e gera
    arquivos CSV compatíveis com a esteira de transcrição.

Autor: Vinicius Lima
Projeto: Congresso Digital Pipeline
"""

import pandas as pd
import os
import yt_dlp

# ==============================================================================
# 🎯 CONFIGURAÇÃO DO RESGATE (INPUT MANUAL)
# ==============================================================================
# Lista de deputados para coleta prioritária/corretiva.
# Estrutura: Nome, Partido, ID do Canal (Começado em 'UC')
ALVOS_RESGATE = [
    {
        "nome": "Carla Zambelli", 
        "partido": "PL", 
        "id": "UCX9VzlP1DyeasSivEr9Eddw"
    },
    {
        "nome": "Zé Silva", 
        "partido": "SOLIDARIEDADE", 
        "id": "UCLBMl9WoMH_cOLi9dlisoCw"
    },
    {
        "nome": "Paulo Pimenta", 
        "partido": "PT", 
        "id": "UC9dBF5Mxf5pMAc7fXdEi8AQ"
    },
]

# Caminho relativo para salvar os dados brutos (Raw Data)
# O uso de '..' volta um nível para sair da pasta 'src'
PASTA_DESTINO = os.path.join("..", "data", "raw", "Coleta_YouTube_Bruta")


def executar_resgate():
    """
    Executa a coleta de metadados apenas para os canais listados em ALVOS_RESGATE.
    Não aplica filtros de data nesta etapa (coleta integral).
    """
    print("🚑 [RESCUE] INICIANDO OPERAÇÃO DE RESGATE (COLETA CIRÚRGICA)...")
    
    # Configurações do yt-dlp otimizadas para velocidade (apenas metadados)
    ydl_opts = {
        'extract_flat': True,         # Não baixa o vídeo, apenas extrai infos
        'quiet': False,               # Mantém logs visíveis para monitoramento
        'ignoreerrors': True,         # Continua mesmo se encontrar vídeos privados
        'sleep_interval_requests': 1, # Delay para evitar bloqueio de IP (429 Too Many Requests)
        'no_warnings': True,
    }

    # Abas a serem verificadas para garantir cobertura total
    ABAS = ['videos', 'shorts', 'streams']

    for alvo in ALVOS_RESGATE:
        nome = alvo['nome']
        partido = alvo['partido']
        channel_id = alvo['id']
        
        print(f"\n🎣 Pescando dados de: {nome} ({partido})...")
        print(f"   🆔 ID do Canal: {channel_id}")
        
        # Cria a estrutura de pastas: data/raw/Coleta_YouTube_Bruta/Nome_Partido
        pasta_deputado = os.path.join(PASTA_DESTINO, f"{nome}_{partido}")
        os.makedirs(pasta_deputado, exist_ok=True)
        
        videos_coletados = []
        ids_vistos = set()
        
        for aba in ABAS:
            url_aba = f"https://www.youtube.com/channel/{channel_id}/{aba}"
            print(f"   ↳ Verificando aba: {aba.upper()}...")
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    res = ydl.extract_info(url_aba, download=False)
                    
                    # Verifica se o retorno é válido
                    if not res or 'entries' not in res:
                        continue
                    
                    for video in res['entries']:
                        if not video: continue
                        
                        vid_id = video.get('id')
                        
                        # Evita duplicatas se o vídeo aparecer em mais de uma aba
                        if not vid_id or vid_id in ids_vistos: 
                            continue
                        
                        # Classifica o tipo de conteúdo baseado na aba de origem
                        tipo_conteudo = 'Video'
                        if aba == 'shorts': tipo_conteudo = 'Shorts'
                        elif aba == 'streams': tipo_conteudo = 'Live'
                        
                        videos_coletados.append({
                            'video_id': vid_id,
                            'titulo': video.get('title', ''),
                            'autor_nome': nome,
                            'partido': partido,
                            'tipo': tipo_conteudo,
                            'aba_origem': aba,
                            'data_coleta': 'PENDENTE', # Será preenchido na etapa de transcrição
                            'transcricao': '',
                            'status_transcricao': 'PENDENTE'
                        })
                        ids_vistos.add(vid_id)
                        
            except Exception as e:
                print(f"   ⚠️ Erro ao processar aba {aba}: {e}")

        # Salva o arquivo consolidado apenas se houver dados
        if videos_coletados:
            df_videos = pd.DataFrame(videos_coletados)
            
            # Nome do arquivo padronizado: yt_Nome_Completo.csv
            nome_arq = f"yt_{nome.replace(' ', '_')}_COMPLETO.csv"
            caminho_final = os.path.join(pasta_deputado, nome_arq)
            
            # utf-8-sig garante que acentos funcionem no Excel
            df_videos.to_csv(caminho_final, sep=';', index=False, encoding='utf-8-sig')
            
            print(f"   ✅ SUCESSO! {len(df_videos)} vídeos indexados e salvos.")
            print(f"      📂 Arquivo: {caminho_final}")
        else:
            print(f"   ❌ AVISO: Nenhum vídeo encontrado para {nome}. Verifique o ID.")

    print("\n🏁 OPERAÇÃO DE RESGATE CONCLUÍDA.")

if __name__ == "__main__":
    executar_resgate()