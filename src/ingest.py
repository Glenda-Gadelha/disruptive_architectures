"""
ingest.py
---------
Script de ingestão de dados IoT.

Lê o arquivo CSV de leituras de temperatura, cria a tabela no PostgreSQL
(caso ainda não exista), insere os registros e, em seguida, cria as views
SQL utilizadas pelo dashboard.

Dataset esperado (Kaggle - IOT-temp):
  Colunas: id, room_id/device_id, noted_date, temp, out/in
  URL: https://www.kaggle.com/datasets/atulanandjha/temperature-readings-iot-devices

Uso:
    python src/ingest.py
"""

import os
import logging

import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuração de logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Carrega variáveis de ambiente do arquivo .env
# ---------------------------------------------------------------------------
load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "iot_user")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "iot_password")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "iot_db")
CSV_PATH = os.getenv("CSV_PATH", "data/IOT-temp.csv")

DATABASE_URL = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

TABLE_NAME = "temperature_readings"

# ---------------------------------------------------------------------------
# DDL da tabela principal
# ---------------------------------------------------------------------------
CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    id              TEXT,
    device_id       TEXT        NOT NULL,
    noted_date      TIMESTAMP   NOT NULL,
    temp            NUMERIC(6,2) NOT NULL,
    location        TEXT        NOT NULL  -- 'In' ou 'Out'
);
"""

# ---------------------------------------------------------------------------
# Views SQL
# ---------------------------------------------------------------------------
VIEWS_SQL = """
-- View 1: Média de temperatura por dispositivo
CREATE OR REPLACE VIEW avg_temp_por_dispositivo AS
SELECT
    device_id,
    location,
    ROUND(AVG(temp)::NUMERIC, 2) AS avg_temp,
    COUNT(*)                      AS total_leituras
FROM temperature_readings
GROUP BY device_id, location
ORDER BY avg_temp DESC;

-- View 2: Contagem de leituras por hora do dia
CREATE OR REPLACE VIEW leituras_por_hora AS
SELECT
    EXTRACT(HOUR FROM noted_date)::INT AS hora,
    COUNT(*)                            AS contagem
FROM temperature_readings
GROUP BY hora
ORDER BY hora;

-- View 3: Temperatura máxima e mínima por dia
CREATE OR REPLACE VIEW temp_max_min_por_dia AS
SELECT
    noted_date::DATE          AS data,
    MAX(temp)                 AS temp_max,
    MIN(temp)                 AS temp_min,
    ROUND(AVG(temp)::NUMERIC, 2) AS temp_media
FROM temperature_readings
GROUP BY noted_date::DATE
ORDER BY data;

-- View 4: Variação de temperatura interna vs. externa
CREATE OR REPLACE VIEW variacao_temp_interna_externa AS
SELECT
    noted_date::DATE                          AS data,
    device_id,
    ROUND(AVG(temp) FILTER (WHERE location = 'In')::NUMERIC,  2) AS avg_temp_interna,
    ROUND(AVG(temp) FILTER (WHERE location = 'Out')::NUMERIC, 2) AS avg_temp_externa,
    ROUND(
        (AVG(temp) FILTER (WHERE location = 'In')
        - AVG(temp) FILTER (WHERE location = 'Out'))::NUMERIC, 2
    ) AS diferenca
FROM temperature_readings
GROUP BY noted_date::DATE, device_id
ORDER BY data, device_id;
"""


def read_csv(path: str) -> pd.DataFrame:
    """Lê o CSV e normaliza os nomes das colunas."""
    logger.info("Lendo arquivo CSV: %s", path)
    df = pd.read_csv(path)

    # Padroniza nomes de colunas para minúsculas e remove espaços extras
    df.columns = [c.strip().lower().replace("/", "_").replace(" ", "_") for c in df.columns]

    logger.info("Colunas encontradas: %s", list(df.columns))
    logger.info("Total de linhas: %d", len(df))
    return df


def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Mapeia as colunas do dataset Kaggle para o schema da tabela.
    Colunas originais esperadas:
        id, room_id/device_id, noted_date, temp, out/in
    Após normalização do cabeçalho ficam:
        id, room_id_device_id, noted_date, temp, out_in
    """
    rename_map = {
        "room_id_device_id": "device_id",  # variante com /device_id no header
        "room_id_id": "device_id",          # variante encontrada no CSV real
        "out_in": "location",
    }
    df = df.rename(columns=rename_map)

    # Converte tipos
    df["noted_date"] = pd.to_datetime(df["noted_date"], dayfirst=True, errors="coerce")
    df["temp"] = pd.to_numeric(df["temp"], errors="coerce")

    # Remove linhas com valores nulos em colunas essenciais
    before = len(df)
    df = df.dropna(subset=["device_id", "noted_date", "temp", "location"])
    dropped = before - len(df)
    if dropped:
        logger.warning("Removidas %d linhas com valores nulos.", dropped)

    # Garante que apenas as colunas do schema estejam presentes
    df = df[["id", "device_id", "noted_date", "temp", "location"]]
    return df


def create_table(engine) -> None:
    """Cria a tabela no banco de dados caso não exista."""
    with engine.connect() as conn:
        conn.execute(text(CREATE_TABLE_SQL))
        conn.commit()
    logger.info("Tabela '%s' verificada/criada com sucesso.", TABLE_NAME)


def insert_data(df: pd.DataFrame, engine) -> None:
    """Insere os dados no PostgreSQL usando pandas to_sql."""
    logger.info("Inserindo %d registros na tabela '%s'...", len(df), TABLE_NAME)
    df.to_sql(
        TABLE_NAME,
        engine,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000,
    )
    logger.info("Inserção concluída.")


def create_views(engine) -> None:
    """Cria (ou recria) as views SQL no banco de dados."""
    logger.info("Criando views SQL...")
    with engine.connect() as conn:
        conn.execute(text(VIEWS_SQL))
        conn.commit()
    logger.info("Views criadas com sucesso.")


def main():
    # Cria engine SQLAlchemy
    engine = create_engine(DATABASE_URL, echo=False)

    # Cria a tabela
    create_table(engine)

    # Lê e normaliza o CSV
    df_raw = read_csv(CSV_PATH)
    df = normalize_dataframe(df_raw)

    # Insere os dados
    insert_data(df, engine)

    # Cria as views
    create_views(engine)

    logger.info("Pipeline de ingestão finalizado com sucesso!")


if __name__ == "__main__":
    main()
