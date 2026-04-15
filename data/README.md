# Dados – Dataset de Temperaturas IoT

## Dataset utilizado

**IOT-temp (Kaggle)**  
URL: https://www.kaggle.com/datasets/atulanandjha/temperature-readings-iot-devices

### Como baixar

1. Acesse o link acima (é necessário ter uma conta no Kaggle).  
2. Clique em **Download** e salve o arquivo `IOT-temp.csv` nesta pasta (`data/`).  
3. Certifique-se de que o caminho `data/IOT-temp.csv` está correto na variável `CSV_PATH` do arquivo `.env`.

### Estrutura esperada do CSV

| Coluna              | Tipo       | Descrição                              |
|---------------------|------------|----------------------------------------|
| `id`                | string     | Identificador único da leitura         |
| `room_id/device_id` | string     | Identificador do dispositivo/ambiente  |
| `noted_date`        | datetime   | Data e hora da leitura                 |
| `temp`              | float      | Temperatura em graus Celsius           |
| `out/in`            | string     | Localização: `In` (interno) ou `Out` (externo) |

### Sobre o dataset

- Contém leituras reais de sensores de temperatura em ambientes internos e externos.  
- Período de coleta: aproximadamente 3 meses.  
- Mais de 97 000 registros distribuídos entre múltiplos dispositivos.  
- Ideal para identificar padrões de temperatura, anomalias e variações sazonais.
