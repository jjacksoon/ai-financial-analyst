
from pathlib import Path
from decimal import Decimal

import numpy as np
import pandas as pd
from sqlalchemy import text, Numeric

from codigo_fonte.banco_de_dados.conexao import engine


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
CAMINHO_SILVER = RAIZ_PROJETO / "dados" / "dados_tratados" / "superstore_tratado.parquet"
SCHEMA = "gold"

COLUNAS_PRODUTO = ["product_id", "product_name", "category", "sub_category"]
COLUNAS_GEOGRAFIA = ["city", "state", "country", "postal_code", "market", "region"]
COLUNAS_DATA = ["order_date", "ship_date"]


def validar_dependencia(df, chave, atributos):
    if df[chave].isna().any():
        raise ValueError(f"Existem valores nulos em {chave}.")

    variacoes = df.groupby(chave)[atributos].nunique(dropna=False)

    if (variacoes > 1).any().any():
        raise ValueError(f"Existem atributos divergentes para a chave {chave}.")


def preparar_dimensoes(df):
    validar_dependencia(df, "customer_id", ["customer_name", "segment"])

    if df[COLUNAS_PRODUTO].isna().any().any():
        raise ValueError("Existem valores nulos nos atributos da chave composta de produto.")

    clientes = df[
        ["customer_id", "customer_name", "segment"]
    ].drop_duplicates("customer_id").reset_index(drop=True)

    produtos = df[
        COLUNAS_PRODUTO
    ].drop_duplicates().reset_index(drop=True)

    geografias = df[
        COLUNAS_GEOGRAFIA
    ].drop_duplicates().reset_index(drop=True)

    datas = pd.concat(
        [df["order_date"], df["ship_date"]],
        ignore_index=True
    ).dropna()

    calendario = pd.DataFrame({
        "data": pd.to_datetime(datas).dt.normalize().drop_duplicates()
    })

    calendario = calendario.sort_values("data").reset_index(drop=True)

    meses = [
        "janeiro", "fevereiro", "março", "abril",
        "maio", "junho", "julho", "agosto",
        "setembro", "outubro", "novembro", "dezembro"
    ]

    dias = [
        "segunda-feira", "terça-feira", "quarta-feira",
        "quinta-feira", "sexta-feira", "sábado", "domingo"
    ]

    calendario["data_sk"] = calendario["data"].dt.strftime("%Y%m%d").astype("int64")
    calendario["ano"] = calendario["data"].dt.year
    calendario["trimestre"] = calendario["data"].dt.quarter
    calendario["mes"] = calendario["data"].dt.month
    calendario["nome_mes"] = calendario["mes"].map(lambda x: meses[x - 1])
    calendario["dia"] = calendario["data"].dt.day
    calendario["dia_semana_num"] = calendario["data"].dt.day_of_week
    calendario["dia_semana"] = calendario["dia_semana_num"].map(lambda x: dias[x])

    calendario = calendario[
        [
            "data_sk", "data", "ano", "trimestre", "mes",
            "nome_mes", "dia", "dia_semana", "dia_semana_num"
        ]
    ]

    return clientes, produtos, geografias, calendario



def inserir_dataframe(df, tabela, conexao):
    tipos = None

    if tabela == "fato_vendas":
        tipos = {
            "sales": Numeric(),
            "discount": Numeric(),
            "profit": Numeric(),
            "shipping_cost": Numeric()
        }

    df.to_sql(
        tabela,
        con=conexao,
        schema=SCHEMA,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000,
        dtype=tipos
    )


def obter_chaves(conexao):
    clientes = pd.read_sql(
        text("SELECT cliente_sk, customer_id FROM gold.dim_cliente"),
        conexao
    )

    produtos = pd.read_sql(
        text("""
            SELECT produto_sk, product_id, product_name, category, sub_category
            FROM gold.dim_produto
        """),
        conexao
    )

    geografias = pd.read_sql(
        text("""
            SELECT geografia_sk, city, state, country,
                   postal_code, market, region
            FROM gold.dim_geografia
        """),
        conexao
    )

    datas = pd.read_sql(
        text("SELECT data_sk, data FROM gold.dim_data"),
        conexao
    )

    # Padroniza o tipo da data retornada pelo PostgreSQL.
    datas["data"] = pd.to_datetime(datas["data"]).dt.normalize()

    return clientes, produtos, geografias, datas


def preparar_fato(df, chaves):
    clientes, produtos, geografias, datas = chaves

    fato = df.copy()

    # Padroniza as datas da Silver para datetime64[ns],
    # removendo eventual componente de horário.
    for coluna in COLUNAS_DATA:
        fato[coluna] = pd.to_datetime(fato[coluna]).dt.normalize()

    fato = fato.merge(
        clientes,
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    fato = fato.merge(
        produtos,
        on=COLUNAS_PRODUTO,
        how="left",
        validate="many_to_one"
    )

    fato = fato.merge(
        geografias,
        on=COLUNAS_GEOGRAFIA,
        how="left",
        validate="many_to_one"
    )

    fato = fato.merge(
        datas.rename(columns={
            "data": "order_date",
            "data_sk": "order_date_sk"
        }),
        on="order_date",
        how="left",
        validate="many_to_one"
    )

    fato = fato.merge(
        datas.rename(columns={
            "data": "ship_date",
            "data_sk": "ship_date_sk"
        }),
        on="ship_date",
        how="left",
        validate="many_to_one"
    )

    if len(fato) != len(df):
        raise ValueError(
            f"Quantidade de linhas alterada no relacionamento: "
            f"Silver={len(df)} | Fato={len(fato)}"
        )

    if fato["row_id"].isna().any() or fato["row_id"].duplicated().any():
        raise ValueError("Existem valores nulos ou duplicados em row_id.")

    colunas_obrigatorias = [
        "cliente_sk", "produto_sk", "geografia_sk",
        "order_date_sk", "ship_date_sk",
        "sales", "quantity", "discount", "profit", "shipping_cost"
    ]

    if fato[colunas_obrigatorias].isna().any().any():
        raise ValueError(
            "Existem registros sem dados ou chaves dimensionais correspondentes."
        )

    colunas_fato = [
        "row_id", "order_id", "cliente_sk", "produto_sk",
        "geografia_sk", "order_date_sk", "ship_date_sk",
        "ship_mode", "order_priority", "sales", "quantity",
        "discount", "profit", "shipping_cost"
    ]

    fato = fato[colunas_fato].copy()

    fato["row_id"] = fato["row_id"].astype("int64")
    fato["quantity"] = fato["quantity"].astype("int64")

    for coluna in ["sales", "discount", "profit", "shipping_cost"]:
        fato[coluna] = fato[coluna].map(
            lambda valor: Decimal(str(valor))
        )

    return fato


def validar_carga(df_silver, conexao):
    resultado = conexao.execute(text("""
        SELECT
            COUNT(*) AS total_registros,
            COUNT(DISTINCT row_id) AS row_ids_distintos,
            SUM(sales) AS total_sales,
            SUM(quantity) AS total_quantity,
            SUM(profit) AS total_profit,
            SUM(shipping_cost) AS total_shipping_cost
        FROM gold.fato_vendas
    """)).mappings().one()

    comparacoes = {
        "total_registros": len(df_silver),
        "row_ids_distintos": df_silver["row_id"].nunique(),
        "total_sales": df_silver["sales"].sum(),
        "total_quantity": df_silver["quantity"].sum(),
        "total_profit": df_silver["profit"].sum(),
        "total_shipping_cost": df_silver["shipping_cost"].sum()
    }

    for coluna in ["total_registros", "row_ids_distintos"]:
        if resultado[coluna] != comparacoes[coluna]:
            raise ValueError(f"Validação divergente: {coluna}")

    for coluna in [
        "total_sales", "total_quantity",
        "total_profit", "total_shipping_cost"
    ]:
        if not np.isclose(
            float(resultado[coluna]),
            float(comparacoes[coluna]),
            rtol=1e-9,
            atol=1e-6
        ):
            raise ValueError(f"Indicador divergente: {coluna}")

    print("\n=== VALIDAÇÃO DA CARGA GOLD ===")
    print("Quantidade de registros: OK")
    print("Unicidade de row_id: OK")
    print("Total de vendas: OK")
    print("Quantidade vendida: OK")
    print("Lucro: OK")
    print("Custo de envio: OK")


def executar_carga():
    print("Iniciando carga da camada Gold...")

    df = pd.read_parquet(CAMINHO_SILVER)

    if df["row_id"].isna().any() or df["row_id"].duplicated().any():
        raise ValueError("A Silver possui row_id nulo ou duplicado.")

    clientes, produtos, geografias, calendario = preparar_dimensoes(df)

    print("\n=== DIMENSÕES PREPARADAS ===")
    print(f"Clientes: {len(clientes)}")
    print(f"Produtos: {len(produtos)}")
    print(f"Geografias: {len(geografias)}")
    print(f"Datas: {len(calendario)}")

    with engine.begin() as conexao:
        conexao.execute(text("""
            TRUNCATE TABLE
                gold.fato_vendas,
                gold.dim_cliente,
                gold.dim_produto,
                gold.dim_geografia,
                gold.dim_data
            RESTART IDENTITY
        """))

        inserir_dataframe(clientes, "dim_cliente", conexao)
        inserir_dataframe(produtos, "dim_produto", conexao)
        inserir_dataframe(geografias, "dim_geografia", conexao)
        inserir_dataframe(calendario, "dim_data", conexao)

        chaves = obter_chaves(conexao)
        fato = preparar_fato(df, chaves)

        print(f"\nRegistros preparados para a fato: {len(fato)}")

        inserir_dataframe(fato, "fato_vendas", conexao)

        validar_carga(df, conexao)

    print("\nCarga da camada Gold concluída com sucesso.")


if __name__ == "__main__":
    executar_carga()
