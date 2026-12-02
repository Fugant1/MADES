"""
Coleta das notícias do GDELT GKG via BigQuery.

A base atual foi coletada em duas execuções desta query:
    - dados_bitcoin_gdelt_limpos.csv   -> 2020-01 a 2026-01 (48.649 notícias)
    - dados_bitcoin_gdelt_limpos_2.csv -> 2017-01 a 2019-12 (30.554 notícias)
Os CSVs ficam em sources/data/ (fora do Git, ver pipeline2.md).

As duas coletas foram concatenadas e publicadas no HuggingFace (Fugant1/gdelt_mades),
que é de onde o data_processing/nlp_processing.py lê por padrão.

A chave da conta de serviço do Google Cloud NÃO fica no repositório: o caminho
vem da variável de ambiente GOOGLE_APPLICATION_CREDENTIALS (arquivo .env).
O envio ao HuggingFace usa HF_TOKEN (também no .env).

Uso (a partir de MADES/sources):
    python -m data_collection.nlp_collector             # só estima o custo (dry run)
    python -m data_collection.nlp_collector --execute   # baixa as duas coletas (cobrado no BigQuery)
    python -m data_collection.nlp_collector --push      # publica os CSVs no HuggingFace
    python -m data_collection.nlp_collector --download  # recria os CSVs a partir do HuggingFace (sem BigQuery)
"""
import argparse
import os
from pathlib import Path
from dotenv import load_dotenv

DATA_DIR = Path(__file__).parent.parent.resolve() / "data"
HF_REPO = "Fugant1/gdelt_mades"

# Períodos das duas coletas que formam a base atual
COLLECTIONS = [
    ("2020-01-01", "2026-01-31", "dados_bitcoin_gdelt_limpos.csv"),
    ("2017-01-01", "2019-12-31", "dados_bitcoin_gdelt_limpos_2.csv"),
]

QUERY = """
    SELECT
  PARSE_TIMESTAMP('%Y%m%d%H%M%S', CAST(DATE AS STRING)) AS EventTimestamp,
  SourceCommonName AS Source,
  DocumentIdentifier AS URL,
  CAST(SPLIT(V2Tone, ',')[OFFSET(0)] AS FLOAT64) AS SentimentScore,

  -- As duas minas de ouro para o seu One-Hot Encoding:
  V2Themes AS Temas,
  V2Organizations AS Organizacoes

FROM
  `gdelt-bq.gdeltv2.gkg_partitioned`
WHERE
  (LOWER(V2Persons) LIKE '%bitcoin%' OR LOWER(V2Themes) LIKE '%bitcoin%')
  AND SourceCommonName IN ('bloomberg.com', 'reuters.com', 'coindesk.com', 'cointelegraph.com', 'theblock.co')
  AND _PARTITIONTIME BETWEEN TIMESTAMP('{start}') AND TIMESTAMP('{end}')
QUALIFY ROW_NUMBER() OVER(PARTITION BY DocumentIdentifier ORDER BY DATE DESC) = 1
"""


def collect_news(start, end, output_name, execute=False):
    """
    Faz um dry run (estimativa de custo em GB) e, se execute=True, baixa as
    notícias do período e salva em sources/data/<output_name>.
    """
    from google.cloud import bigquery

    load_dotenv()
    client = bigquery.Client.from_service_account_json(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    query = QUERY.format(start=start, end=end)

    # Dry run: o BigQuery cobra pela coluna lida antes do filtro
    job_config_dry = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    gb_processed = client.query(query, job_config=job_config_dry).total_bytes_processed / (1024 ** 3)
    print(f"Essa query vai processar: {gb_processed:.2f} GB no servidor")

    if not execute:
        return None

    # create_bqstorage_client=False força a API REST normal
    df = client.query(query).to_dataframe(create_bqstorage_client=False)
    print(f"Notícias únicas baixadas: {len(df)} | {df.memory_usage(deep=True).sum() / 1024 ** 2:.2f} MB")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_DIR / output_name, index=False)
    print(f"Dados salvos em {DATA_DIR / output_name}")
    return df


def push_to_huggingface(repo_id=HF_REPO):
    """
    Concatena os CSVs das coletas e publica no HuggingFace. A remoção de duplicatas
    entre as coletas fica no processamento (NewsProcessing.load_news).
    """
    import pandas as pd
    from datasets import Dataset
    from huggingface_hub import login

    load_dotenv()
    frames = [pd.read_csv(DATA_DIR / name) for _, _, name in COLLECTIONS]
    df = pd.concat(frames, ignore_index=True)

    login(token=os.getenv("HF_TOKEN"))
    Dataset.from_pandas(df, preserve_index=False).push_to_hub(repo_id)
    print(f"{len(df):,} notícias publicadas em https://huggingface.co/datasets/{repo_id}")


def download_from_huggingface(repo_id=HF_REPO):
    """
    Caminho inverso do push: baixa o dataset publicado e o separa de volta nos CSVs
    das duas coletas (pelas datas de COLLECTIONS), com os nomes que
    NewsProcessing(source="local") procura. Verificado: reconstrói os CSVs
    originais com conteúdo idêntico (48.649 + 30.554 notícias).
    """
    import pandas as pd

    url = f"https://huggingface.co/datasets/{repo_id}/resolve/main/data/train-00000-of-00001.parquet"
    df = pd.read_parquet(url)
    ts = pd.to_datetime(df["EventTimestamp"], utc=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for start, end, name in COLLECTIONS:
        fim = pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)
        parte = df[(ts >= pd.Timestamp(start, tz="UTC")) & (ts < fim)]
        parte.to_csv(DATA_DIR / name, index=False)
        print(f"{len(parte):,} notícias ({start} a {end}) salvas em {DATA_DIR / name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Coleta das notícias do GDELT via BigQuery")
    parser.add_argument("--execute", action="store_true",
                        help="baixa as notícias (sem esta opção, só estima o custo da query)")
    parser.add_argument("--push", action="store_true",
                        help="publica os CSVs coletados no HuggingFace (exige HF_TOKEN)")
    parser.add_argument("--download", action="store_true",
                        help="recria os CSVs das coletas a partir do HuggingFace (não usa o BigQuery)")
    args = parser.parse_args()

    if args.push:
        push_to_huggingface()
    elif args.download:
        download_from_huggingface()
    else:
        for start, end, name in COLLECTIONS:
            print(f"\n{start} a {end} -> {name}")
            collect_news(start, end, name, execute=args.execute)
