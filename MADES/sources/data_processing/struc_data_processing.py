"""
Processamento dos dados estruturados (mercado + macro).

Convenção (evita aplicar a defasagem duas vezes):
    - A base publicada no HuggingFace é SEM defasagem de publicação
      (CSVs unificados e limpos = data/final_dataframe.csv).
    - A defasagem é aplicada num único lugar, to_point_in_time, que gera
      data/struc_pit_dataframe.csv, a base lida pela integração.

Os dois caminhos terminam no mesmo arquivo:
    - Padrão: baixa a base do HuggingFace -> to_point_in_time
    - Fontes originais (--local): CSVs de data_collection/data_collector.py
      -> unify_data -> clean_data -> [push_to_huggingface] -> to_point_in_time

Uso (a partir de MADES/sources):
    python -m data_processing.struc_data_processing
    python -m data_processing.struc_data_processing --local [--push]
"""
import argparse
import sys
import pandas as pd
from pathlib import Path
import os
from dotenv import load_dotenv

# Permite rodar o arquivo direto (python data_processing/struc_data_processing.py)
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_collection.config import PUBLICATION_LAGS



class DataProcessing:
    def __init__(self):
        # Carrega variáveis de ambiente
        load_dotenv()

        # Define o path dos CSVs
        script_dir = Path(__file__).parent.resolve()
        self.data_dir = script_dir.parent / "data"

        # Define as constantes do HuggingFace
        self.struc_repo_id = "leodemore/btc-finance-historical-data"
        self.hf_token = os.getenv("HF_TOKEN")

    def unify_data(self):
        """
        Lê todos os CSVs na pasta 'data' e unifica usando
        as datas do Bitcoin.
        """
        print("\nIniciando a unificação de todas as bases de dados...")

        # Arquivo base
        btc_file = self.data_dir / "btc_data.csv"

        if not btc_file.exists():
            print("Erro: Arquivo btc_data.csv não encontrado!")
            return pd.DataFrame()

        # Carrega o Bitcoin como dataframe principal
        df_final = pd.read_csv(btc_file, index_col="Date", parse_dates=True)
        print(f"Base carregada: btc_data.csv | Dimensões iniciais: {df_final.shape}")

        # Lista dos outros arquivos
        other_files = [
            "fred_data.csv",
            "yfinance_data.csv",
            "uk_rate_data.csv",
            "canada_rate.csv",
            "selic_data.csv",
            "canada_cpi.csv"
        ]

        for file_name in other_files:
            file_path = self.data_dir / file_name
            if file_path.exists():
                print(f"Juntando: {file_name}...")

                # Lê o CSV atual
                df_temp = pd.read_csv(file_path, index_col="Date", parse_dates=True)

                # Faz o Left Join usando o índice de datas do Bitcoin
                df_final = df_final.join(df_temp, how="left")
            else:
                print(f"Aviso: Arquivo '{file_name}' não encontrado na pasta 'data'. Pulando...")

        # Trata os dados nulos gerados pelos mercados fechados usando forward fill
        # (a defasagem de publicação NÃO é aplicada aqui: ver to_point_in_time)
        df_final = df_final.ffill()

        # Salva o dataset final
        output_file = self.data_dir / "unified_dataframe.csv"
        df_final.to_csv(output_file)

        print(f"\nUnificação concluída com sucesso!")
        print(f"Dataset salvo em: '{output_file}'")
        print(f"Dimensões Finais: {df_final.shape}")

        return df_final

    @staticmethod
    def apply_publication_lag(df, lags=PUBLICATION_LAGS):
        """
        Desloca cada série pela defasagem de publicação, para que o valor de
        um dia seja apenas o que já tinha sido divulgado até aquele dia.
        Exige calendário diário contínuo (o do BTC é), então shift(n) = n dias.
        """
        df = df.copy()
        gaps = df.index.to_series().diff().dropna()
        assert (gaps == pd.Timedelta(days=1)).all(), "o calendário precisa ser diário e contínuo"

        for col, lag in lags.items():
            if col in df.columns and lag > 0:
                df[col] = df[col].shift(lag)
        return df

    def clean_data(self):
        """
        Realiza a limpeza final dos dados verificando
        duplicatas e removendo valores nulos do início.
        """

        # Lê o df (com a data como índice, para a checagem de duplicatas valer para as datas)
        dataframe_path = self.data_dir / "unified_dataframe.csv"
        df = pd.read_csv(dataframe_path, index_col="Date", parse_dates=True)

        print("\nIniciando limpeza de dados (Data Cleaning)...")
        df_clean = df.copy()

        # Garante que o índice não tem duplicatas
        if df_clean.index.duplicated().any():
            df_clean = df_clean[~df_clean.index.duplicated(keep='first')]

        # Remove os nulos do início da série (feriado de 2016)
        before = len(df_clean)
        df_clean = df_clean.dropna()
        after = len(df_clean)

        print(f"Linhas iniciais removidas: {before - after}")
        print(f"Limpeza concluída. Dimensões: {df_clean.shape}")

        # Salva em CSV
        path = self.data_dir / "final_dataframe.csv"
        df_clean.to_csv(path)
        return df_clean

    def push_to_huggingface(self):
        """
        Converte o DataFrame limpo (final_dataframe.csv, SEM defasagem de
        publicação) para um Dataset do Hugging Face e faz o upload para o Hub.
        """
        from datasets import Dataset
        from huggingface_hub import login

        print(f"\nIniciando upload para o Hugging Face (Repositório: {self.struc_repo_id})...")

        try:
            # Faz o login na API
            login(token=self.hf_token)

            # Lê o df com a data como índice e a transforma em coluna normal.
            # (Antes o CSV era lido sem index_col, o que criava as colunas
            # lixo 'index' e 'Unnamed: 0' no dataset publicado.)
            dataframe_path = self.data_dir / "final_dataframe.csv"
            df = pd.read_csv(dataframe_path, index_col="Date", parse_dates=True)
            df_upload = df.reset_index()

            # Converte de Pandas para Hugging Face Dataset
            hf_dataset = Dataset.from_pandas(df_upload, preserve_index=False)

            # Envia para o Hub
            hf_dataset.push_to_hub(self.struc_repo_id)

            print("Upload concluído com sucesso!")
            print(f"O dataset já está disponível em: https://huggingface.co/datasets/{self.struc_repo_id}")

        except Exception as e:
            print(f"Erro ao enviar para o Hugging Face: {e}")

    @staticmethod
    def _hf_parquet_url(repo_id):
        return f"https://huggingface.co/datasets/{repo_id}/resolve/main/data/train-00000-of-00001.parquet"

    def to_point_in_time(self, df, save=True):
        """
        Único ponto do pipeline que aplica a defasagem de publicação. Recebe a
        base sem defasagem (do HuggingFace ou de clean_data), garante calendário
        diário contínuo e desloca cada série macro até a sua divulgação.
        As primeiras linhas ficam com NaN nas séries defasadas (aquecimento).
        """
        df = df.sort_index().asfreq("D").ffill()
        df = self.apply_publication_lag(df)

        if save:
            output = self.data_dir / "struc_pit_dataframe.csv"
            df.to_csv(output)
            print(f"Base estruturada (point-in-time) salva em '{output}' | {df.shape}")
        return df

    def load_from_hf_struc(self, apply_lag=True, save=True):
        """
        Baixa a base estruturada publicada no HuggingFace (sem defasagem, ver a
        convenção no topo do arquivo). Com apply_lag=True, passa por
        to_point_in_time; com apply_lag=False, devolve a base como publicada
        (sem salvar), útil para comparar antes/depois da defasagem.
        """
        df = pd.read_parquet(self._hf_parquet_url(self.struc_repo_id))
        df = df.drop(columns=["index", "Unnamed: 0"], errors="ignore")
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.set_index("Date").sort_index()

        if not apply_lag:
            return df
        return self.to_point_in_time(df, save=save)

    def build_from_local(self, push=False):
        """
        Caminho das fontes originais: unifica os CSVs coletados, limpa,
        opcionalmente publica no HuggingFace (sem defasagem) e gera a base
        point-in-time.
        """
        self.unify_data()
        df = self.clean_data()
        if push:
            self.push_to_huggingface()
        return self.to_point_in_time(df)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Processamento dos dados estruturados")
    parser.add_argument("--local", action="store_true",
                        help="unifica e limpa os CSVs coletados (data_collection/data_collector.py) "
                             "em vez de baixar do HuggingFace")
    parser.add_argument("--push", action="store_true",
                        help="com --local, envia a base limpa (sem defasagem) ao HuggingFace (exige HF_TOKEN)")
    args = parser.parse_args()

    processer = DataProcessing()

    if args.local:
        processer.build_from_local(push=args.push)
    else:
        processer.load_from_hf_struc(apply_lag=True)
