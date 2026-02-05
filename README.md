# 🏛️ Digital Congress Pipeline: YouTube Data Engineering

## 📋 Sobre o Projeto
Este projeto desenvolveu uma infraestrutura completa de Engenharia de Dados para coletar, transcrever e estruturar a atividade digital do Congresso Nacional Brasileiro no YouTube. 

O objetivo foi criar um **Corpus Textual** robusto para análise de discurso político, cobrindo Vídeos Longos, Shorts e Lives.

## 🚀 Destaques Técnicos (Tech Stack)
* **Web Scraping Resiliente:** Coleta massiva de metadados de 430 canais (190k+ vídeos) utilizando `yt-dlp` com estratégias anti-bloqueio.
* **Emulação de Cliente (Android Mode):** Bypass de restrições da API do YouTube emulando requisições de dispositivos móveis para acesso a legendas ocultas.
* **Processamento Paralelo:** Uso de `ThreadPoolExecutor` para acelerar a transcrição em 5x.
* **Engenharia de Dados (ETL):**
    * Limpeza e deduplicação de registros.
    * Estruturação em **Hive Partitioning** (Partition by Partido/Ano).
    * Armazenamento em formato **Parquet** (compressão Snappy) para alta performance em Big Data.

## 📂 Estrutura do Pipeline
1.  **Harvester (`src/01_coleta`):** Varre as abas `/videos`, `/shorts` e `/streams` independentemente.
2.  **Transcriber (`src/02_transcritor`):** Baixa legendas automáticas ou manuais e valida a data real de publicação.
3.  **ETL (`src/03_etl`):** Organiza o Data Lake e converte CSVs brutos para Parquet otimizado.

## 📊 Volumetria (Snapshot Fev/2026)
* **Vídeos Mapeados:** ~192.000
* **Shorts Identificados:** ~42.000
* **Lives/Streams:** ~19.000

## 🛠️ Como executar
1. Instale as dependências: `pip install -r requirements.txt`
2. Configure os caminhos em `config.py` (ou nos scripts).
3. Execute o pipeline: `python src/01_coleta_metadados.py`