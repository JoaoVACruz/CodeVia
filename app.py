import streamlit as st
import pandas as pd
import osmnx as ox
import simplekml
from pyproj import Transformer
from shapely.geometry import LineString
import os
import zipfile

# 1. Configuração Visual da Página (Aba do Navegador)
st.set_page_config(
    page_title="Gerador de Rotas KML - MA",
    page_icon="🗺️",
    layout="centered"
)

# 2. Função de Conversão de Coordenadas (UTM 23S -> WGS84)
def converter_coordenadas(lat, lon, sistema):
    try:
        if str(sistema).lower() == 'decimal':
            return float(lat), float(lon)
        elif 'utm' in str(sistema).lower():
            transformer = Transformer.from_crs("EPSG:31983", "EPSG:4326")
            lat_dec, lon_dec = transformer.transform(float(lon), float(lat))
            return lat_dec, lon_dec
    except Exception:
        return None, None
    return None, None

# 3. Lógica de Extração e Cache do Mapa (Roda apenas 1x ao iniciar o servidor)
@st.cache_resource(show_spinner=False)
def inicializar_mapa():
    caminho_mapa = 'mapa_maranhao.graphml'
    caminho_zip = 'mapa_maranhao.zip'
    
    # Se o arquivo matemático não foi extraído ainda, descompacta o ZIP do GitHub
    if not os.path.exists(caminho_mapa):
        if os.path.exists(caminho_zip):
            with zipfile.ZipFile(caminho_zip, 'r') as zip_ref:
                zip_ref.extractall()
        else:
            st.error("Arquivo 'mapa_maranhao.zip' não foi encontrado no diretório do aplicativo!")
            return None
            
    # Blindagem para carregar o arquivo independente da versão do OSMnx no servidor
    try:
        return ox.io.load_graphml(caminho_mapa)
    except AttributeError:
        return ox.load_graphml(caminho_mapa)

# --- CONSTRUÇÃO DA INTERFACE WEB ---

st.title("🗺️ Conversor de Traçados Viários - Maranhão")
st.markdown("""
Esta ferramenta web processa caminhos rodoviários e urbanos utilizando o banco de dados geográfico unificado do Estado do Maranhão.
* **Formato exigido:** Arquivo `.csv` separado por vírgulas.
* **Colunas obrigatórias:** `lat_ini`, `lon_ini`, `lat_fim`, `lon_fim`, `sistema_coord`, `nome_via`
""")

# Carregamento assíncrono do mapa na RAM do servidor
with st.spinner("Carregando malha rodoviária do Maranhão na memória... Aguarde (Isso ocorre apenas uma vez)."):
    G = inicializar_mapa()

if G is not None:
    st.success("✓ Mapa do Estado carregado e pronto para roteamento!")
    
    # Caixa de Upload de arquivo customizada do Streamlit
    arquivo_csv = st.file_uploader("Arraste ou selecione seu arquivo CSV aqui", type=['csv'])
    
    if arquivo_csv is not None:
        df = pd.read_csv(arquivo_csv)
        
        st.subheader("📊 Prévia dos Dados Enviados")
        st.dataframe(df.head(3), use_container_width=True)
        
        # Botão de Execução Principal
        if st.button("Calcular Rotas e Gerar KML", type="primary"):
            Progresso = st.progress(0, text="Convertendo coordenadas...")
            
            coords_processadas = []
            for idx, row in df.iterrows():
                lat1, lon1 = converter_coordenadas(row['lat_ini'], row['lon_ini'], row['sistema_coord'])
                lat2, lon2 = converter_coordenadas(row['lat_fim'], row['lon_fim'], row['sistema_coord'])
                coords_processadas.append({'lat1': lat1, 'lon1': lon1, 'lat2': lat2, 'lon2': lon2})
            
            df_proc = pd.DataFrame(coords_processadas)
            kml = simplekml.Kml()
            
            total_vias = len(df)
            erros_encontrados = 0
            
            # Loop de Roteamento Geográfico
            for i, row in df.iterrows():
                # Atualiza a barra de progresso dinamicamente na tela
                pct = int(((i + 1) / total_vias) * 100)
                Progresso.progress(pct, text=f"Processando via {i+1} de {total_vias}: {row['nome_via']}")
                
                try:
                    lat1, lon1 = df_proc.loc[i, 'lat1'], df_proc.loc[i, 'lon1']
                    lat2, lon2 = df_proc.loc[i, 'lat2'], df_proc.loc[i, 'lon2']

                    # Projeta os pontos no nó de estrada mais próximo
                    orig = ox.nearest_nodes(G, lon1, lat1)
                    dest = ox.nearest_nodes(G, lon2, lat2)

                    # Calcula o caminho mínimo usando os nós
                    rota = ox.shortest_path(G, orig, dest, weight='length')

                    # Extração da geometria real (curvas das ruas)
                    coords_detalhadas = []
                    for u, v in zip(rota[:-1], rota[1:]):
                        edge_data = G.get_edge_data(u, v)
                        if edge_data:
                            dados_rua = min(edge_data.values(), key=lambda x: x.get('length', 0))
                            if 'geometry' in dados_rua:
                                pts = list(dados_rua['geometry'].coords)
                                if coords_detalhadas:
                                    coords_detalhadas.extend(pts[1:])
                                else:
                                    coords_detalhadas.extend(pts)
                            else:
                                p1 = (G.nodes[u]['x'], G.nodes[u]['y'])
                                p2 = (G.nodes[v]['x'], G.nodes[v]['y'])
                                if coords_detalhadas:
                                    coords_detalhadas.append(p2)
                                else:
                                    coords_detalhadas.extend([p1, p2])

                    # Interpolação geométrica de suavização (pontos a cada 5 metros)
                    linha_geometria = LineString(coords_detalhadas)
                    num_pontos = int(linha_geometria.length / 0.000045)

                    if num_pontos >= 2:
                        pontos_suaves = [linha_geometria.interpolate(j/num_pontos, normalized=True) for j in range(num_pontos + 1)]
                        coords_rota = [(p.x, p.y) for p in pontos_suaves]
                    else:
                        coords_rota = coords_detalhadas

                    ls = kml.newlinestring(name=row['nome_via'])
                    ls.coords = coords_rota

                except Exception:
                    # Rota Fallback em linha reta caso a via esteja isolada no mapa
                    erros_encontrados += 1
                    ls = kml.newlinestring(name=f"{row['nome_via']} (Linha Reta)")
                    ls.coords = [(df_proc.loc[i, 'lon1'], df_proc.loc[i, 'lat1']),
                                 (df_proc.loc[i, 'lon2'], df_proc.loc[i, 'lat2'])]

                # Estilização das linhas (Azul, espessura 3.0)
                ls.style.linestyle.color = 'ffff0000'
                ls.style.linestyle.width = 3.0

            # Salva o arquivo temporário no container da nuvem
            nome_saida = "Rotas_Maranhao_Processado.kml"
            kml.save(nome_saida)
            
            # Avisos de conclusão na tela
            if erros_encontrados > 0:
                st.warning(f"Processo concluído com {erros_encontrados} fallback(s) em linha reta (vias sem conexão direta detectadas).")
            else:
                st.success("✅ Todas as rotas foram calculadas e mapeadas com perfeição!")
            
            # Criação do Botão de Download nativo na Interface Web
            with open(nome_saida, "rb") as file:
                st.download_button(
                    label="⬇️ Baixar Arquivo KML Final",
                    data=file,
                    file_name="Malha_Vias_Maranhao.kml",
                    mime="application/vnd.google-earth.kml+xml"
                )
else:
    st.error("Falha crítica: O motor de mapas não pôde ser inicializado.")