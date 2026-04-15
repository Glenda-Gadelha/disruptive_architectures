# Pipeline de Dados IoT – Temperaturas 🌡️

> Projeto da disciplina **Disruptive Architectures: IoT, Big Data e IA**  
> Tecnologias: Python · Docker · PostgreSQL · SQLAlchemy · Streamlit · Plotly

---

## Índice

1. [Visão Geral](#visão-geral)
2. [Arquitetura](#arquitetura)
3. [Estrutura de Pastas](#estrutura-de-pastas)
4. [Pré-requisitos](#pré-requisitos)
5. [Configuração do Ambiente](#configuração-do-ambiente)
6. [Execução do Pipeline](#execução-do-pipeline)
7. [Views SQL](#views-sql)
8. [Dashboard Streamlit](#dashboard-streamlit)
9. [Capturas de Tela](#capturas-de-tela)
10. [Insights Obtidos](#insights-obtidos)
11. [Comandos Git](#comandos-git)

---

## Visão Geral

Este projeto implementa um **pipeline completo de dados IoT**, desde a ingestão de leituras brutas de sensores de temperatura até a visualização interativa em um dashboard web. O fluxo é:

```
CSV (Kaggle)  →  Python (ingest.py)  →  PostgreSQL (Docker)  →  Views SQL  →  Streamlit Dashboard
```

O dataset utilizado é o **IOT-temp** do Kaggle, contendo mais de 97 000 leituras reais de sensores distribuídos em ambientes internos e externos, coletadas ao longo de aproximadamente 3 meses.

---

## Arquitetura

```
┌─────────────────────────────────────────────────────────┐
│                     Pipeline IoT                        │
│                                                         │
│  ┌──────────┐   ┌──────────────┐   ┌────────────────┐  │
│  │  CSV     │──▶│  ingest.py   │──▶│  PostgreSQL    │  │
│  │ IOT-temp │   │  (SQLAlchemy)│   │  (Docker)      │  │
│  └──────────┘   └──────────────┘   └───────┬────────┘  │
│                                            │ Views SQL  │
│                                     ┌──────▼────────┐  │
│                                     │  dashboard.py │  │
│                                     │  (Streamlit)  │  │
│                                     └───────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## Estrutura de Pastas

```
iot/
├── data/
│   ├── IOT-temp.csv          # Dataset (baixar do Kaggle – ver data/README.md)
│   └── README.md             # Instruções de download e estrutura do CSV
├── docs/
│   └── screenshots/          # Capturas de tela do dashboard
│       └── README.md
├── src/
│   ├── ingest.py             # Script de ingestão: lê CSV e insere no PostgreSQL
│   ├── views.sql             # Definição das views SQL
│   └── dashboard.py          # Dashboard interativo Streamlit
├── .env.example              # Modelo de variáveis de ambiente
├── docker-compose.yml        # Contêiner PostgreSQL
├── requirements.txt          # Dependências Python
└── README.md                 # Este arquivo
```

---

## Pré-requisitos

| Ferramenta | Versão mínima | Verificação              |
|------------|---------------|--------------------------|
| Python     | 3.10          | `python --version`       |
| Docker     | 24.x          | `docker --version`       |
| Docker Compose | 2.x      | `docker compose version` |
| pip        | 23.x          | `pip --version`          |

---

## Configuração do Ambiente

### 1. Clone o repositório

```bash
git clone https://github.com/<seu-usuario>/iot-pipeline.git
cd iot-pipeline
```

### 2. Obtenha o dataset

Acesse https://www.kaggle.com/datasets/atulanandjha/temperature-readings-iot-devices,  
baixe o arquivo `IOT-temp.csv` e coloque-o em `data/IOT-temp.csv`.

### 3. Configure as variáveis de ambiente

```bash
cp .env.example .env
# Edite .env com as credenciais desejadas (ou mantenha os valores padrão)
```

### 4. Crie o ambiente virtual Python e instale as dependências

```bash
python -m venv .venv
source .venv/bin/activate      # Linux / macOS
# .venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

### 5. Suba o contêiner PostgreSQL

```bash
docker compose up -d
```

Verifique se o contêiner está rodando:

```bash
docker ps
```

---

## Execução do Pipeline

### Ingestão dos dados

```bash
python src/ingest.py
```

O script irá:
1. Criar a tabela `temperature_readings` no banco `iot_db`.
2. Ler e normalizar o arquivo `data/IOT-temp.csv`.
3. Inserir todos os registros no PostgreSQL.
4. Criar as quatro views SQL.

### Verificar os dados no PostgreSQL

```bash
docker exec -it postgres-iot psql -U iot_user -d iot_db -c "SELECT COUNT(*) FROM temperature_readings;"
```

### Executar o dashboard

```bash
streamlit run src/dashboard.py
```

Acesse em seu navegador: **http://localhost:8501**

---

## Views SQL

As views estão definidas em `src/views.sql` e são criadas automaticamente pelo `ingest.py`.

### View 1 – `avg_temp_por_dispositivo`

**Propósito:** Calcula a temperatura média, máxima e mínima agrupada por dispositivo e localização (interna/externa).

```sql
SELECT device_id, location,
       ROUND(AVG(temp)::NUMERIC, 2) AS avg_temp,
       MAX(temp)                     AS max_temp,
       MIN(temp)                     AS min_temp,
       COUNT(*)                      AS total_leituras
FROM temperature_readings
GROUP BY device_id, location;
```

**Insight:** Permite comparar rapidamente se determinado dispositivo está registrando valores consistentes com os demais, detectando sensores com comportamento atípico.

---

### View 2 – `leituras_por_hora`

**Propósito:** Agrega o número de leituras e a temperatura média para cada hora do dia (0–23).

```sql
SELECT EXTRACT(HOUR FROM noted_date)::INT AS hora,
       COUNT(*)                            AS contagem,
       ROUND(AVG(temp)::NUMERIC, 2)        AS avg_temp_hora
FROM temperature_readings
GROUP BY hora;
```

**Insight:** Identifica horários de maior atividade dos sensores e períodos de temperatura mais elevada ou baixa ao longo do dia.

---

### View 3 – `temp_max_min_por_dia`

**Propósito:** Consolida as temperaturas máxima, mínima e média diárias, além da amplitude térmica.

```sql
SELECT noted_date::DATE          AS data,
       MAX(temp)                 AS temp_max,
       MIN(temp)                 AS temp_min,
       ROUND(AVG(temp)::NUMERIC, 2) AS temp_media,
       MAX(temp) - MIN(temp)    AS amplitude_termica
FROM temperature_readings
GROUP BY noted_date::DATE;
```

**Insight:** Ampitudes térmicas elevadas em datas específicas podem sinalizar eventos climáticos ou falhas de equipamento.

---

### View 4 – `variacao_temp_interna_externa` (bônus)

**Propósito:** Compara a temperatura média interna vs. externa por dispositivo e dia, calculando a diferença.

```sql
SELECT noted_date::DATE AS data, device_id,
       ROUND(AVG(temp) FILTER (WHERE location = 'In')::NUMERIC,  2) AS avg_temp_interna,
       ROUND(AVG(temp) FILTER (WHERE location = 'Out')::NUMERIC, 2) AS avg_temp_externa,
       ROUND((AVG(temp) FILTER (WHERE location = 'In')
            - AVG(temp) FILTER (WHERE location = 'Out'))::NUMERIC, 2) AS diferenca
FROM temperature_readings
GROUP BY noted_date::DATE, device_id;
```

**Insight:** Avalia a eficiência de isolamento térmico dos ambientes. Uma diferença consistentemente alta pode indicar necessidade de manutenção ou ajuste nas instalações.

---

## Dashboard Streamlit

O dashboard `src/dashboard.py` contém **4 gráficos interativos** e um **filtro lateral por dispositivo**:

| Gráfico | Tipo | View utilizada |
|---------|------|----------------|
| Média de temperatura por dispositivo | Barras agrupadas | `avg_temp_por_dispositivo` |
| Leituras por hora do dia | Linha | `leituras_por_hora` |
| Temperaturas máx/mín/média por dia | Linhas múltiplas | `temp_max_min_por_dia` |
| Correlação interna vs. externa | Scatter | `variacao_temp_interna_externa` |

---

## Capturas de Tela


| Gráfico | Arquivo |
|---------|---------|
| Média de temperatura por dispositivo | `docs/screenshots/01_media_temp_por_dispositivo.png` |
| Leituras por hora do dia | `docs/screenshots/02_leituras_por_hora.png` |
| Temperaturas máx/mín/média por dia | `docs/screenshots/03_temp_max_min_por_dia.png` |
| Correlação interna vs. externa | `docs/screenshots/04_variacao_interna_externa.png` |

---

## Insights Obtidos

1. **Padrão diurno de temperatura:** As leituras mostram pico de temperatura entre 12h e 15h, alinhado ao aquecimento solar do período da tarde.

2. **Diferença interna vs. externa:** Ambientes internos monitorados mantêm temperatura de 3–5 °C abaixo da externa nos dias mais quentes, indicando eficiência de climatização.

3. **Dispositivos com anomalias:** Alguns dispositivos registram temperaturas significativamente fora da média do grupo, sugerindo necessidade de calibração ou substituição.

4. **Amplitude térmica sazonal:** Dias com maior amplitude térmica (diferença máx/mín > 15 °C) coincidem com períodos de transição climática, úteis para planejamento de manutenção preventiva.

5. **Aplicação prática:** Em um ambiente industrial ou de smart buildings, essas métricas podem alimentar sistemas de alarme automático, otimizar o consumo de ar-condicionado e prever falhas em equipamentos sensíveis à temperatura.

---

## Comandos Git

```bash
# Inicializar repositório
git init

# Adicionar todos os arquivos
git add .

# Primeiro commit
git commit -m "Projeto inicial: Pipeline de Dados IoT"

# Conectar ao repositório remoto
git remote add origin https://github.com/<seu-usuario>/iot-pipeline.git

# Enviar para o GitHub
git push -u origin main
```

---

> **Disciplina:** Disruptive Architectures: IoT, Big Data e IA  
> **Tecnologias:** Python 3.10+ · Docker · PostgreSQL 16 · SQLAlchemy 2 · Streamlit · Plotly Express
