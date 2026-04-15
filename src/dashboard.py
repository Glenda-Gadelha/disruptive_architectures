"""
dashboard.py
------------
Dashboard interativo de leituras de temperatura IoT.

Tecnologias: Streamlit, Plotly Express, SQLAlchemy, pandas.

Uso:
    streamlit run src/dashboard.py
"""

import os

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuração da página (deve ser o primeiro comando Streamlit)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Dashboard IoT – Temperaturas",
    page_icon="🌡️",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Carrega variáveis de ambiente
# ---------------------------------------------------------------------------
load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "iot_user")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "iot_password")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "iot_db")

DATABASE_URL = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# ---------------------------------------------------------------------------
# Conexão com o banco de dados (cacheada para melhor desempenho)
# ---------------------------------------------------------------------------
@st.cache_resource
def get_engine():
    """Retorna engine SQLAlchemy reutilizável."""
    return create_engine(DATABASE_URL, echo=False)


@st.cache_data(ttl=300)  # Cache de 5 minutos
def load_data(view_name: str) -> pd.DataFrame:
    """Carrega todos os registros de uma view ou tabela."""
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM {view_name}", engine)  # noqa: S608


# ---------------------------------------------------------------------------
# Sidebar – filtros globais
# ---------------------------------------------------------------------------
st.sidebar.title("Filtros")

# Carrega lista de dispositivos disponíveis
try:
    df_dispositivos = load_data("temperature_readings")[["device_id"]].drop_duplicates()
    dispositivos = sorted(df_dispositivos["device_id"].tolist())
    dispositivos_selecionados = st.sidebar.multiselect(
        "Dispositivos",
        options=dispositivos,
        default=dispositivos,
        help="Selecione um ou mais dispositivos para filtrar os gráficos.",
    )
except Exception as e:
    st.sidebar.error(f"Não foi possível carregar dispositivos: {e}")
    dispositivos_selecionados = []

st.sidebar.markdown("---")
st.sidebar.info(
    "Execute `python src/ingest.py` para carregar os dados antes de abrir o dashboard."
)

# ---------------------------------------------------------------------------
# Cabeçalho principal
# ---------------------------------------------------------------------------
st.title("🌡️ Dashboard de Temperaturas IoT")
st.caption(
    "Visualização interativa das leituras de sensores de temperatura – "
    "Pipeline IoT com Docker, PostgreSQL e Streamlit."
)
st.markdown("---")

# ---------------------------------------------------------------------------
# Métricas de resumo (KPIs)
# ---------------------------------------------------------------------------
try:
    df_readings = load_data("temperature_readings")
    if dispositivos_selecionados:
        df_readings = df_readings[df_readings["device_id"].isin(dispositivos_selecionados)]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Leituras", f"{len(df_readings):,}")
    col2.metric("Dispositivos Ativos", df_readings["device_id"].nunique())
    col3.metric(
        "Temperatura Máxima",
        f"{df_readings['temp'].max():.1f} °C",
    )
    col4.metric(
        "Temperatura Mínima",
        f"{df_readings['temp'].min():.1f} °C",
    )
except Exception as e:
    st.error(f"Erro ao carregar métricas: {e}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Gráfico 1 – Média de temperatura por dispositivo
# ---------------------------------------------------------------------------
st.header("📊 Média de Temperatura por Dispositivo")
st.markdown(
    "Comparação da temperatura média registrada por cada sensor, "
    "separada por localização (interna vs. externa)."
)

try:
    df_avg = load_data("avg_temp_por_dispositivo")
    if dispositivos_selecionados:
        df_avg = df_avg[df_avg["device_id"].isin(dispositivos_selecionados)]

    fig1 = px.bar(
        df_avg,
        x="device_id",
        y="avg_temp",
        color="location",
        barmode="group",
        text_auto=".1f",
        color_discrete_map={"In": "#1f77b4", "Out": "#ff7f0e"},
        labels={
            "device_id": "Dispositivo",
            "avg_temp": "Temperatura Média (°C)",
            "location": "Localização",
        },
        title="Temperatura Média por Dispositivo e Localização",
    )
    fig1.update_layout(xaxis_tickangle=-30)
    st.plotly_chart(fig1, use_container_width=True)
except Exception as e:
    st.error(f"Erro ao carregar gráfico 1: {e}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Gráfico 2 – Leituras por hora do dia
# ---------------------------------------------------------------------------
st.header("🕐 Contagem de Leituras por Hora do Dia")
st.markdown(
    "Volume de registros coletados em cada hora do dia, revelando os "
    "padrões de atividade dos sensores ao longo de 24 horas."
)

try:
    df_hora = load_data("leituras_por_hora")

    fig2 = px.line(
        df_hora,
        x="hora",
        y="contagem",
        markers=True,
        labels={"hora": "Hora do Dia", "contagem": "Nº de Leituras"},
        title="Volume de Leituras por Hora",
    )
    fig2.update_xaxes(dtick=1, range=[0, 23])
    st.plotly_chart(fig2, use_container_width=True)
except Exception as e:
    st.error(f"Erro ao carregar gráfico 2: {e}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Gráfico 3 – Temperaturas máximas e mínimas por dia
# ---------------------------------------------------------------------------
st.header("📅 Temperaturas Máximas e Mínimas por Dia")
st.markdown(
    "Evolução diária das temperaturas extremas registradas, permitindo "
    "identificar tendências, anomalias e amplitude térmica ao longo do tempo."
)

try:
    df_dia = load_data("temp_max_min_por_dia")
    df_dia["data"] = pd.to_datetime(df_dia["data"])

    fig3 = px.line(
        df_dia,
        x="data",
        y=["temp_max", "temp_min", "temp_media"],
        labels={
            "data": "Data",
            "value": "Temperatura (°C)",
            "variable": "Métrica",
        },
        color_discrete_map={
            "temp_max": "#d62728",
            "temp_min": "#1f77b4",
            "temp_media": "#2ca02c",
        },
        title="Variação Diária de Temperatura (Máx / Mín / Média)",
    )
    st.plotly_chart(fig3, use_container_width=True)
except Exception as e:
    st.error(f"Erro ao carregar gráfico 3: {e}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Gráfico 4 – Diferença interna vs. externa por dispositivo
# ---------------------------------------------------------------------------
st.header("🏠 Diferença de Temperatura: Interna vs. Externa")
st.markdown(
    "Comparação entre a média de temperatura dentro e fora dos ambientes "
    "monitorados. Diferenças elevadas podem indicar falhas de isolamento "
    "ou eventos climáticos extremos."
)

try:
    df_var = load_data("variacao_temp_interna_externa")
    if dispositivos_selecionados:
        df_var = df_var[df_var["device_id"].isin(dispositivos_selecionados)]

    df_var["data"] = pd.to_datetime(df_var["data"])

    fig4 = px.scatter(
        df_var,
        x="avg_temp_externa",
        y="avg_temp_interna",
        color="device_id",
        size="diferenca",
        hover_data=["data", "diferenca"],
        labels={
            "avg_temp_externa": "Temperatura Externa Média (°C)",
            "avg_temp_interna": "Temperatura Interna Média (°C)",
            "device_id": "Dispositivo",
            "diferenca": "Diferença (°C)",
        },
        title="Correlação entre Temperatura Interna e Externa por Dispositivo",
    )
    st.plotly_chart(fig4, use_container_width=True)
except Exception as e:
    st.error(f"Erro ao carregar gráfico 4: {e}")

st.markdown("---")

# ---------------------------------------------------------------------------
# Tabela de dados brutos (expansível)
# ---------------------------------------------------------------------------
with st.expander("🗃️ Ver dados brutos (primeiras 500 linhas)"):
    try:
        df_raw = load_data("temperature_readings").head(500)
        if dispositivos_selecionados:
            df_raw = df_raw[df_raw["device_id"].isin(dispositivos_selecionados)]
        st.dataframe(df_raw, use_container_width=True)
    except Exception as e:
        st.error(f"Erro ao carregar dados brutos: {e}")

st.caption("Pipeline IoT – Disruptive Architectures: IoT, Big Data e IA")
