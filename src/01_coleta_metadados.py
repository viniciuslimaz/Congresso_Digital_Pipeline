import pandas as pd
import os
import glob
import yt_dlp
from tqdm import tqdm

# ==============================================================================
# ⚙️ CONFIGURAÇÃO
# ==============================================================================
# Caminhos relativos (sobe um nível com '..' para sair do 'src')
ARQUIVO_ALVOS = os.path.join("..", "data", "ALVOS_DEFINITIVOS.csv")
PASTA_DESTINO = os.path.join("..", "data", "raw", "Coleta_YouTube_Bruta")

def carregar_csv_robusto(caminho):
    """Tenta ler o CSV com diferentes codificações e separadores"""
    encodings = ['utf-8-sig', 'cp1252', 'latin1']
    separadores = [';', ',']
    
    for enc in encodings:
        for sep in separadores:
            try:
                df = pd.read_csv(caminho, sep=sep, encoding=enc, on_bad_lines='skip')
                if df.shape[1] > 1: return df
            except: continue
    raise ValueError(f"❌ Não foi possível ler o arquivo: {caminho}")

def executar_coleta_metadados():
    print("🚜 [HARVESTER] INICIANDO COLETA MASSIVA (VIDEOS + SHORTS + LIVES)...")
    
    # 1. Carrega Alvos
    if not os.path.exists(ARQUIVO_ALVOS):
        print(f"❌ Erro: Arquivo de alvos não encontrado em: {ARQUIVO_ALVOS}")
        print("   Por favor, copie o 'ALVOS_DEFINITIVOS.csv' para a pasta 'data'.")
        return

    try:
        df_alvos = carregar_csv_robusto(ARQUIVO_ALVOS)
    except Exception as e:
        print(e); return

    # Normaliza colunas
    df_alvos.columns = [c.strip().lower() for c in df_alvos.columns]
    print(f"   📋 Alvos carregados: {len(df_alvos)} canais.")
    
    # Configuração yt-dlp (Modo Rápido / Flat)
    ydl_opts = {
        'extract_flat': True,
        'quiet': True,
        'ignoreerrors': True,
        'sleep_interval_requests': 0.2, 
    }

    ABAS = ['videos', 'shorts', 'streams']

    for idx, row in tqdm(df_alvos.iterrows(), total=len(df_alvos), desc="Varrendo Canais"):
        nome = str(row.get('autor_nome', '')).strip()
        partido = str(row.get('partido', '')).strip()
        channel_id = str(row.get('channel_id', '')).strip()
        
        if not channel_id.startswith('UC'): continue
        
        # Cria pasta do deputado
        pasta_deputado = os.path.join(PASTA_DESTINO, f"{nome}_{partido}")
        os.makedirs(pasta_deputado, exist_ok=True)
        
        # Se já tem arquivo CSV lá dentro, pula (Incremental)
        if len(glob.glob(os.path.join(pasta_deputado, "*.csv"))) > 0:
            continue

        videos_coletados = []
        ids_vistos = set()
        
        for aba in ABAS:
            url_aba = f"https://www.youtube.com/channel/{channel_id}/{aba}"
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    res = ydl.extract_info(url_aba, download=False)
                    
                    if not res or 'entries' not in res: continue
                    
                    for video in res['entries']:
                        if not video: continue
                        
                        vid_id = video.get('id')
                        if not vid_id or vid_id in ids_vistos: continue
                        
                        # Define tipo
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
                            'data_coleta': 'PENDENTE', 
                            'transcricao': '',
                            'status_transcricao': 'PENDENTE'
                        })
                        ids_vistos.add(vid_id)
            except: pass 

        # Salva Resultado
        if videos_coletados:
            df_videos = pd.DataFrame(videos_coletados)
            nome_arq = f"yt_{nome.replace(' ', '_')}_COMPLETO.csv"
            caminho_final = os.path.join(pasta_deputado, nome_arq)
            df_videos.to_csv(caminho_final, sep=';', index=False, encoding='utf-8-sig')

    print(f"\n✅ COLETA CONCLUÍDA! Arquivos salvos em: {PASTA_DESTINO}")

if __name__ == "__main__":
    executar_coleta_metadados()