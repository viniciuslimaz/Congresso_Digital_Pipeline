import pandas as pd
import os
import glob
import time
import requests
import yt_dlp
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
import random
from datetime import datetime

# ==============================================================================
# ⚙️ CONFIGURAÇÃO
# ==============================================================================
PASTA_ORIGEM = os.path.join("..", "data", "raw", "Coleta_YouTube_Bruta")
PASTA_DESTINO = os.path.join("..", "data", "raw", "Coleta_YouTube_Transcrida")

MAX_WORKERS = 5
ANO_LIMITE_INICIO = 2003
ANO_LIMITE_FIM = 2025

# Opções "Modo Android" (Camaleão)
YDL_OPTS = {
    'skip_download': True,
    'quiet': True,
    'no_warnings': True,
    'writesubtitles': False,     
    'writeautomaticsub': False,
    'ignoreerrors': True,
    'socket_timeout': 20,
    'extractor_args': {
        'youtube': {
            'player_client': ['android', 'web'], 
            'player_skip': ['configs', 'js'],
        }
    },
    'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
    }
}

def processar_video(video_data):
    """Obtém data real e legenda"""
    vid_id = video_data.get('video_id')
    if not vid_id: return "", "ERRO_ID", "", ""

    url_video = f"https://www.youtube.com/watch?v={vid_id}"
    
    try:
        time.sleep(random.uniform(0.5, 1.5))
        
        with yt_dlp.YoutubeDL(YDL_OPTS) as ydl:
            try:
                info = ydl.extract_info(url_video, download=False)
            except:
                return "", "VIDEO_REMOVIDO", "", ""

            if info is None: return "", "ERRO_INFO", "", ""

            # 1. Filtro de Data
            data_upload = info.get('upload_date')
            ano_real = 0
            data_fmt = ""
            
            if data_upload:
                try:
                    ano_real = int(data_upload[:4])
                    dt_obj = datetime.strptime(data_upload, "%Y%m%d")
                    data_fmt = dt_obj.strftime("%d/%m/%Y")
                    
                    if ano_real < ANO_LIMITE_INICIO or ano_real > ANO_LIMITE_FIM:
                        return "", "FORA_DO_PRAZO", data_fmt, ano_real
                except: pass

            # 2. Download Legenda
            subs = info.get('subtitles', {})
            auto_subs = info.get('automatic_captions', {})
            url_legenda = None
            
            # Tenta legendas disponíveis
            for lang in ['pt', 'pt-br', 'pt-BR']:
                if lang in subs:
                    for fmt in subs[lang]:
                        if fmt['ext'] == 'json3': url_legenda = fmt['url']; break
                if url_legenda: break
            
            if not url_legenda:
                for lang in ['pt', 'pt-br', 'pt-BR']:
                    if lang in auto_subs:
                        for fmt in auto_subs[lang]:
                            if fmt['ext'] == 'json3': url_legenda = fmt['url']; break
                    if url_legenda: break

            if url_legenda:
                try:
                    headers_req = {'User-Agent': YDL_OPTS['http_headers']['User-Agent']}
                    r = requests.get(url_legenda, headers=headers_req, timeout=10)
                    dados = r.json()
                    texto = []
                    for event in dados.get('events', []):
                        if 'segs' in event:
                            for seg in event['segs']:
                                if 'utf8' in seg: texto.append(seg['utf8'])
                    
                    transcricao_final = " ".join(texto).replace('\n', ' ')
                    return transcricao_final, "OK", data_fmt, ano_real
                except:
                    return "", "ERRO_DOWNLOAD_LEGENDA", data_fmt, ano_real
            
            return "", "SEM_LEGENDA", data_fmt, ano_real

    except Exception:
        return "", "ERRO_GERAL", "", ""

def executar_transcricao():
    print(f"🏭 [FACTORY] Iniciando transcrição com {MAX_WORKERS} threads...")
    
    arquivos_origem = glob.glob(os.path.join(PASTA_ORIGEM, "**", "*_COMPLETO.csv"), recursive=True)
    arquivos_origem.sort(key=os.path.getsize) # Menores primeiro

    print(f"📦 Processando {len(arquivos_origem)} canais.")

    for i, caminho_origem in enumerate(arquivos_origem):
        caminho_relativo = os.path.relpath(caminho_origem, PASTA_ORIGEM)
        caminho_destino = os.path.join(PASTA_DESTINO, caminho_relativo)
        
        os.makedirs(os.path.dirname(caminho_destino), exist_ok=True)
        
        if os.path.exists(caminho_destino):
            print(f"⏩ [{i+1}/{len(arquivos_origem)}] Já processado: {caminho_relativo}")
            continue

        try:
            try:
                df = pd.read_csv(caminho_origem, sep=';', encoding='utf-8-sig')
            except:
                df = pd.read_csv(caminho_origem, sep=';', encoding='cp1252')
            
            if df.empty: continue

            print(f"▶️ [{i+1}/{len(arquivos_origem)}] Processando: {os.path.basename(caminho_relativo)} ({len(df)} vídeos)...")

            novas_transcricoes = [""] * len(df)
            novos_status = ["PENDENTE"] * len(df)
            novas_datas = [""] * len(df)
            novos_anos = [0] * len(df)
            
            lista_videos = df.to_dict('records')

            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                future_to_idx = {executor.submit(processar_video, v): idx for idx, v in enumerate(lista_videos)}
                
                for future in tqdm(as_completed(future_to_idx), total=len(lista_videos), desc="   ↳ Baixando", leave=False):
                    idx = future_to_idx[future]
                    try:
                        txt, stt, dt, ano = future.result()
                        novas_transcricoes[idx] = txt
                        novos_status[idx] = stt
                        novas_datas[idx] = dt
                        novos_anos[idx] = ano
                    except Exception:
                        novos_status[idx] = "ERRO_THREAD"

            df['transcricao'] = novas_transcricoes
            df['status_transcricao'] = novos_status
            df['data_coleta'] = novas_datas
            df['ano_real'] = novos_anos

            df.to_csv(caminho_destino, sep=';', index=False, encoding='utf-8-sig')
            
        except Exception as e:
            print(f"❌ Erro crítico no arquivo {caminho_origem}: {e}")

    print("\n✅ TRANSCRIÇÃO ENCERRADA!")

if __name__ == "__main__":
    executar_transcricao()