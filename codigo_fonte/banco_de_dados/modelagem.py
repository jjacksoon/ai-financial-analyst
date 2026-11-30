
from sqlalchemy import (
    MetaData, Table, Column, Integer, BigInteger, SmallInteger,
    String, Text, Date, Numeric, ForeignKey, CheckConstraint,
    Index, UniqueConstraint
)
from sqlalchemy.schema import CreateSchema
from codigo_fonte.banco_de_dados.conexao import engine

SCHEMA = "gold"

metadata = MetaData(
    schema=SCHEMA,
    naming_convention={
        "pk": "pk_%(table_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "ix": "ix_%(table_name)s_%(column_0_name)s"
    }
)

dim_cliente = Table(
    "dim_cliente", metadata,
    Column("cliente_sk", Integer, primary_key=True, autoincrement=True),
    Column("customer_id", String(30), nullable=False, unique=True),
    Column("customer_name", String(150), nullable=False),
    Column("segment", String(50))
)

dim_produto = Table(
    "dim_produto", metadata,
    Column("produto_sk", Integer, primary_key=True, autoincrement=True),
    Column("product_id", String(30), nullable=False),
    Column("product_name", Text, nullable=False),
    Column("category", String(50)),
    Column("sub_category", String(80)),
    UniqueConstraint(
        "product_id",
        "product_name",
        "category",
        "sub_category",
        name="uq_dim_produto_origem"
    )
)

dim_geografia = Table(
    "dim_geografia", metadata,
    Column("geografia_sk", Integer, primary_key=True, autoincrement=True),
    Column("city", String(150)),
    Column("state", String(150)),
    Column("country", String(150)),
    Column("postal_code", String(30)),
    Column("market", String(50)),
    Column("region", String(80))
)

dim_data = Table(
    "dim_data", metadata,
    Column("data_sk", Integer, primary_key=True),
    Column("data", Date, nullable=False, unique=True),
    Column("ano", SmallInteger, nullable=False),
    Column("trimestre", SmallInteger, nullable=False),
    Column("mes", SmallInteger, nullable=False),
    Column("nome_mes", String(20), nullable=False),
    Column("dia", SmallInteger, nullable=False),
    Column("dia_semana", String(20), nullable=False),
    Column("dia_semana_num", SmallInteger, nullable=False),
    CheckConstraint("trimestre BETWEEN 1 AND 4", name="trimestre_valido"),
    CheckConstraint("mes BETWEEN 1 AND 12", name="mes_valido"),
    CheckConstraint("dia BETWEEN 1 AND 31", name="dia_valido")
)

fato_vendas = Table(
    "fato_vendas", metadata,
    Column("row_id", BigInteger, primary_key=True),
    Column("order_id", String(30), nullable=False),
    Column(
        "cliente_sk",
        Integer,
        ForeignKey(
            f"{SCHEMA}.dim_cliente.cliente_sk",
            ondelete="RESTRICT"
        ),
        nullable=False
    ),
    Column(
        "produto_sk",
        Integer,
        ForeignKey(
            f"{SCHEMA}.dim_produto.produto_sk",
            ondelete="RESTRICT"
        ),
        nullable=False
    ),
    Column(
        "geografia_sk",
        Integer,
        ForeignKey(
            f"{SCHEMA}.dim_geografia.geografia_sk",
            ondelete="RESTRICT"
        ),
        nullable=False
    ),
    Column(
        "order_date_sk",
        Integer,
        ForeignKey(
            f"{SCHEMA}.dim_data.data_sk",
            ondelete="RESTRICT"
        ),
        nullable=False
    ),
    Column(
        "ship_date_sk",
        Integer,
        ForeignKey(
            f"{SCHEMA}.dim_data.data_sk",
            ondelete="RESTRICT"
        ),
        nullable=False
    ),
    Column("ship_mode", String(50)),
    Column("order_priority", String(30)),
    Column("sales", Numeric(18, 6), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("discount", Numeric(12, 6), nullable=False),
    Column("profit", Numeric(18, 6), nullable=False),
    Column("shipping_cost", Numeric(18, 6), nullable=False),
    CheckConstraint("sales > 0", name="sales_positivo"),
    CheckConstraint("quantity > 0", name="quantity_positivo")
)

Index("ix_fato_vendas_order_id", fato_vendas.c.order_id)
Index("ix_fato_vendas_cliente", fato_vendas.c.cliente_sk)
Index("ix_fato_vendas_produto", fato_vendas.c.produto_sk)
Index("ix_fato_vendas_geografia", fato_vendas.c.geografia_sk)
Index("ix_fato_vendas_order_date", fato_vendas.c.order_date_sk)


def criar_modelagem():
    with engine.begin() as conexao:
        conexao.execute(CreateSchema(SCHEMA, if_not_exists=True))
        metadata.create_all(conexao)

    print(f"Schema '{SCHEMA}' criado/verificado.")
    print("Tabelas da camada Gold criadas com sucesso.")

    for tabela in metadata.sorted_tables:
        print(f"- {tabela.name}")


if __name__ == "__main__":
    criar_modelagem()
