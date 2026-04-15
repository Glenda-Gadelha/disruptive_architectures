-- =============================================================================
-- views.sql
-- Schema: pipeline IoT – leituras de temperatura
-- =============================================================================
-- Execute este arquivo no banco iot_db após a criação da tabela principal:
--   psql -U iot_user -d iot_db -f src/views.sql
-- =============================================================================


-- -----------------------------------------------------------------------------
-- View 1 – avg_temp_por_dispositivo
-- Propósito: Calcula a temperatura média, máxima e mínima por dispositivo e
--            localização (interna/externa).  Permite comparar o comportamento
--            térmico de cada sensor de forma consolidada e identificar
--            dispositivos com leituras atípicas.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW avg_temp_por_dispositivo AS
SELECT
    device_id,
    location,
    ROUND(AVG(temp)::NUMERIC, 2)  AS avg_temp,
    MAX(temp)                      AS max_temp,
    MIN(temp)                      AS min_temp,
    COUNT(*)                       AS total_leituras
FROM temperature_readings
GROUP BY device_id, location
ORDER BY avg_temp DESC;


-- -----------------------------------------------------------------------------
-- View 2 – leituras_por_hora
-- Propósito: Agrega o volume de leituras por hora do dia (0–23).
--            Útil para identificar padrões de uso dos sensores ao longo do
--            dia e detectar horários de pico ou de baixa atividade.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW leituras_por_hora AS
SELECT
    EXTRACT(HOUR FROM noted_date)::INT AS hora,
    COUNT(*)                            AS contagem,
    ROUND(AVG(temp)::NUMERIC, 2)        AS avg_temp_hora
FROM temperature_readings
GROUP BY hora
ORDER BY hora;


-- -----------------------------------------------------------------------------
-- View 3 – temp_max_min_por_dia
-- Propósito: Consolida as temperaturas máxima, mínima e média diárias.
--            Permite acompanhar a variação térmica ao longo do tempo e
--            identificar dias com amplitudes térmicas incomuns, o que pode
--            indicar falhas de equipamentos ou eventos climáticos relevantes.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW temp_max_min_por_dia AS
SELECT
    noted_date::DATE               AS data,
    MAX(temp)                      AS temp_max,
    MIN(temp)                      AS temp_min,
    ROUND(AVG(temp)::NUMERIC, 2)   AS temp_media,
    MAX(temp) - MIN(temp)          AS amplitude_termica
FROM temperature_readings
GROUP BY noted_date::DATE
ORDER BY data;


-- -----------------------------------------------------------------------------
-- View 4 (bônus) – variacao_temp_interna_externa
-- Propósito: Compara a temperatura média interna vs. externa por dispositivo
--            e data, calculando a diferença entre os ambientes.  Auxilia na
--            avaliação da eficiência de isolamento dos espaços monitorados.
-- -----------------------------------------------------------------------------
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
