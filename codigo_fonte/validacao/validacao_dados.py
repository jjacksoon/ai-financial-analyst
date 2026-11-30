
from pathlib import Path
import numpy as np
import pandas as pd

from codigo_fonte.ingestao.leitura_dados import carregar_dataset

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
CAMINHO_PARQUET = RAIZ_PROJETO / "dados" / "dados_tratados" / "superstore_tratado.parquet"

COLUNAS_OBRIGATORIAS = {
    "row_id", "order_id", "order_date", "ship_date", "sales",
    "quantity", "discount", "profit", "shipping_cost"
}

def validar_estrutura(df: pd.DataFrame) -> None:
    if len(df) != 51290:
        raise ValueError(f"Quantidade de linhas inesperada: {len(df)}.")
    if len(df.columns) != 24:
        raise ValueError(f"Quantidade de colunas inesperada: {len(df.columns)}.")

    faltantes = COLUNAS_OBRIGATORIAS - set(df.columns)
    if faltantes:
        raise ValueError(f"Colunas obrigatórias ausentes: {faltantes}")

    print("Estrutura: OK")

def validar_identificadores(df: pd.DataFrame) -> None:
    if df["row_id"].isna().any():
        raise ValueError("Row ID possui valores nulos.")
    if not df["row_id"].is_unique:
        raise ValueError("Row ID possui duplicidades.")

    print("Identificadores: OK")

def validar_datas(df: pd.DataFrame) -> None:
    nulos_pedido = df["order_date"].isna().sum()
    nulos_envio = df["ship_date"].isna().sum()

    datas_comparaveis = df["order_date"].notna() & df["ship_date"].notna()

    envios_anteriores = (
        df.loc[datas_comparaveis, "ship_date"]
        < df.loc[datas_comparaveis, "order_date"]
    )

    if envios_anteriores.any():
        raise ValueError(
            f"Existem {envios_anteriores.sum()} envios anteriores aos pedidos."
        )

    print(
        f"Datas: OK | Nulos em order_date: {nulos_pedido} "
        f"| Nulos em ship_date: {nulos_envio}"
    )

def validar_numericos(df: pd.DataFrame) -> None:
    colunas = ["sales", "quantity", "discount", "profit", "shipping_cost"]

    for coluna in colunas:
        valores = df[coluna].dropna()

        if not np.isfinite(valores).all():
            raise ValueError(f"{coluna} possui valores infinitos.")

    if not (df["sales"].dropna() > 0).all():
        raise ValueError("Sales possui valores menores ou iguais a zero.")

    if not (df["quantity"].dropna() > 0).all():
        raise ValueError("Quantity possui valores menores ou iguais a zero.")

    print("Valores numéricos: OK")

def validar_dados(df: pd.DataFrame) -> None:
    print("\n=== VALIDAÇÃO DA CAMADA SILVER ===")

    validar_estrutura(df)
    validar_identificadores(df)
    validar_datas(df)
    validar_numericos(df)

    print("\nValidação concluída com sucesso.")

def normalizar_texto(serie: pd.Series) -> pd.Series:
    valores = serie.astype("string").str.strip()
    return valores.replace("", pd.NA)

def normalizar_data(serie: pd.Series) -> pd.Series:
    valores = normalizar_texto(serie)

    resultado = pd.Series(
        pd.NaT, index=serie.index, dtype="datetime64[ns]"
    )

    formatos = {
        r"^\d{1,2}-\d{1,2}-\d{4}$": "%d-%m-%Y",
        r"^\d{1,2}/\d{1,2}/\d{4}$": "%d/%m/%Y"
    }

    reconhecidos = pd.Series(False, index=serie.index)

    for padrao, formato in formatos.items():
        mascara = valores.str.match(padrao, na=False)
        reconhecidos |= mascara

        resultado.loc[mascara] = pd.to_datetime(
            valores.loc[mascara],
            format=formato,
            errors="coerce"
        )

    invalidas = valores.notna() & (~reconhecidos | resultado.isna())

    if invalidas.any():
        exemplos = valores.loc[invalidas].head(10).tolist()
        raise ValueError(f"Datas inválidas na fonte original: {exemplos}")

    return resultado

def validar_preservacao(
    df_original: pd.DataFrame,
    df_tratado: pd.DataFrame
) -> None:
    print("\n=== VALIDAÇÃO DE PRESERVAÇÃO ===")

    if len(df_original) != len(df_tratado):
        raise ValueError("A quantidade de registros foi alterada.")

    ids_originais = pd.to_numeric(
        df_original["Row ID"], errors="raise"
    ).astype("int64")

    ids_tratados = pd.to_numeric(
        df_tratado["row_id"], errors="raise"
    ).astype("int64")

    if ids_originais.duplicated().any():
        raise ValueError("Existem Row ID duplicados na fonte.")

    if ids_tratados.duplicated().any():
        raise ValueError("Existem row_id duplicados na Silver.")

    original = df_original.copy()
    tratado = df_tratado.copy()

    original.index = pd.Index(ids_originais, name="row_id")
    tratado.index = pd.Index(ids_tratados, name="row_id")

    original = original.sort_index()
    tratado = tratado.sort_index()

    if not original.index.equals(tratado.index):
        ids_ausentes = original.index.difference(tratado.index)
        ids_adicionais = tratado.index.difference(original.index)

        raise ValueError(
            f"Identificadores divergentes. "
            f"Ausentes: {ids_ausentes[:10].tolist()}. "
            f"Adicionais: {ids_adicionais[:10].tolist()}."
        )

    print("Identificadores e registros: OK")

    mapeamento = {
        "Order ID": "order_id",
        "Order Date": "order_date",
        "Ship Date": "ship_date",
        "Ship Mode": "ship_mode",
        "Customer ID": "customer_id",
        "Customer Name": "customer_name",
        "Segment": "segment",
        "City": "city",
        "State": "state",
        "Country": "country",
        "Postal Code": "postal_code",
        "Market": "market",
        "Region": "region",
        "Product ID": "product_id",
        "Category": "category",
        "Sub-Category": "sub_category",
        "Product Name": "product_name",
        "Sales": "sales",
        "Quantity": "quantity",
        "Discount": "discount",
        "Profit": "profit",
        "Shipping Cost": "shipping_cost",
        "Order Priority": "order_priority"
    }

    numericas = {"Sales", "Discount", "Profit", "Shipping Cost"}
    datas = {"Order Date", "Ship Date"}

    for coluna_original, coluna_tratada in mapeamento.items():
        serie_original = original[coluna_original]
        serie_tratada = tratado[coluna_tratada]

        if coluna_original in numericas:
            valores_originais = pd.to_numeric(
                serie_original, errors="raise"
            ).to_numpy(dtype=float, na_value=np.nan)

            valores_tratados = pd.to_numeric(
                serie_tratada, errors="raise"
            ).to_numpy(dtype=float, na_value=np.nan)

            iguais = np.allclose(
                valores_originais,
                valores_tratados,
                rtol=1e-9,
                atol=1e-6,
                equal_nan=True
            )

        elif coluna_original == "Quantity":
            valores_originais = pd.to_numeric(
                serie_original, errors="raise"
            ).astype("Int64")

            valores_tratados = pd.to_numeric(
                serie_tratada, errors="raise"
            ).astype("Int64")

            iguais = valores_originais.equals(valores_tratados)

        elif coluna_original in datas:
            valores_originais = normalizar_data(serie_original)

            valores_tratados = pd.to_datetime(
                serie_tratada, errors="raise"
            )

            iguais = valores_originais.equals(valores_tratados)

        elif coluna_original == "Postal Code":
            valores_originais = pd.to_numeric(
                serie_original, errors="raise"
            ).astype("Int64").astype("string")

            valores_tratados = normalizar_texto(serie_tratada)

            iguais = valores_originais.equals(valores_tratados)

        else:
            valores_originais = normalizar_texto(serie_original)
            valores_tratados = normalizar_texto(serie_tratada)

            iguais = valores_originais.equals(valores_tratados)

        if not iguais:
            raise ValueError(
                f"Foram identificadas diferenças na coluna {coluna_original}."
            )

        print(f"{coluna_original}: preservada")

    print("\nPreservação integral dos dados: OK")

def executar_validacao() -> None:
    if not CAMINHO_PARQUET.exists():
        raise FileNotFoundError(
            f"Arquivo Parquet não encontrado: {CAMINHO_PARQUET}"
        )

    df_original = carregar_dataset()
    df_tratado = pd.read_parquet(CAMINHO_PARQUET)

    validar_dados(df_tratado)
    validar_preservacao(df_original, df_tratado)

if __name__ == "__main__":
    executar_validacao()
