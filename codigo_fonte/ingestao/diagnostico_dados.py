
from pathlib import Path
import pandas as pd

from codigo_fonte.ingestao.leitura_dados import CAMINHO_CSV, carregar_dataset

COLUNAS_DATA = ["Order Date", "Ship Date"]


def investigar_estrutura(df: pd.DataFrame) -> None:
    """Investiga dimensões, tipos, nulos, duplicatas e colunas constantes."""

    print(f"\nDimensões: {df.shape[0]} linhas x {df.shape[1]} colunas")
    print("\nTipos das colunas:")
    print(df.dtypes.to_string())

    colunas_texto = df.select_dtypes(include=["object", "string"]).columns
    vazios = {
        col: int(df[col].dropna().astype(str).str.strip().eq("").sum())
        for col in colunas_texto
    }

    resumo_nulos = pd.DataFrame({
        "nulos": df.isna().sum(),
        "percentual": (df.isna().mean() * 100).round(2),
        "strings_vazias": pd.Series(vazios).reindex(df.columns).fillna(0).astype(int)
    })

    print("\nValores ausentes:")
    print(
        resumo_nulos[
            (resumo_nulos["nulos"] > 0) |
            (resumo_nulos["strings_vazias"] > 0)
        ].to_string()
    )

    print(f"\nLinhas completamente duplicadas: {df.duplicated().sum()}")

    constantes = [
        col for col in df.columns
        if df[col].nunique(dropna=False) <= 1
    ]

    print(f"Colunas constantes: {constantes or 'Nenhuma'}")


def investigar_numericos(df: pd.DataFrame) -> None:
    """Analisa estatísticas e valores negativos ou iguais a zero."""

    numericas = df.select_dtypes(include="number")

    print("\nEstatísticas numéricas:")
    print(numericas.describe().T.to_string())

    for col in ["Sales", "Quantity", "Discount", "Profit", "Shipping Cost"]:
        if col in numericas.columns:
            print(
                f"{col}: negativos={(df[col] < 0).sum()} | "
                f"zeros={(df[col] == 0).sum()}"
            )


def investigar_datas(df: pd.DataFrame) -> dict:
    """Compara interpretações de datas com formatos mistos."""

    resultados = {}

    for col in COLUNAS_DATA:
        if col not in df.columns:
            continue

        valores = df[col].astype("string").str.strip().replace("", pd.NA)

        datas_padrao = pd.to_datetime(
            valores, format="mixed", dayfirst=False, errors="coerce"
        )
        datas_dayfirst = pd.to_datetime(
            valores, format="mixed", dayfirst=True, errors="coerce"
        )

        diferentes = (
            datas_padrao.notna() &
            datas_dayfirst.notna() &
            datas_padrao.ne(datas_dayfirst)
        )

        print(f"\n{col}:")
        print(f"  Valores preenchidos: {valores.notna().sum()}")
        print(f"  Válidos (dayfirst=False): {datas_padrao.notna().sum()}")
        print(f"  Válidos (dayfirst=True): {datas_dayfirst.notna().sum()}")
        print(f"  Interpretações diferentes: {diferentes.sum()}")

        if diferentes.any():
            amostra = pd.DataFrame({
                "original": valores[diferentes],
                "dayfirst_false": datas_padrao[diferentes],
                "dayfirst_true": datas_dayfirst[diferentes]
            })

            print("\nExemplos:")
            print(amostra.head(10).to_string())

        resultados[col] = {
            "dayfirst_false": datas_padrao,
            "dayfirst_true": datas_dayfirst
        }

    if all(col in resultados for col in COLUNAS_DATA):
        for modo in ["dayfirst_false", "dayfirst_true"]:
            order = resultados["Order Date"][modo]
            ship = resultados["Ship Date"][modo]

            validas = order.notna() & ship.notna()
            envio_antes = (ship[validas] < order[validas]).sum()

            print(f"\nShip Date < Order Date ({modo}):")
            print(f"  Registros válidos: {validas.sum()}")
            print(f"  Registros com alguma data inválida: {(~validas).sum()}")
            print(f"  Envios anteriores ao pedido: {envio_antes}")

    return resultados

def analisar_padroes_datas(df: pd.DataFrame) -> None:
    for coluna in COLUNAS_DATA:
        valores = df[coluna].dropna().astype(str).str.strip()

        print(f"\n{'=' * 50}")
        print(f"PADRÕES DE DATA: {coluna}")
        print("=" * 50)

        padroes = {
            "DD-MM-YYYY": r"^\d{2}-\d{2}-\d{4}$",
            "DD/MM/YYYY": r"^\d{1,2}/\d{1,2}/\d{4}$",
            "YYYY-MM-DD": r"^\d{4}-\d{2}-\d{2}$"
        }

        for nome, expressao in padroes.items():
            quantidade = valores.str.match(expressao).sum()
            print(f"{nome}: {quantidade}")

        print("\nExemplos de valores:")
        print(valores.value_counts().head(15).to_string())


def investigar_interpretacao_datas(df: pd.DataFrame) -> None:
    """Compara convenções de datas com barras e verifica consistência temporal."""

    datas = {}

    for coluna in COLUNAS_DATA:
        valores = df[coluna].astype("string").str.strip()

        hifen = valores.str.match(r"^\d{2}-\d{2}-\d{4}$", na=False)
        barras = valores.str.match(r"^\d{1,2}/\d{1,2}/\d{4}$", na=False)

        resultado = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")

        resultado.loc[hifen] = pd.to_datetime(
            valores.loc[hifen],
            format="%d-%m-%Y",
            errors="coerce"
        )

        datas[coluna] = {}

        for convencao, formato in [
            ("dayfirst", "%d/%m/%Y"),
            ("monthfirst", "%m/%d/%Y")
        ]:
            convertido = resultado.copy()

            convertido.loc[barras] = pd.to_datetime(
                valores.loc[barras],
                format=formato,
                errors="coerce"
            )

            datas[coluna][convencao] = convertido

            print(f"\n{coluna} | {convencao}")
            print(f"Válidos: {convertido.notna().sum()}")
            print(f"Inválidos: {convertido.isna().sum()}")

    for convencao in ["dayfirst", "monthfirst"]:
        order = datas["Order Date"][convencao]
        ship = datas["Ship Date"][convencao]

        validas = order.notna() & ship.notna()
        envio_antes = (ship[validas] < order[validas]).sum()

        print(f"\n{'=' * 45}")
        print(f"CONVENÇÃO: {convencao}")
        print(f"Registros comparáveis: {validas.sum()}")
        print(f"Envios anteriores aos pedidos: {envio_antes}")
        print(f"Datas inválidas: {(~validas).sum()}")
        print(f"Maior intervalo entre pedido e envio: {(ship[validas] - order[validas]).max()}")

def investigar_postal_code(df: pd.DataFrame) -> None:
    """Analisa os valores ausentes de Postal Code por país."""

    if not {"Postal Code", "Country"}.issubset(df.columns):
        return

    postal = df["Postal Code"].astype("string").str.strip()
    sem_postal = df["Postal Code"].isna() | postal.eq("").fillna(False)

    resumo = (
        df.assign(sem_postal=sem_postal)
        .groupby("Country", dropna=False)
        .agg(
            total=("Country", "size"),
            ausentes=("sem_postal", "sum")
        )
    )

    resumo["preenchidos"] = resumo["total"] - resumo["ausentes"]
    resumo["percentual_ausente"] = (
        resumo["ausentes"] / resumo["total"] * 100
    ).round(2)

    print("\nPostal Code por país:")
    print(
        f"Total sem Postal Code: {sem_postal.sum()} "
        f"({sem_postal.mean() * 100:.2f}%)"
    )
    print(resumo.sort_values("ausentes", ascending=False).head(15).to_string())


def investigar_granularidade(df: pd.DataFrame) -> None:
    """Analisa unicidade de IDs e repetições de pedido e produto."""

    print("\nGranularidade:")

    for col in ["Row ID", "Order ID"]:
        if col in df.columns:
            print(
                f"{col}: únicos={df[col].nunique()} | "
                f"nulos={df[col].isna().sum()} | "
                f"duplicados={df[col].dropna().duplicated().sum()}"
            )

    if "Order ID" in df.columns:
        pedidos = df["Order ID"].value_counts()
        multiplos = pedidos[pedidos > 1]

        print(f"\nPedidos únicos: {len(pedidos)}")
        print(f"Pedidos com uma linha: {(pedidos == 1).sum()}")
        print(f"Pedidos com múltiplas linhas: {len(multiplos)}")
        print(f"Linhas em pedidos múltiplos: {multiplos.sum()}")

    if {"Order ID", "Product ID"}.issubset(df.columns):
        duplicados = df[
            df.duplicated(["Order ID", "Product ID"], keep=False)
        ]

        print(f"\nLinhas em pares repetidos: {len(duplicados)}")
        print(
            "Pares repetidos: "
            f"{duplicados.groupby(['Order ID', 'Product ID']).ngroups}"
        )

        if not duplicados.empty:
            grupos = duplicados.groupby(["Order ID", "Product ID"])
            resumo = []

            for chave, grupo in grupos:
                diferencas = grupo.drop(
                    columns=["Order ID", "Product ID"]
                ).nunique(dropna=False)

                colunas_diferentes = diferencas[diferencas > 1].index.tolist()

                resumo.append({
                    "Order ID": chave[0],
                    "Product ID": chave[1],
                    "linhas": len(grupo),
                    "colunas_diferentes": colunas_diferentes
                })

            print("\nAnálise dos pares repetidos:")
            print(pd.DataFrame(resumo).head(20).to_string(index=False))

            print("\nAmostra das linhas:")
            print(duplicados.head(15).to_string(index=False))

def detalhar_pares_repetidos(df: pd.DataFrame) -> None:
    chaves = ["Order ID", "Product ID"]
    duplicados = df[df.duplicated(chaves, keep=False)].copy()

    if duplicados.empty:
        print("Nenhum par repetido encontrado.")
        return

    grupos = duplicados.groupby(chaves, dropna=False)

    print(f"\nPares repetidos: {grupos.ngroups}")
    print(f"Linhas envolvidas: {len(duplicados)}")

    colunas_analise = [
        "Order ID", "Product ID", "Row ID",
        "Order Date", "Customer ID", "Sales",
        "Quantity", "Discount", "Profit"
    ]

    print("\nDetalhamento:")
    print(
        duplicados[colunas_analise]
        .sort_values(chaves)
        .to_string(index=False)
    )

    print("\nQuantidade de linhas por par:")
    print(grupos.size().value_counts().sort_index().to_string())

def investigar_consistencia_repeticoes(df: pd.DataFrame) -> None:
    chaves = ["Order ID", "Product ID"]
    repetidos = df[df.duplicated(chaves, keep=False)].copy()

    # Compara todas as colunas, exceto Row ID
    colunas_comparacao = [col for col in df.columns if col != "Row ID"]
    duplicados_exatos = repetidos[
        repetidos.duplicated(subset=colunas_comparacao, keep=False)
    ]

    print("\n=== DUPLICIDADES EXATAS ===")
    print(f"Linhas envolvidas: {len(duplicados_exatos)}")
    print(f"Pares envolvidos: {duplicados_exatos.groupby(chaves).ngroups}")

    if not duplicados_exatos.empty:
        print(
            duplicados_exatos[
                ["Row ID", "Order ID", "Product ID", "Sales", "Quantity", "Profit"]
            ].sort_values(chaves).to_string(index=False)
        )

    # Verifica se um mesmo pedido apresenta datas ou clientes diferentes
    grupos = repetidos.groupby(chaves, dropna=False)
    inconsistentes = grupos.filter(
        lambda grupo: (
            grupo["Order Date"].nunique() > 1
            or grupo["Customer ID"].nunique() > 1
        )
    )

    print("\n=== INCONSISTÊNCIAS DE PEDIDO ===")
    print(f"Linhas envolvidas: {len(inconsistentes)}")

    if not inconsistentes.empty:
        colunas = [
            "Row ID", "Order ID", "Product ID",
            "Order Date", "Customer ID", "Sales",
            "Quantity", "Discount", "Profit"
        ]
        print(inconsistentes[colunas].sort_values(chaves).to_string(index=False))

def investigar_pedidos_inconsistentes(df: pd.DataFrame) -> None:
    pedidos = df.groupby("Order ID").agg(
        quantidade_linhas=("Row ID", "count"),
        clientes=("Customer ID", "nunique"),
        datas=("Order Date", "nunique"),
        paises=("Country", "nunique")
    )

    inconsistentes = pedidos[
        (pedidos["clientes"] > 1) |
        (pedidos["datas"] > 1) |
        (pedidos["paises"] > 1)
    ].sort_values(
        ["clientes", "datas", "paises"],
        ascending=False
    )

    print("\n=== PEDIDOS COM INCONSISTÊNCIAS ===")
    print(f"Pedidos analisados: {len(pedidos)}")
    print(f"Pedidos inconsistentes: {len(inconsistentes)}")

    print("\nDistribuição das divergências:")
    print(f"Mais de um cliente: {(pedidos['clientes'] > 1).sum()}")
    print(f"Mais de uma data: {(pedidos['datas'] > 1).sum()}")
    print(f"Mais de um país: {(pedidos['paises'] > 1).sum()}")

    print("\nAmostra dos pedidos inconsistentes:")
    print(inconsistentes.head(20).to_string())

def analisar_qualidade_pedidos(df: pd.DataFrame) -> None:
    pedidos = df.groupby("Order ID").agg(
        linhas=("Row ID", "count"),
        clientes=("Customer ID", "nunique"),
        datas=("Order Date", "nunique"),
        paises=("Country", "nunique")
    )

    print("\n=== DISTRIBUIÇÃO DA QUALIDADE DOS PEDIDOS ===")

    for coluna in ["clientes", "datas", "paises"]:
        distribuicao = pedidos[coluna].value_counts().sort_index()
        print(f"\nDistribuição de {coluna}:")
        print(distribuicao.to_string())

    multiplos_clientes = pedidos[pedidos["clientes"] > 1]

    print("\n=== IMPACTO ===")
    print(f"Total de pedidos: {len(pedidos)}")
    print(f"Pedidos com múltiplos clientes: {len(multiplos_clientes)}")
    print(
        "Percentual de pedidos com múltiplos clientes: "
        f"{len(multiplos_clientes) / len(pedidos) * 100:.2f}%"
    )
    print(
        "Linhas envolvidas nesses pedidos: "
        f"{df['Order ID'].isin(multiplos_clientes.index).sum()}"
    )

def inspecionar_dataset(caminho: Path = CAMINHO_CSV) -> pd.DataFrame:
    """Executa o diagnóstico exploratório do dataset."""

    df = carregar_dataset(caminho)

    print("\n" + "=" * 60)
    print("DIAGNÓSTICO GLOBAL SUPERSTORE")
    print("=" * 60)

    investigar_estrutura(df)
    investigar_numericos(df)
    investigar_datas(df)
    analisar_padroes_datas(df)
    investigar_interpretacao_datas(df)
    investigar_postal_code(df)
    investigar_granularidade(df)
    detalhar_pares_repetidos(df)
    investigar_consistencia_repeticoes(df)
    investigar_pedidos_inconsistentes(df)
    analisar_qualidade_pedidos(df)

    print("\nPrimeiras linhas:")
    print(df.head(3).to_string(index=False))
    print("\nDiagnóstico concluído.")

    return df


if __name__ == "__main__":
    inspecionar_dataset()
