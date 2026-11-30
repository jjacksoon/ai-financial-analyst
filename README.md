# AI Financial Analyst

**Uma aplicação de análise financeira que combina Engenharia de Dados e Inteligência Artificial para transformar dados estruturados em informações acessíveis por linguagem natural.**

> Status: Em desenvolvimento — Pipeline ETL e camada Gold concluídos.

## Sobre o projeto

O **AI Financial Analyst** é um projeto de portfólio que tem como objetivo desenvolver uma aplicação capaz de analisar dados de vendas, disponibilizar indicadores financeiros e permitir que usuários consultem informações por meio de linguagem natural.

A proposta é construir uma arquitetura na qual os dados sejam inicialmente ingeridos, tratados, estruturados e validados. Sobre essa base será desenvolvida uma camada analítica, posteriormente integrada a um componente de IA generativa.

O projeto utiliza o dataset Global Superstore como fonte inicial de dados.

## Arquitetura do projeto

A arquitetura de dados foi organizada em três camadas: Bronze, Silver e Gold.

```mermaid
flowchart TD
    A["Global Superstore - CSV"] --> B["Bronze - Dados Brutos"]
    B --> C["Silver - Dados Tratados"]
    C --> D["Gold - Modelagem Dimensional"]
    D --> E[("PostgreSQL")]

    E --> F["API - FastAPI"]
    F --> G["IA Generativa"]
    G --> H["Interface do Usuário"]
```

As etapas de API, IA generativa e interface fazem parte do roadmap e ainda serão implementadas.

### Bronze — Ingestão

Responsável pela ingestão e preservação dos dados originais.

Principais características:
- Leitura do arquivo CSV.
- Identificação de encoding e delimitador.
- Preservação da fonte original.
- Diagnóstico inicial da estrutura dos dados.

### Silver — Tratamento

Camada responsável pela padronização e preparação dos dados para utilização analítica.

Principais atividades:
- Investigação de qualidade dos dados.
- Identificação de valores nulos e duplicidades.
- Padronização de colunas e identificadores.
- Conversão e normalização de tipos de dados.
- Tratamento e padronização das datas.
- Validação de consistência e preservação dos registros.
- Persistência dos dados tratados em formato Parquet.

**Arquivo gerado:** `superstore_tratado.parquet`.

### Gold — Modelagem dimensional

Camada responsável pela organização dos dados em um modelo dimensional, utilizando o conceito de esquema estrela (*Star Schema*).

O modelo foi estruturado com uma tabela fato e quatro dimensões.

| Tabela | Registros | Descrição |
|---|---:|---|
| `fato_vendas` | 51.290 | Registros e métricas de vendas |
| `dim_cliente` | 1.590 | Informações dos clientes |
| `dim_produto` | 10.768 | Combinações de atributos dos produtos |
| `dim_geografia` | 3.847 | Informações geográficas e de mercado |
| `dim_data` | 1.468 | Atributos temporais |

**Decisões de modelagem:**
- Utilização de chaves substitutas (*Surrogate Keys*) nas dimensões.
- Chaves estrangeiras para estabelecer os relacionamentos da tabela fato.
- Dimensão de datas com dois papéis: data do pedido e data do envio (*Role-Playing Dimension*).
- Preservação das combinações de identificador, nome, categoria e subcategoria dos produtos, considerando inconsistências identificadas na fonte.
- Restrições de integridade e índices para apoiar a consistência e as consultas.

## Tecnologias utilizadas

| Tecnologia | Aplicação |
|---|---|
| Python | Desenvolvimento do pipeline ETL |
| Pandas | Manipulação e transformação dos dados |
| PyArrow / Parquet | Persistência dos dados tratados |
| SQLAlchemy | Mapeamento e interação com o banco de dados |
| PostgreSQL 17 | Armazenamento da camada Gold |
| Docker | Containerização do banco de dados |
| Docker Compose | Gerenciamento do ambiente PostgreSQL |
| DBeaver | Inspeção e validação dos dados |

## Validações implementadas

Ao final da carga da camada Gold, foram realizadas validações para verificar a consistência dos dados entre as etapas do pipeline.

As principais verificações foram:

- Preservação da quantidade de registros.
- Unicidade da chave `row_id` na tabela fato.
- Reconciliação do total de vendas.
- Reconciliação da quantidade vendida.
- Reconciliação do lucro.
- Reconciliação do custo de envio.
- Preenchimento das chaves estrangeiras.
- Integridade referencial entre a tabela fato e as dimensões.

**Resultado:** carga concluída com sucesso, com 51.290 registros na tabela fato e indicadores reconciliados com a origem.

## Como executar o ambiente PostgreSQL

O banco de dados é executado em um container Docker utilizando Docker Compose.

### Pré-requisitos

- Docker Desktop.
- Docker Compose.
- Python instalado no ambiente de desenvolvimento.

### Configuração

Crie um arquivo `.env` na raiz do projeto, utilizando as seguintes variáveis:

```env
POSTGRES_DB=ai_financial_analyst
POSTGRES_USER=analyst
POSTGRES_PASSWORD=sua_senha_local
POSTGRES_PORT=5432
```

Não compartilhe o arquivo `.env` nem suas credenciais. Mantenha-o fora do controle de versão.

### Inicialização

Execute na raiz do projeto:

```bash
docker compose up -d
```

Para verificar o estado do container:

```bash
docker compose ps
```

O PostgreSQL ficará disponível na porta configurada, utilizando o banco `ai_financial_analyst`.

## Próximas etapas

O projeto está em desenvolvimento. As próximas entregas estão planejadas da seguinte forma:

### 1. Camada analítica
- Definição dos principais indicadores financeiros.
- Desenvolvimento de consultas analíticas no PostgreSQL.
- Organização das regras de cálculo e agregação.
- Validação dos resultados das consultas.

### 2. API com FastAPI
- Estruturação da aplicação.
- Implementação de endpoints para consulta dos indicadores.
- Criação de uma camada de serviços.
- Integração com o PostgreSQL.
- Tratamento de erros e validação das requisições.

### 3. Integração com IA generativa
- Integração com um modelo de linguagem.
- Interpretação de perguntas em linguagem natural.
- Utilização dos resultados calculados pela camada analítica.
- Geração de respostas contextualizadas sobre os indicadores financeiros.

### 4. Interface do usuário
- Desenvolvimento de uma interface para interação com o sistema.
- Visualização de indicadores e análises.
- Integração com a API.
- Experiência de consulta em linguagem natural.

### 5. Qualidade e entrega
- Implementação de testes automatizados.
- Documentação dos endpoints.
- Revisão da arquitetura.
- Preparação do ambiente para execução reproduzível da aplicação.

## Objetivo técnico

Além de desenvolver uma aplicação com Inteligência Artificial, o projeto busca demonstrar a aplicação prática de conceitos de Engenharia de Dados, incluindo:

- Construção de pipelines ETL.
- Arquitetura de dados em camadas.
- Tratamento e qualidade de dados.
- Modelagem dimensional.
- Banco de dados relacional.
- Containerização de ambientes.
- Desenvolvimento de APIs.
- Integração de IA generativa com dados estruturados.

---

**AI Financial Analyst** — Projeto em desenvolvimento.

*Engenharia de Dados + Inteligência Artificial.*