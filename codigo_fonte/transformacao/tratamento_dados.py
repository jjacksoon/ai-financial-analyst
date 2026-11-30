
from pathlib import Path
import os
import tempfile
import pandas as pd

from codigo_fonte.ingestao.leitura_dados import carregar_dataset
from codigo_fonte.validacao.validacao_dados import (
    validar_dados,
    validar_preservacao
)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dados_tratados" / "superstore_tratado.parquet"

COLUNAS_ORIGINAIS = [
    "Row ID", "Order ID", "Order Date", "Ship Date", "Ship Mode",
    "Customer ID", "Customer Name", "Segment", "City", "State",
    "Country", "Postal Code", "Market", "Region", "Product ID",
    "Category", "Sub-Category", "Product Name", "Sales", "Quantity",
    "Discount", "Profit", "Shipping Cost", "Order Priority"
]

COLUNAS_TEXTO = [
    "order_id", "ship_mode", "customer_id", "customer_name",
    "segment", "city", "state", "country", "market", "region",
    "product_id", "category", "sub_category", "product_name",
    "order_priority"
]

COLUNAS_NUMERICAS = [
    "sales", "discount", "profit", "shipping_cost"
]

COLUNAS_DATA = ["order_date", "ship_date"]

def padronizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    if set(df.columns) != set(COLUNAS_ORIGINAIS):
        faltantes = set(COLUNAS_ORIGINAIS) - set(df.columns)
        inesperadas = set(df.columns) - set(COLUNAS_ORIGINAIS)

        raise ValueError(
            f"Esquema inesperado. Faltantes: {faltantes}. "
            f"Inesperadas: {inesperadas}."
        )

    df = df.copy()

    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
        .str.replace("-", "_", regex=False)
    )

    if not df.columns.is_unique:
        raise ValueError("Existem nomes de colunas duplicados após a padronização.")

    return df

def converter_datas(df: pd.DataFrame) -> pd.DataFrame:
    for coluna in COLUNAS_DATA:
        valores = df[coluna].astype("string").str.strip()
        valores = valores.mask(valores.eq(""))

        datas = pd.Series(
            pd.NaT, index=df.index, dtype="datetime64[ns]"
        )

        formatos = {
            r"^\d{1,2}-\d{1,2}-\d{4}$": "%d-%m-%Y",
            r"^\d{1,2}/\d{1,2}/\d{4}$": "%d/%m/%Y"
        }

        reconhecidos = pd.Series(False, index=df.index)

        for padrao, formato in formatos.items():
            mascara = valores.str.match(padrao, na=False)
            reconhecidos |= mascara

            datas.loc[mascara] = pd.to_datetime(
                valores.loc[mascara],
                format=formato,
                errors="coerce"
            )

        invalidas = valores.notna() & (
            ~reconhecidos | datas.isna()
        )

        if invalidas.any():
            exemplos = valores.loc[invalidas].head(10).tolist()
            raise ValueError(f"Datas inválidas em {coluna}: {exemplos}")

        df[coluna] = datas

    return df

def converter_tipos(df: pd.DataFrame) -> pd.DataFrame:
    df["row_id"] = pd.to_numeric(
        df["row_id"], errors="raise"
    ).astype("Int64")

    df["quantity"] = pd.to_numeric(
        df["quantity"], errors="raise"
    ).astype("Int64")

    for coluna in COLUNAS_TEXTO:
        df[coluna] = df[coluna].astype("string").str.strip()
        df[coluna] = df[coluna].replace("", pd.NA)

    for coluna in COLUNAS_NUMERICAS:
        df[coluna] = pd.to_numeric(
            df[coluna], errors="raise"
        ).astype("float64")

    postal = pd.to_numeric(
        df["postal_code"], errors="raise"
    )

    if (postal.dropna() % 1 != 0).any():
        raise ValueError("Postal Code possui valores não inteiros.")

    df["postal_code"] = postal.astype("Int64").astype("string")

    return df

def transformar_dados(df: pd.DataFrame) -> pd.DataFrame:
    df = padronizar_colunas(df)
    df = converter_datas(df)
    df = converter_tipos(df)

    return df

def salvar_parquet(df: pd.DataFrame) -> None:
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)

    caminho_temporario = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".parquet",
            dir=CAMINHO_SAIDA.parent,
            delete=False
        ) as arquivo:
            caminho_temporario = Path(arquivo.name)

        df.to_parquet(
            caminho_temporario,
            index=False,
            engine="pyarrow"
        )

        os.replace(caminho_temporario, CAMINHO_SAIDA)

        print(f"\nArquivo Silver salvo em: {CAMINHO_SAIDA}")

    except Exception:
        if caminho_temporario and caminho_temporario.exists():
            caminho_temporario.unlink()

        raise

def executar_pipeline() -> pd.DataFrame:
    print("Iniciando transformação dos dados...")

    df_bruto = carregar_dataset()
    df_tratado = transformar_dados(df_bruto)

    validar_dados(df_tratado)
    validar_preservacao(df_bruto, df_tratado)

    salvar_parquet(df_tratado)

    print("\n=== RESULTADO DA TRANSFORMAÇÃO ===")
    print(f"Linhas: {len(df_tratado)}")
    print(f"Colunas: {len(df_tratado.columns)}")
    print(f"Duplicidades completas: {df_tratado.duplicated().sum()}")
    print("\nTipos de dados:")
    print(df_tratado.dtypes)

    return df_tratado

if __name__ == "__main__":
    executar_pipeline()
