import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io
from datetime import datetime, timedelta
import re
from typing import Optional, Dict, List
import numpy as np

# Configuração da página
st.set_page_config(
    page_title="Sistema de Acompanhamento - Rezende Energia",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS customizado - Brand Rezende Energia
st.markdown("""
<style>
    :root {
        --primary-color: #1e3a8a;
        --secondary-color: #3b82f6;
        --accent-color: #10b981;
        --warning-color: #f59e0b;
        --danger-color: #ef4444;
        --success-color: #10b981;
    }

    .main-header {
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
        color: white;
        text-align: center;
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 20px rgba(30, 58, 138, 0.3);
    }

    .main-header h1 {
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }

    .main-header p {
        font-size: 1.2rem;
        opacity: 0.9;
        margin: 0;
    }

    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 4px solid var(--accent-color);
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
        transition: transform 0.2s ease;
    }

    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.15);
    }

    .status-verde { 
        background: linear-gradient(135deg, #10b981 0%, #34d399 100%);
        color: white; 
    }
    .status-amarelo { 
        background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
        color: white; 
    }
    .status-vermelho { 
        background: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
        color: white; 
    }

    .pep-card {
        background: white;
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 3px 15px rgba(0,0,0,0.1);
        border-left: 5px solid var(--secondary-color);
        transition: all 0.3s ease;
    }

    .pep-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.15);
    }

    .timeline-item {
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border-left: 4px solid #e5e7eb;
        transition: all 0.2s ease;
    }

    .timeline-completed {
        background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
        border-left-color: var(--success-color);
    }

    .timeline-current {
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        border-left-color: var(--warning-color);
        animation: pulse 2s infinite;
    }

    .timeline-pending {
        background: #f9fafb;
        border-left-color: #d1d5db;
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }

    .upload-section {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
        padding: 2rem;
        border-radius: 15px;
        border: 2px dashed var(--secondary-color);
        text-align: center;
        margin: 1rem 0;
    }

    .alert-critical {
        background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
        border: 2px solid var(--danger-color);
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
    }

    .alert-warning {
        background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
        border: 2px solid var(--warning-color);
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
    }

    .regional-badge {
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }

    .regional-centro { background: var(--success-color); color: white; }
    .regional-nordeste { background: var(--warning-color); color: white; }
    .regional-oeste { background: var(--secondary-color); color: white; }

    .stSelectbox > div > div {
        border-radius: 10px;
    }

    .stButton > button {
        border-radius: 10px;
        border: none;
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
        color: white;
        font-weight: 600;
        transition: all 0.3s ease;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(30, 58, 138, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# Definições do sistema
STATUS_HIERARCHY = {
    1: {"code": "ABER/ABER", "name": "Pendente Liberação", "date_col": None},
    2: {"code": "ABER/LOG", "name": "Aguardando Material", "date_col": 47},  # AV
    3: {"code": "LIB/LOG", "name": "Material Liberado", "date_col": 43},  # AR
    4: {"code": "LIB/ATEC", "name": "Liberada/Em Execução", "date_col": 46},  # AU
    5: {"code": "LIB/ENER", "name": "Obra Energizada", "date_col": 55},  # BD
    6: {"code": "LIB/CONC", "name": "Obra Concluída", "date_col": [48, 49]},  # AW, AX
    7: {"code": "LIB/COMS", "name": "Obra Comissionada", "date_col": [51, 50]},  # AZ, AY
    7.1: {"code": "LIB/DFEC", "name": "Obra Devolvida", "date_col": None},
    7.2: {"code": "LIB/DEV", "name": "Obra Devolvida", "date_col": None},
    8: {"code": "LIB/ENTE", "name": "Obra Devolvida", "date_col": None},
    9: {"code": "ENTE/CKCP", "name": "Obra Comissionada", "date_col": None},
    10: {"code": "ENCE/ENCE", "name": "Obra Comissionada", "date_col": 53}  # BB
}

VALID_SERVICES = [
    "Serviços de Construção",
    "Serv Abertura Fx Servidão",
    "Serviços de Transporte Contratado",
    "Serviços de Recadastramento de Consumido",
    "Sistema de Aterramento RD",
    "Serviços de Recadastramento de Redes",
    "Serviço de Identificação de Obras"
]

REGIONAL_MAP = {
    "2": "Nordeste",
    "4": "Oeste",
    "5": "Centro"
}

# Inicialização do session state
for key in ['base_plpt_processed', 'base_cji3_processed', 'merged_data', 'analysis_ready']:
    if key not in st.session_state:
        st.session_state[key] = None


def extract_regional_from_pep(pep_code: str) -> str:
    """Extrai a regional do código PEP"""
    try:
        parts = str(pep_code).split('.')
        if len(parts) >= 2:
            regional_num = parts[1]
            return REGIONAL_MAP.get(regional_num, "Desconhecida")
    except:
        pass
    return "Desconhecida"


def clean_pep_code(pep_code: str) -> str:
    """Remove os 2 últimos caracteres do código PEP da BASE CJI3"""
    return str(pep_code)[:-2] if len(str(pep_code)) > 2 else str(pep_code)


def get_status_priority(status: str) -> int:
    """Retorna a prioridade numérica do status"""
    for priority, info in STATUS_HIERARCHY.items():
        if info["code"] == status:
            return priority
    return 0


def calculate_days_in_status(current_date, status_date) -> int:
    """Calcula dias na etapa atual"""
    if pd.isna(status_date):
        return 0
    try:
        if isinstance(status_date, str):
            status_date = pd.to_datetime(status_date)
        return (datetime.now() - status_date).days
    except:
        return 0


def get_status_color(days_in_status: int, status: str) -> str:
    """Define cor baseada no tempo na etapa"""
    if "Devolvida" in status:
        return "vermelho"
    elif days_in_status <= 15:
        return "verde"
    elif days_in_status <= 30:
        return "amarelo"
    else:
        return "vermelho"


def get_date_from_row(row, col_index):
    """Helper function para extrair data de uma coluna específica"""
    try:
        if col_index < len(row):
            date_val = row.iloc[col_index]
            if pd.notna(date_val) and date_val != '':
                if isinstance(date_val, str):
                    return date_val
                elif hasattr(date_val, 'strftime'):
                    return date_val.strftime('%d/%m/%Y')
                else:
                    return str(date_val)
        return 'Pendente'
    except:
        return 'Pendente'


def process_base_plpt(df: pd.DataFrame) -> pd.DataFrame:
    """Processa a Base PLPT PA"""
    try:
        if len(df.columns) < 57:
            st.error(f"❌ Base PLPT deve ter pelo menos 57 colunas. Encontradas: {len(df.columns)}")
            return None

        # Filtra por REZENDE
        target_value = "REZENDE CONSTRUCAO E MANUTENCAO LTD"
        df_filtered = df[df.iloc[:, 13] == target_value].copy()  # Coluna N (14ª)

        if len(df_filtered) == 0:
            st.error("❌ Nenhum registro encontrado para REZENDE CONSTRUCAO E MANUTENCAO LTD")
            return None

        # Adiciona colunas calculadas
        df_filtered['regional'] = df_filtered.iloc[:, 6].apply(extract_regional_from_pep)  # Coluna G
        df_filtered['codigo_pep'] = df_filtered.iloc[:, 6]  # Coluna G
        df_filtered['municipio'] = df_filtered.iloc[:, 14]  # Coluna O
        df_filtered['status_atual'] = df_filtered.iloc[:, 37]  # Coluna AL
        df_filtered['data_status_atual'] = df_filtered.iloc[:, 39]  # Coluna AN
        df_filtered['responsavel'] = df_filtered.iloc[:, 56]  # Coluna BE

        # Calcula dias no status atual
        df_filtered['dias_no_status'] = df_filtered.apply(
            lambda row: calculate_days_in_status(datetime.now(), row['data_status_atual']), axis=1
        )

        # Adiciona cor do status
        df_filtered['cor_status'] = df_filtered.apply(
            lambda row: get_status_color(row['dias_no_status'], row['status_atual']), axis=1
        )

        return df_filtered

    except Exception as e:
        st.error(f"❌ Erro ao processar Base PLPT: {str(e)}")
        return None


def process_base_cji3(df: pd.DataFrame) -> pd.DataFrame:
    """Processa a BASE CJI3"""
    try:
        if len(df.columns) < 14:
            st.error(f"❌ BASE CJI3 deve ter pelo menos 14 colunas. Encontradas: {len(df.columns)}")
            return None

        # Filtra por tipos de serviços válidos
        df_filtered = df[df.iloc[:, 5].isin(VALID_SERVICES)].copy()  # Coluna F

        if len(df_filtered) == 0:
            st.error("❌ Nenhum serviço válido encontrado na BASE CJI3")
            return None

        # Limpa código PEP e adiciona colunas
        df_filtered['codigo_pep_original'] = df_filtered.iloc[:, 1]  # Coluna B
        df_filtered['codigo_pep_limpo'] = df_filtered.iloc[:, 1].apply(clean_pep_code)
        df_filtered['tipo_servico'] = df_filtered.iloc[:, 5]  # Coluna F
        df_filtered['valor_financeiro'] = pd.to_numeric(df_filtered.iloc[:, 13], errors='coerce')  # Coluna N

        # Agrupa por código PEP e soma valores
        df_grouped = df_filtered.groupby('codigo_pep_limpo').agg({
            'valor_financeiro': 'sum',
            'tipo_servico': lambda x: ', '.join(x.unique())
        }).reset_index()

        return df_grouped

    except Exception as e:
        st.error(f"❌ Erro ao processar BASE CJI3: {str(e)}")
        return None


def merge_data(df_plpt: pd.DataFrame, df_cji3: pd.DataFrame) -> pd.DataFrame:
    """Une as duas bases de dados"""
    try:
        # Merge baseado no código PEP
        df_merged = df_plpt.merge(
            df_cji3,
            left_on='codigo_pep',
            right_on='codigo_pep_limpo',
            how='left'
        )

        # Preenche valores nulos
        df_merged['valor_financeiro'] = df_merged['valor_financeiro'].fillna(0)
        df_merged['tipo_servico'] = df_merged['tipo_servico'].fillna("Não informado")

        return df_merged

    except Exception as e:
        st.error(f"❌ Erro ao unir as bases: {str(e)}")
        return None


def create_timeline_chart(df_row) -> go.Figure:
    """Cria gráfico de timeline para uma obra específica"""
    fig = go.Figure()

    # Coleta datas de cada etapa
    dates = []
    stages = []
    status_list = []

    current_status = df_row['status_atual']
    current_priority = get_status_priority(current_status)

    for priority, info in sorted(STATUS_HIERARCHY.items()):
        stage_name = f"{priority}. {info['name']}"
        stages.append(stage_name)

        # Determina cor baseada no status
        if priority < current_priority:
            status_list.append("Concluída")
        elif priority == current_priority:
            status_list.append("Atual")
        else:
            status_list.append("Pendente")

        # Busca data correspondente
        date_col = info.get('date_col')
        if date_col and not isinstance(date_col, list):
            try:
                date_value = df_row.iloc[date_col]
                dates.append(date_value if not pd.isna(date_value) else None)
            except:
                dates.append(None)
        elif isinstance(date_col, list):
            # Para etapas com múltiplas datas, usa a primeira disponível
            date_found = None
            for col in date_col:
                try:
                    date_value = df_row.iloc[col]
                    if not pd.isna(date_value):
                        date_found = date_value
                        break
                except:
                    continue
            dates.append(date_found)
        else:
            dates.append(None)

    # Cria gráfico
    colors = ['#10b981' if s == 'Concluída' else '#f59e0b' if s == 'Atual' else '#d1d5db' for s in status_list]

    fig.add_trace(go.Bar(
        y=stages,
        x=[1 if d else 0.3 for d in dates],
        orientation='h',
        marker_color=colors,
        text=[d.strftime('%d/%m/%Y') if d and not pd.isna(d) else 'Pendente' for d in dates],
        textposition='inside',
        hovertemplate='<b>%{y}</b><br>Data: %{text}<extra></extra>'
    ))

    fig.update_layout(
        title=f"Timeline - {df_row['codigo_pep']}",
        height=500,
        xaxis_title="Progresso",
        yaxis_title="Etapas",
        showlegend=False,
        plot_bgcolor='white'
    )

    return fig


# Header principal
st.markdown("""
<div class="main-header">
    <h1>⚡ Sistema de Acompanhamento de Medição</h1>
    <p>Rezende Energia - Controle de Obras e Processos</p>
</div>
""", unsafe_allow_html=True)

# Sidebar para upload
with st.sidebar:
    st.markdown("## 📂 Upload de Arquivos")

    # Upload Base PLPT
    uploaded_plpt = st.file_uploader(
        "📋 Base PLPT PA",
        type=['xlsx', 'xls'],
        key="plpt_uploader",
        help="Dados principais das obras"
    )

    # Upload Base CJI3
    uploaded_cji3 = st.file_uploader(
        "📋 BASE CJI3",
        type=['xlsx', 'xls'],
        key="cji3_uploader",
        help="Informações financeiras"
    )

    # Status do upload
    if uploaded_plpt:
        st.success("✅ Base PLPT PA carregada")
    if uploaded_cji3:
        st.success("✅ BASE CJI3 carregada")

    # Processamento automático quando ambos arquivos são carregados
    if uploaded_plpt and uploaded_cji3 and not st.session_state.analysis_ready:
        with st.spinner("🔄 Processando dados automaticamente..."):
            try:
                # Carrega arquivos
                df_plpt_raw = pd.read_excel(uploaded_plpt)
                df_cji3_raw = pd.read_excel(uploaded_cji3)

                # Processa dados
                df_plpt = process_base_plpt(df_plpt_raw)
                df_cji3 = process_base_cji3(df_cji3_raw)

                if df_plpt is not None and df_cji3 is not None:
                    df_merged = merge_data(df_plpt, df_cji3)

                    if df_merged is not None:
                        st.session_state.base_plpt_processed = df_plpt
                        st.session_state.base_cji3_processed = df_cji3
                        st.session_state.merged_data = df_merged
                        st.session_state.analysis_ready = True
                        st.success("✅ Dados processados com sucesso!")
                        st.rerun()
                    else:
                        st.error("❌ Erro ao unir as bases de dados")
                else:
                    st.error("❌ Erro no processamento dos arquivos")
            except Exception as e:
                st.error(f"❌ Erro no processamento: {str(e)}")

    # Botão para limpar dados e recomeçar
    if st.session_state.analysis_ready:
        st.markdown("---")
        if st.button("🔄 Carregar Novos Arquivos", help="Limpa os dados atuais e permite novo upload"):
            for key in ['base_plpt_processed', 'base_cji3_processed', 'merged_data', 'analysis_ready']:
                st.session_state[key] = None
            st.rerun()

# Verifica se dados estão prontos
if not st.session_state.analysis_ready:
    st.markdown("""
    <div class="upload-section">
        <h3>🚀 Bem-vindo ao Sistema de Acompanhamento</h3>
        <p>Para começar, faça upload das duas planilhas Excel na barra lateral:</p>
        <ul style="text-align: left; max-width: 500px; margin: 0 auto;">
            <li><strong>Base PLPT PA:</strong> Dados principais das obras</li>
            <li><strong>BASE CJI3:</strong> Informações financeiras</li>
        </ul>
        <p><em>Os dados serão processados automaticamente após o upload dos dois arquivos.</em></p>
    </div>
    """, unsafe_allow_html=True)
else:
    df = st.session_state.merged_data

    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <h3>🏗️ Total de Obras</h3>
            <h2>{len(df)}</h2>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        total_value = df['valor_financeiro'].sum()
        st.markdown(f"""
        <div class="metric-card">
            <h3>💰 Valor Total</h3>
            <h2>R$ {total_value:,.2f}</h2>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        obras_criticas = len(df[df['cor_status'] == 'vermelho'])
        st.markdown(f"""
        <div class="metric-card status-vermelho">
            <h3>🚨 Obras Críticas</h3>
            <h2>{obras_criticas}</h2>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        obras_ok = len(df[df['cor_status'] == 'verde'])
        st.markdown(f"""
        <div class="metric-card status-verde">
            <h3>✅ Obras no Prazo</h3>
            <h2>{obras_ok}</h2>
        </div>
        """, unsafe_allow_html=True)

    # Tabs para diferentes visualizações
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Dashboard", "🔍 Acompanhamento Individual", "📈 Análises", "📋 Relatórios"])

    with tab1:
        st.markdown("### 📊 Visão Geral das Obras")

        # Gráficos lado a lado
        col1, col2 = st.columns(2)

        with col1:
            # Distribuição por Regional
            regional_counts = df['regional'].value_counts()
            fig_regional = px.pie(
                values=regional_counts.values,
                names=regional_counts.index,
                title="Distribuição por Regional",
                color_discrete_sequence=['#10b981', '#f59e0b', '#3b82f6']
            )
            fig_regional.update_layout(height=400)
            st.plotly_chart(fig_regional, use_container_width=True)

        with col2:
            # Status atual das obras
            status_counts = df['status_atual'].value_counts().head(8)
            fig_status = px.bar(
                x=status_counts.values,
                y=status_counts.index,
                orientation='h',
                title="Status Atual das Obras",
                color=status_counts.values,
                color_continuous_scale='viridis'
            )
            fig_status.update_layout(height=400, showlegend=False)
            st.plotly_chart(fig_status, use_container_width=True)

        # Alertas críticos
        obras_criticas = df[df['cor_status'] == 'vermelho']
        if len(obras_criticas) > 0:
            st.markdown('<div class="alert-critical">', unsafe_allow_html=True)
            st.markdown("### 🚨 **ATENÇÃO: Obras Críticas Identificadas**")
            for _, obra in obras_criticas.head(5).iterrows():
                st.markdown(
                    f"- **{obra['codigo_pep']}** ({obra['municipio']}) - {obra['dias_no_status']} dias no status {obra['status_atual']}")
            st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown("### 🔍 Acompanhamento Individual por Código PEP")

        # Filtros
        col1, col2, col3 = st.columns(3)

        with col1:
            regional_filter = st.selectbox(
                "Filtrar por Regional",
                ["Todas"] + list(df['regional'].unique())
            )

        with col2:
            status_filter = st.selectbox(
                "Filtrar por Status",
                ["Todos"] + list(df['status_atual'].unique())
            )

        with col3:
            responsavel_filter = st.selectbox(
                "Filtrar por Responsável",
                ["Todos"] + list(df['responsavel'].dropna().unique())
            )

        # Aplica filtros
        df_filtered = df.copy()
        if regional_filter != "Todas":
            df_filtered = df_filtered[df_filtered['regional'] == regional_filter]
        if status_filter != "Todos":
            df_filtered = df_filtered[df_filtered['status_atual'] == status_filter]
        if responsavel_filter != "Todos":
            df_filtered = df_filtered[df_filtered['responsavel'] == responsavel_filter]

        st.markdown(f"#### 📊 **{len(df_filtered)} obras encontradas**")

        if len(df_filtered) > 0:
            # Cria tabela no formato Excel
            tabela_timeline = []

            for _, row in df_filtered.iterrows():
                linha_obra = {
                    'Código PEP': row.get('codigo_pep', 'N/A'),
                    'Município': row.get('municipio', 'N/A'),
                    'Regional': row.get('regional', 'N/A'),
                    'Responsável': row.get('responsavel', 'N/A'),
                    'Status Atual': row.get('status_atual', 'N/A'),
                    'Dias no Status': row.get('dias_no_status', 0),
                    'Valor (R$)': row.get('valor_financeiro', 0)
                }

                # Adiciona datas das etapas
                etapas_datas = {
                    '1. ABER/ABER': 'Aguardando definição',
                    '2. ABER/LOG': get_date_from_row(row, 47),  # AV
                    '3. LIB/LOG': get_date_from_row(row, 43),  # AR
                    '4. LIB/ATEC': get_date_from_row(row, 46),  # AU
                    '5. LIB/ENER': get_date_from_row(row, 55),  # BD
                    '6. LIB/CONC (1º)': get_date_from_row(row, 48),  # AW
                    '6. LIB/CONC (2º)': get_date_from_row(row, 49),  # AX
                    '7. LIB/COMS (1º)': get_date_from_row(row, 51),  # AZ
                    '7. LIB/COMS (2º)': get_date_from_row(row, 50),  # AY
                    '10. ENCE/ENCE': get_date_from_row(row, 53)  # BB
                }

                # Combina informações básicas com datas das etapas
                linha_obra.update(etapas_datas)
                tabela_timeline.append(linha_obra)

            # Converte para DataFrame
            df_timeline = pd.DataFrame(tabela_timeline)


            # Estilo da tabela
            def aplicar_estilo_timeline(val):
                """Aplica cores baseadas no conteúdo da célula"""
                if pd.isna(val) or val == '' or val == 'Pendente':
                    return 'background-color: #f8f9fa; color: #6c757d;'
                elif 'Aguardando' in str(val):
                    return 'background-color: #fff3cd; color: #856404;'
                elif isinstance(val, str) and ('/' in str(val) or '-' in str(val)):
                    return 'background-color: #d4edda; color: #155724; font-weight: bold;'
                else:
                    return ''


            # Formatar valores monetários
            if 'Valor (R$)' in df_timeline.columns:
                df_timeline['Valor (R$)'] = df_timeline['Valor (R$)'].apply(
                    lambda x: f"R$ {x:,.2f}" if pd.notnull(x) and x != 0 else "R$ 0,00"
                )

            # Exibe a tabela com estilo
            st.markdown("#### 📅 **Timeline de Etapas por Obra**")

            # Configuração de exibição
            column_config = {
                'Código PEP': st.column_config.TextColumn('🏗️ Código PEP', width='medium'),
                'Município': st.column_config.TextColumn('📍 Município', width='medium'),
                'Regional': st.column_config.TextColumn('🌍 Regional', width='small'),
                'Responsável': st.column_config.TextColumn('👤 Responsável', width='medium'),
                'Status Atual': st.column_config.TextColumn('📊 Status Atual', width='medium'),
                'Dias no Status': st.column_config.NumberColumn('⏱️ Dias', width='small'),
                'Valor (R$)': st.column_config.TextColumn('💰 Valor', width='medium'),
            }

            # Adiciona configuração para colunas de datas
            for col in df_timeline.columns:
                if any(etapa in col for etapa in ['ABER', 'LIB', 'ENCE']):
                    column_config[col] = st.column_config.TextColumn(col, width='small')

            st.dataframe(
                df_timeline,
                column_config=column_config,
                use_container_width=True,
                height=600,
                hide_index=True
            )

            # Opção de download da tabela
            st.markdown("---")
            col1, col2 = st.columns([3, 1])

            with col2:
                # Preparar dados para download
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df_timeline.to_excel(writer, sheet_name='Timeline_Obras', index=False)

                    # Formatação do Excel
                    workbook = writer.book
                    worksheet = writer.sheets['Timeline_Obras']

                    # Formato para header
                    header_format = workbook.add_format({
                        'bold': True,
                        'text_wrap': True,
                        'valign': 'top',
                        'fg_color': '#1e3a8a',
                        'font_color': 'white',
                        'border': 1
                    })

                    # Formato para datas preenchidas
                    date_format = workbook.add_format({
                        'bg_color': '#d4edda',
                        'font_color': '#155724',
                        'bold': True
                    })

                    # Aplicar formatação
                    for col_num, value in enumerate(df_timeline.columns.values):
                        worksheet.write(0, col_num, value, header_format)
                        worksheet.set_column(col_num, col_num, 12)

                st.download_button(
                    label="📥 Download Timeline Excel",
                    data=output.getvalue(),
                    file_name=f"timeline_obras_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        else:
            st.warning("⚠️ Nenhuma obra encontrada com os filtros selecionados.")

    with tab3:
        st.markdown("### 📈 Análises Avançadas")

        # Análise temporal
        col1, col2 = st.columns(2)

        with col1:
            # Tempo médio por status
            tempo_por_status = df.groupby('status_atual')['dias_no_status'].agg(['mean', 'count']).round(1)
            tempo_por_status.columns = ['Tempo Médio (dias)', 'Quantidade']

            fig_tempo = px.bar(
                tempo_por_status.reset_index(),
                x='status_atual',
                y='Tempo Médio (dias)',
                title="Tempo Médio por Status",
                color='Tempo Médio (dias)',
                color_continuous_scale='RdYlBu_r'
            )
            fig_tempo.update_xaxes(tickangle=45)
            st.plotly_chart(fig_tempo, use_container_width=True)

        with col2:
            # Análise financeira por regional
            valor_regional = df.groupby('regional')['valor_financeiro'].sum().reset_index()

            fig_financeiro = px.bar(
                valor_regional,
                x='regional',
                y='valor_financeiro',
                title="Valor Financeiro por Regional",
                color='valor_financeiro',
                color_continuous_scale='Blues'
            )
            fig_financeiro.update_layout(
                yaxis_title="Valor (R$)",
                xaxis_title="Regional"
            )
            st.plotly_chart(fig_financeiro, use_container_width=True)

        # Top responsáveis
        st.markdown("### 👥 Performance por Responsável")
        responsavel_stats = df.groupby('responsavel').agg({
            'codigo_pep': 'count',
            'valor_financeiro': 'sum',
            'dias_no_status': 'mean'
        }).round(2)
        responsavel_stats.columns = ['Qtd Obras', 'Valor Total (R$)', 'Tempo Médio (dias)']
        responsavel_stats = responsavel_stats.sort_values('Valor Total (R$)', ascending=False)

        st.dataframe(responsavel_stats, use_container_width=True)

    with tab4:
        st.markdown("### 📋 Relatórios e Exportação")

        # Seletor de tipo de relatório
        col1, col2 = st.columns([2, 1])

        with col1:
            tipo_relatorio = st.selectbox(
                "Selecione o tipo de relatório:",
                [
                    "Relatório Completo de Obras",
                    "Obras Críticas (Atrasadas)",
                    "Análise Financeira por Regional",
                    "Performance por Responsável",
                    "Timeline de Status",
                    "Obras Prontas para Medição"
                ]
            )

        with col2:
            formato_export = st.selectbox(
                "Formato de exportação:",
                ["Excel (.xlsx)", "CSV (.csv)"]
            )

        # Geração do relatório baseado na seleção
        if tipo_relatorio == "Relatório Completo de Obras":
            st.markdown("#### 📊 Relatório Completo de Obras")

            # Relatório detalhado
            relatorio_completo = df[[
                'codigo_pep', 'regional', 'municipio', 'status_atual',
                'dias_no_status', 'responsavel', 'valor_financeiro',
                'tipo_servico', 'cor_status'
            ]].copy()

            relatorio_completo['status_visual'] = relatorio_completo['cor_status'].map({
                'verde': '🟢 No Prazo',
                'amarelo': '🟡 Atenção',
                'vermelho': '🔴 Crítico'
            })

            # Estatísticas do relatório
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total de Obras", len(relatorio_completo))
            with col2:
                st.metric("Valor Total", f"R$ {relatorio_completo['valor_financeiro'].sum():,.2f}")
            with col3:
                st.metric("Tempo Médio", f"{relatorio_completo['dias_no_status'].mean():.1f} dias")

            st.dataframe(relatorio_completo, use_container_width=True, height=400)

        elif tipo_relatorio == "Obras Críticas (Atrasadas)":
            st.markdown("#### 🚨 Obras Críticas - Requerem Atenção Imediata")

            obras_criticas_detalhado = df[df['cor_status'] == 'vermelho'].copy()

            if len(obras_criticas_detalhado) > 0:
                # Ordenar por dias no status (mais críticos primeiro)
                obras_criticas_detalhado = obras_criticas_detalhado.sort_values('dias_no_status', ascending=False)

                st.markdown(f"**⚠️ {len(obras_criticas_detalhado)} obras identificadas como críticas**")

                # Alertas por obra crítica
                for idx, (_, obra) in enumerate(obras_criticas_detalhado.head(10).iterrows()):
                    st.markdown(f"""
                    <div class="alert-critical">
                        <strong>🏗️ {obra['codigo_pep']}</strong> - {obra['municipio']} ({obra['regional']})<br>
                        <strong>Status:</strong> {obra['status_atual']} - <strong>{obra['dias_no_status']} dias</strong><br>
                        <strong>Responsável:</strong> {obra['responsavel']}<br>
                        <strong>Valor:</strong> R$ {obra['valor_financeiro']:,.2f}
                    </div>
                    """, unsafe_allow_html=True)

                # Tabela completa
                st.markdown("##### 📋 Lista Completa de Obras Críticas")
                colunas_criticas = ['codigo_pep', 'municipio', 'regional', 'status_atual',
                                    'dias_no_status', 'responsavel', 'valor_financeiro']
                st.dataframe(obras_criticas_detalhado[colunas_criticas], use_container_width=True)

            else:
                st.success("🎉 Nenhuma obra crítica identificada! Todas as obras estão dentro do prazo esperado.")

        elif tipo_relatorio == "Análise Financeira por Regional":
            st.markdown("#### 💰 Análise Financeira por Regional")

            # Análise por regional
            analise_regional = df.groupby('regional').agg({
                'codigo_pep': 'count',
                'valor_financeiro': ['sum', 'mean'],
                'dias_no_status': 'mean'
            }).round(2)

            analise_regional.columns = ['Qtd Obras', 'Valor Total', 'Valor Médio', 'Tempo Médio (dias)']
            analise_regional['Participação (%)'] = (
                        analise_regional['Valor Total'] / analise_regional['Valor Total'].sum() * 100).round(1)

            # Reordena colunas
            analise_regional = analise_regional[
                ['Qtd Obras', 'Valor Total', 'Valor Médio', 'Participação (%)', 'Tempo Médio (dias)']]

            st.dataframe(analise_regional, use_container_width=True)

            # Gráfico de pizza financeiro
            fig_pizza = px.pie(
                values=analise_regional['Valor Total'],
                names=analise_regional.index,
                title="Distribuição Financeira por Regional",
                color_discrete_sequence=['#10b981', '#f59e0b', '#3b82f6']
            )
            st.plotly_chart(fig_pizza, use_container_width=True)

        elif tipo_relatorio == "Performance por Responsável":
            st.markdown("#### 👥 Performance Detalhada por Responsável")

            performance_responsavel = df.groupby('responsavel').agg({
                'codigo_pep': 'count',
                'valor_financeiro': 'sum',
                'dias_no_status': ['mean', 'max'],
            }).round(2)

            performance_responsavel.columns = ['Qtd Obras', 'Valor Total', 'Tempo Médio (dias)', 'Maior Atraso (dias)']

            # Adiciona indicadores de performance
            performance_responsavel['Status Performance'] = performance_responsavel['Tempo Médio (dias)'].apply(
                lambda x: '🟢 Excelente' if x <= 15 else '🟡 Bom' if x <= 30 else '🔴 Crítico'
            )

            performance_responsavel = performance_responsavel.sort_values('Valor Total', ascending=False)

            st.dataframe(performance_responsavel, use_container_width=True)

            # Top 5 responsáveis por valor
            top_responsaveis = performance_responsavel.head(5)
            fig_top = px.bar(
                top_responsaveis.reset_index(),
                x='responsavel',
                y='Valor Total',
                title="Top 5 Responsáveis por Valor Gerenciado",
                color='Valor Total',
                color_continuous_scale='Blues'
            )
            fig_top.update_xaxes(tickangle=45)
            st.plotly_chart(fig_top, use_container_width=True)

        elif tipo_relatorio == "Timeline de Status":
            st.markdown("#### ⏱️ Análise de Timeline por Status")

            # Análise temporal por status
            timeline_analise = df.groupby('status_atual').agg({
                'codigo_pep': 'count',
                'dias_no_status': ['mean', 'median', 'max'],
                'valor_financeiro': 'sum'
            }).round(2)

            timeline_analise.columns = ['Qtd Obras', 'Tempo Médio', 'Tempo Mediano', 'Maior Tempo', 'Valor Total']

            # Ordena por quantidade de obras
            timeline_analise = timeline_analise.sort_values('Qtd Obras', ascending=False)

            st.dataframe(timeline_analise, use_container_width=True)

            # Gráfico de dispersão tempo vs valor
            fig_scatter = px.scatter(
                df,
                x='dias_no_status',
                y='valor_financeiro',
                color='status_atual',
                size='valor_financeiro',
                hover_data=['codigo_pep', 'municipio', 'responsavel'],
                title="Relação: Tempo no Status vs Valor Financeiro",
                labels={'dias_no_status': 'Dias no Status Atual', 'valor_financeiro': 'Valor Financeiro (R$)'}
            )
            st.plotly_chart(fig_scatter, use_container_width=True)

        elif tipo_relatorio == "Obras Prontas para Medição":
            st.markdown("#### 📏 Obras Prontas para Medição")

            # Status que indicam obras prontas para medição
            status_medicao = ['LIB/CONC', 'LIB/COMS', 'ENCE/ENCE']
            obras_medicao = df[df['status_atual'].isin(status_medicao)].copy()

            if len(obras_medicao) > 0:
                st.success(f"✅ {len(obras_medicao)} obras identificadas como prontas para medição")

                # Valor total pronto para medição
                valor_total_medicao = obras_medicao['valor_financeiro'].sum()
                st.metric("💰 Valor Total Pronto para Medição", f"R$ {valor_total_medicao:,.2f}")

                # Agrupamento por status de medição
                medicao_por_status = obras_medicao.groupby('status_atual').agg({
                    'codigo_pep': 'count',
                    'valor_financeiro': 'sum'
                }).round(2)
                medicao_por_status.columns = ['Quantidade', 'Valor Total']

                st.dataframe(medicao_por_status, use_container_width=True)

                # Lista detalhada
                st.markdown("##### 📋 Lista Detalhada - Obras para Medição")
                colunas_medicao = ['codigo_pep', 'municipio', 'regional', 'status_atual',
                                   'dias_no_status', 'responsavel', 'valor_financeiro']
                st.dataframe(obras_medicao[colunas_medicao], use_container_width=True, height=400)

            else:
                st.warning("⚠️ Nenhuma obra identificada como pronta para medição no momento.")

        # Seção de exportação
        st.markdown("---")
        st.markdown("### 💾 Exportar Relatório")

        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            nome_arquivo = st.text_input(
                "Nome do arquivo:",
                value=f"relatorio_{tipo_relatorio.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M')}"
            )

        # Preparar dados para exportação baseado no tipo de relatório
        if tipo_relatorio == "Relatório Completo de Obras":
            dados_export = relatorio_completo
        elif tipo_relatorio == "Obras Críticas (Atrasadas)":
            dados_export = obras_criticas_detalhado if len(obras_criticas_detalhado) > 0 else pd.DataFrame()
        elif tipo_relatorio == "Análise Financeira por Regional":
            dados_export = analise_regional.reset_index()
        elif tipo_relatorio == "Performance por Responsável":
            dados_export = performance_responsavel.reset_index()
        elif tipo_relatorio == "Timeline de Status":
            dados_export = timeline_analise.reset_index()
        elif tipo_relatorio == "Obras Prontas para Medição":
            dados_export = obras_medicao if len(obras_medicao) > 0 else pd.DataFrame()
        else:
            dados_export = df

        # Botões de exportação
        with col2:
            if len(dados_export) > 0:
                if formato_export == "Excel (.xlsx)":
                    output = io.BytesIO()
                    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                        dados_export.to_excel(writer, sheet_name='Relatório', index=False)

                        # Adicionar metadados
                        workbook = writer.book
                        worksheet = writer.sheets['Relatório']

                        # Formatar cabeçalho
                        header_format = workbook.add_format({
                            'bold': True,
                            'text_wrap': True,
                            'valign': 'top',
                            'fg_color': '#1e3a8a',
                            'font_color': 'white',
                            'border': 1
                        })

                        for col_num, value in enumerate(dados_export.columns.values):
                            worksheet.write(0, col_num, value, header_format)

                    st.download_button(
                        label="📥 Baixar Excel",
                        data=output.getvalue(),
                        file_name=f"{nome_arquivo}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )

        with col3:
            if len(dados_export) > 0 and formato_export == "CSV (.csv)":
                csv = dados_export.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 Baixar CSV",
                    data=csv,
                    file_name=f"{nome_arquivo}.csv",
                    mime="text/csv"
                )

        # Resumo da exportação
        if len(dados_export) > 0:
            st.info(f"📊 Relatório contém {len(dados_export)} registros prontos para exportação")
        else:
            st.warning("⚠️ Nenhum dado disponível para exportação com os filtros selecionados")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 2rem; background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); border-radius: 10px; margin-top: 2rem;">
    <p style="margin: 0; color: #64748b; font-size: 0.9rem;">
        ⚡ <strong>Sistema de Acompanhamento Rezende Energia</strong><br>
        Desenvolvido para otimização de processos e controle de medição<br>
        <em>Versão 1.0 - {datetime.now().strftime('%Y')}</em>
    </p>
</div>
""", unsafe_allow_html=True)