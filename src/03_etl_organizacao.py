import pandas as pd
import os
import glob
from tqdm import tqdm
import shutil

# ==============================================================================
# ⚙️ CONFIGURAÇÃO
# ==============================================================================
PASTA_ORIGEM = os.path.join("..", "data", "raw", "Coleta_YouTube_Transcrita")
PASTA_DESTINO = os.path.join("..", "data", "processed", "DADOS_PRONTOS_PARQUET")

def executar_etl():
    print("🚀 [ETL] INICIANDO PIPELINE DE ORGANIZAÇÃO E OTIMIZAÇÃO...")
    
    # Limpa destino para garantir integridade
    if os.path.exists(PASTA_DESTINO):
        try: shutil.rmtree(PASTA_DESTINO)
        except: pass
    
    arquivos = glob.glob(os.path.join(PASTA_ORIGEM, "**", "*_COMPLETO.csv"), recursive=True)
    print(f"   📂 Arquivos brutos encontrados: {len(arquivos)}")
    
    sucesso = 0
    
    for arq in tqdm(arquivos, desc="Processando ETL"):
        try:
            # 1. Leitura
            try:
                df = pd.read_csv(arq, sep=';', encoding='utf-8-sig', dtype=str, on_bad_lines='skip')
            except:
                df = pd.read_csv(arq, sep=';', encoding='cp1252', dtype=str, on_bad_lines='skip')
            
            if df.empty or 'ano_real' not in df.columns: continue
            
            # 2. Tratamento Anti-Duplicidade (Prioriza o último registro)
            df = df.drop_duplicates(subset=['video_id'], keep='last')
            
            # Filtra apenas os que deram certo
            df = df[df['status_transcricao'] == 'OK']
            
            if df.empty: continue

            # 3. Normalização de Tipos
            cols_str = ['video_id', 'titulo', 'autor_nome', 'partido', 'transcricao', 'tipo']
            for c in cols_str:
                if c in df.columns: df[c] = df[c].astype(str)
                
            nome_autor = str(df['autor_nome'].iloc[0]).strip().replace(' ', '_')
            partido_real = str(df['partido'].iloc[0]).strip().upper()

            # 4. Particionamento (Hive Partitioning)
            for ano, grupo in df.groupby('ano_real'):
                try:
                    ano_int = int(float(ano))
                    if ano_int < 2003 or ano_int > 2025: continue
                except: continue
                
                # Caminho: processed/DADOS_PRONTOS/partido=PL/ano=2024/arquivo.parquet
                pasta_final = os.path.join(PASTA_DESTINO, f"partido={partido_real}", f"ano={ano_int}")
                os.makedirs(pasta_final, exist_ok=True)
                
                nome_parquet = f"{nome_autor}.parquet"
                caminho_final = os.path.join(pasta_final, nome_parquet)
                
                # 5. Salva Comprimido
                grupo.to_parquet(caminho_final, index=False, compression='snappy')
                sucesso += 1
                
        except Exception as e:
            print(f"⚠️ Aviso em {os.path.basename(arq)}: {e}")

    print("\n✅ PIPELINE ETL CONCLUÍDO!")
    print(f"   📦 Arquivos Parquet gerados: {sucesso}")
    print(f"   📂 Local final: {PASTA_DESTINO}")
    print("   👉 Ação: Suba esta pasta 'DADOS_PRONTOS_PARQUET' para o Google Drive.")

if __name__ == "__main__":
    executar_etl()