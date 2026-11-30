
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ_PROJETO / ".env")

DATABASE_URL = (
    f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
    f"{os.getenv('POSTGRES_PASSWORD')}@localhost:"
    f"{os.getenv('POSTGRES_PORT')}/"
    f"{os.getenv('POSTGRES_DB')}"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

def testar_conexao():
    with engine.connect() as conexao:
        resultado = conexao.execute(text("SELECT version()"))
        print("Conexão estabelecida com sucesso!")
        print(resultado.scalar())

if __name__ == "__main__":
    testar_conexao()
