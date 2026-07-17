# 🗺️ CodeVia — Conversor de Traçados Viários do Maranhão

O **CodeVia** é um web aplicativo desenvolvido em Python (Streamlit) projetado para automatizar a geração de arquivos geográficos `.kml` (Google Earth) a partir de listas de vias urbanas e rurais do Estado do Maranhão.

Ao contrário de geradores de rotas tradicionais, o CodeVia utiliza a malha viária real de alta precisão do OpenStreetMap integrada localmente via `OSMnx`. Isso permite traçar as curvas e geometrias exatas das estradas do Maranhão de forma estática e ultra rápida, eliminando a dependência de APIs pagas (como Google Maps) ou limites de requisições de internet.

🔗 **Acesse o Aplicativo:** [https://codevia.streamlit.app/](https://codevia.streamlit.app/)

---

## ✨ Funcionalidades

* 🧠 **Processamento em Memória:** Cache inteligente que carrega 100% da malha viária urbana e rural do Maranhão sem estourar a memória RAM do servidor.
* 🌐 **Suporte Multi-Sistemas:** Aceita coordenadas em Graus Decimais (WGS84) e coordenadas planas UTM (Sirgas 2000 / UTM Zona 23S).
* 📐 **Interpolação de Suavização:** Aplica algoritmos geométricos para suavizar as curvas das estradas com pontos a cada 5 metros, gerando traçados limpos e profissionais no Google Earth.
* ⚠️ **Mecanismo de Fallback:** Caso uma estrada rural esteja isolada geograficamente na malha do mapa, o sistema cria automaticamente uma linha reta de segurança para evitar falhas no arquivo final.

---

## 📊 Formatação do Arquivo CSV de Entrada

Para que o aplicativo processe as vias corretamente, o arquivo carregado deve ser um formato `.csv` (separado por vírgulas) contendo exatamente a estrutura abaixo:

### Colunas Obrigatórias (Ordem Estrita):
1. `nome_via`: O nome ou identificador da rua/estrada (ex: *Avenida Central*).
2. `lat_ini`: Latitude do ponto de início (ou *Northing* para UTM).
3. `lon_ini`: Longitude do ponto de início (ou *Easting* para UTM).
4. `lat_fim`: Latitude do ponto final (ou *Northing* para UTM).
5. `lon_fim`: Longitude do ponto final (ou *Easting* para UTM).
6. `sistema_coord`: Identificador do sistema de entrada. Use exclusivamente **`decimal`** ou **`utm_23s`**.

### ⚠️ Regras Cruciais de Higienização de Dados:
* **Separador Decimal:** Use sempre **PONTO (.)** para decimais nos números (ex: `-4.44562` ou `9585956.0`). Nunca use vírgula.
* **Coordenadas Decimais:** Valores no Hemisfério Sul (S) e Oeste (W) devem ser inseridos como números **NEGATIVOS** (ex: `-4.123`, `-43.456`).
* **Coordenadas UTM:** Mapeie o *Northing* (casa dos 9 milhões no MA) nas colunas `lat` e o *Easting* (casa dos 700 mil no MA) nas colunas `lon`.

### Exemplo de Estrutura do CSV:
```csv
nome_via,lat_ini,lon_ini,lat_fim,lon_fim,sistema_coord
MA-034 (Trecho Urbano),-4.87234,-43.35678,-4.88123,-43.34211,decimal
Estrada do Povoado Santa Luzia,9485956.0,710848.0,9486200.0,711100.0,utm_23s
