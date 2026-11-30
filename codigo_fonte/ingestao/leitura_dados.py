
from pathlib import Path
import pandas as pd

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
CAMINHO_CSV = RAIZ_PROJETO / "dados" / "dados_brutos" / "superstore_dataset2011-2015.csv"

ENCODINGS = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
SEPARADORES = [",", ";", "\t"]
COLUNAS_ESPERADAS = {"Row ID", "Order ID", "Order Date", "Ship Date", "Product ID"}


def carregar_dataset(caminho: Path = CAMINHO_CSV) -> pd.DataFrame:
    """Carrega o CSV testando diferentes encodings e separadores."""

    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    for encoding in ENCODINGS:
        for separador in SEPARADORES:
            try:
                df = pd.read_csv(caminho, encoding=encoding, sep=separador, low_memory=False)
                df.columns = df.columns.astype(str).str.strip()
                if COLUNAS_ESPERADAS.issubset(df.columns):
                    print(f"Encoding: {encoding} | Separador: {separador!r}")
                    return df
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue

    raise ValueError("Não foi possível identificar a configuração correta do CSV.")
