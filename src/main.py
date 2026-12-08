import os
import time
import logging
import requests
import pandas as pd
from datetime import datetime, timedelta

# 1. CONFIGURAÇÃO DE LOGS 
os.makedirs("logs", exist_ok=True)
os.makedirs("data", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/execucao.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

ENDPOINT = "CotacaoDolarPeriodo(dataInicial=@di,dataFinalCotacao=@df)"

BASE_URL = "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"

ARQUIVO_SAIDA = "data/indicadores.csv"

#EXTRAÇÃO (COM TIMEOUT, RETRY E RATE LIMIT)

def extrair_serie_bcb(nome: str, dias: int = 30) -> list:
    hoje = datetime.now()
    params = {
        "@di": f"'{(hoje - timedelta(days=dias)).strftime('%m-%d-%Y')}'",
        "@df": f"'{hoje.strftime('%m-%d-%Y')}'",
        "$format": "json",
    }
    url = f"{BASE_URL}{ENDPOINT}"

    for tentativa in range(1, 4):
        try:
            r = requests.get(url, params=params, timeout=10)
            r.raise_for_status()
            if "json" not in r.headers.get("content-type", ""):
                raise ValueError(f"Resposta não é JSON: {r.text[:200]}")
            return r.json().get("value", [])
        except (requests.Timeout, requests.ConnectionError) as e:
            logging.warning(f"Falha transitória ({tentativa}/3): {e}")
            if tentativa == 3:
                raise
            time.sleep(3 * tentativa)
    raise RuntimeError("Falha ao extrair")

#TRANSFORMAÇÃO(LIMPEZA E PADRONIZAÇÃO)

def transformar_dados(dados_brutos: list, nome_do_indicador: str) -> pd.DataFrame:
    if not dados_brutos:
        return pd.DataFrame()

    df = pd.DataFrame(dados_brutos)
    df["indicador"] = nome_do_indicador
    df["data"] = pd.to_datetime(df["dataHoraCotacao"]).dt.strftime("%Y-%m-%d")
    df["valor_compra"] = pd.to_numeric(df["cotacaoCompra"], errors="coerce")
    df["valor_venda"] = pd.to_numeric(df["cotacaoVenda"], errors="coerce")
    df["atualizado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    #Chave única para Idempotência 

    df["id_unico"] = df["indicador"] + "_" + df["dataHoraCotacao"]

    df = df.dropna(subset = ["valor_compra","valor_venda"])
    return df[["id_unico", "indicador", "data", "valor_compra","valor_venda", "atualizado_em"]]

#4. Carregamento
def carregar_dados(df_novo: pd.DataFrame, caminho_csv: str):
    if df_novo.empty:
        logging.warning("Nenhum dado novo para carregar")
        return

    if os.path.exists(caminho_csv):
        df_existente = pd.read_csv(caminho_csv)
        #Combina dados antigos com novos e mantem a recente por id
        df_final = pd.concat([df_existente, df_novo], ignore_index=True)
        df_final = df_final.drop_duplicates(subset=["id_unico"], keep="last")

    else:
        df_final = df_novo

    df_final = df_final.sort_values(by=["indicador", "data"], ascending=[True, False])
    df_final.to_csv(caminho_csv, index=False, encoding="utf-8")
    logging.info(f"Carga concluída com sucesso. Total de registros únicos na base: {len(df_final)}")

def executar_pipeline():
    logging.info("=== INICIANDO PIPELINE ===")

    brutos = extrair_serie_bcb("DÓLAR", dias=30)
    tratados = transformar_dados(brutos, "DÓLAR")

    if tratados.empty:
        logging.warning("Nenhum dado retornado pela API. Nada a carregar.")
        return

    carregar_dados(tratados, ARQUIVO_SAIDA)
    logging.info("=== PIPELINE FINALIZADO ===")

if __name__ == "__main__":
    executar_pipeline()
