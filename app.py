import os
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from shiny import App, reactive, render, ui

# ==============================================================================
# 1. CARREGAMENTO E PRÉ-PROCESSAMENTO DOS DADOS (CCEN / UFPB)
# ==============================================================================
def carregar_dados():
    """Carrega a base em CSV (preferencial) ou Numbers e cria indicadores."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "discentes_ccen_ufpb.csv")
    if not os.path.exists(csv_path):
        csv_path = "discentes_ccen_ufpb.csv"

    if os.path.exists(csv_path):
        # Tenta UTF-8 e faz fallback para Latin-1 se necessário
        try:
            df = pd.read_csv(csv_path, sep=",", encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(csv_path, sep=",", encoding="latin-1")
    elif os.path.exists("discentes_ccen_ufpb.numbers"):
        try:
            from numbers_parser import Document
            doc = Document("discentes_ccen_ufpb.numbers")
            sheets = doc.sheets
            tables = sheets[0].tables
            data = tables[0].rows(values_only=True)
            df = pd.DataFrame(data[1:], columns=data[0])
        except ImportError:
            raise FileNotFoundError(
                "Exporte 'discentes_ccen_ufpb.numbers' para 'discentes_ccen_ufpb.csv' "
                "ou instale 'numbers-parser' (pip install numbers-parser)."
            )
    else:
        raise FileNotFoundError(
            "Arquivo 'discentes_ccen_ufpb.csv' não encontrado no diretório atual."
        )

    # Padronização dos nomes de colunas
    df.columns = [str(c).strip() for c in df.columns]

    # Limpeza das variáveis categóricas
    cols_cat = ["Curso", "Turno", "Grau Academico", "Modalidade"]
    for col in cols_cat:
        if col in df.columns:
            df[col] = df[col].fillna("Não Informado").astype(str).str.strip()

    # Conversão das variáveis numéricas
    cols_num = [
        "Ano Referencia",
        "Qtde Estudantes",
        "Qtde Abandono",
        "Qtde Trancamentos",
        "Qtde Concluintes",
    ]
    for col in cols_num:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["Ano Referencia"] = df["Ano Referencia"].astype(int)

    # Criação de taxas relativas (%) para comparação justa entre cursos
    denominador = df["Qtde Estudantes"].replace(0, np.nan)
    df["Taxa Abandono (%)"] = ((df["Qtde Abandono"] / denominador) * 100).fillna(0).round(2)
    df["Taxa Trancamento (%)"] = ((df["Qtde Trancamentos"] / denominador) * 100).fillna(0).round(2)
    df["Taxa Evasao Total (%)"] = (
        ((df["Qtde Abandono"] + df["Qtde Trancamentos"]) / denominador) * 100
    ).fillna(0).round(2)
    df["Taxa Conclusao (%)"] = ((df["Qtde Concluintes"] / denominador) * 100).fillna(0).round(2)

    return df


df_base = carregar_dados()

# Listas auxiliares para os controles
lista_cursos = ["Todos os Cursos"] + sorted(df_base["Curso"].unique().tolist())
ano_min = int(df_base["Ano Referencia"].min())
ano_max = int(df_base["Ano Referencia"].max())

metricas_disponiveis = {
    "Taxa Evasao Total (%)": "Taxa de Evasão Total (Abandono + Trancamento %)",
    "Taxa Abandono (%)": "Taxa de Abandono (%)",
    "Taxa Trancamento (%)": "Taxa de Trancamento (%)",
    "Taxa Conclusao (%)": "Taxa de Conclusão (%)",
    "Qtde Estudantes": "Quantidade de Estudantes Vinculados",
    "Qtde Abandono": "Quantidade Absoluta de Abandono",
    "Qtde Trancamentos": "Quantidade Absoluta de Trancamentos",
    "Qtde Concluintes": "Quantidade Absoluta de Concluintes",
}

# ==============================================================================
# 2. IDENTIDADE VISUAL UFPB (PALETA INSTITUCIONAL & CSS CUSTOMIZADO)
# ==============================================================================
UFPB_AZUL_ESCURO = "#003B73"
UFPB_AZUL_MEDIO = "#0055A4"
UFPB_LARANJA = "#F37021"
UFPB_LARANJA_CLARO = "#FF8C42"
FUNDO_NEUTRO = "#F4F6F9"

PALETA_UFPB = [
    UFPB_AZUL_ESCURO,
    UFPB_LARANJA,
    UFPB_AZUL_MEDIO,
    UFPB_LARANJA_CLARO,
    "#2B7BBA",
    "#D9531E",
]

custom_css = f"""
body {{
    background-color: {FUNDO_NEUTRO};
    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    color: #1E293B;
}}
.ufpb-header {{
    background: linear-gradient(135deg, {UFPB_AZUL_ESCURO} 0%, {UFPB_AZUL_MEDIO} 100%);
    color: #FFFFFF;
    padding: 20px 28px;
    border-radius: 10px;
    border-bottom: 5px solid {UFPB_LARANJA};
    margin-bottom: 20px;
    box-shadow: 0 4px 12px rgba(0, 59, 115, 0.15);
}}
.ufpb-header h2 {{
    margin: 0 0 6px 0;
    font-weight: 700;
    letter-spacing: -0.3px;
}}
.ufpb-header p {{
    margin: 0;
    font-size: 0.95rem;
    opacity: 0.92;
}}
.sidebar-card {{
    background-color: #FFFFFF;
    border-radius: 10px;
    padding: 18px;
    border: 1px solid #E2E8F0;
    border-top: 4px solid {UFPB_AZUL_ESCURO};
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}}
.sidebar-title {{
    color: {UFPB_AZUL_ESCURO};
    font-weight: 700;
    font-size: 1.05rem;
    margin-bottom: 14px;
    padding-bottom: 8px;
    border-bottom: 2px solid {FUNDO_NEUTRO};
}}
.kpi-card {{
    background-color: #FFFFFF;
    border-radius: 10px;
    padding: 14px 18px;
    border: 1px solid #E2E8F0;
    border-left: 5px solid {UFPB_LARANJA};
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
    margin-bottom: 16px;
}}
.kpi-label {{
    font-size: 0.80rem;
    text-transform: uppercase;
    font-weight: 600;
    color: #64748B;
    margin-bottom: 4px;
}}
.kpi-value {{
    font-size: 1.55rem;
    font-weight: 700;
    color: {UFPB_AZUL_ESCURO};
}}
.content-card {{
    background-color: #FFFFFF;
    border-radius: 10px;
    padding: 18px;
    border: 1px solid #E2E8F0;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    margin-bottom: 18px;
}}
.card-header-ufpb {{
    color: {UFPB_AZUL_ESCURO};
    font-weight: 700;
    font-size: 1.02rem;
    margin-bottom: 10px;
    border-left: 4px solid {UFPB_LARANJA};
    padding-left: 10px;
}}
/* Estilização dos controles Shiny com identidade UFPB */
.irs--shiny .irs-bar, .irs--shiny .irs-single {{
    background-color: {UFPB_LARANJA} !important;
    border-color: {UFPB_LARANJA} !important;
}}
.form-check-input:checked {{
    background-color: {UFPB_LARANJA} !important;
    border-color: {UFPB_LARANJA} !important;
}}
.table thead th {{
    background-color: {UFPB_AZUL_ESCURO} !important;
    color: #FFFFFF !important;
    font-weight: 600;
    border: none;
}}
"""

# ==============================================================================
# 3. INTERFACE DO USUÁRIO (UI)
# ==============================================================================
app_ui = ui.page_fluid(
    ui.tags.head(
        ui.tags.style(custom_css),
        ui.tags.script(src="https://cdn.plot.ly/plotly-2.35.2.min.js"),
    ),
    # Cabeçalho Institucional
    ui.div(
        ui.h2("Painel Analítico: Evasão, Retenção e Conclusão no CCEN / UFPB"),
        ui.p(
            "Exploração interativa dos indicadores acadêmicos de estudantes vinculados, "
            "abandono, trancamento de matrícula e conclusão nos cursos de graduação do "
            "Centro de Ciências Exatas e da Natureza (DE/CCEN - UFPB)."
        ),
        class_="ufpb-header",
    ),
    ui.layout_sidebar(
        # Painel de Controle Lateral (4 Entradas Obrigatórias)
        ui.sidebar(
            ui.div(
                ui.div("Filtros e Controles Analíticos", class_="sidebar-title"),
                # 1. Filtro Categórico
                ui.input_selectize(
                    id="filtro_curso",
                    label="1. Curso de Graduação (CCEN):",
                    choices=lista_cursos,
                    selected="Todos os Cursos",
                ),
                # 2. Seleção de Variável Numérica
                ui.input_select(
                    id="metrica_numerica",
                    label="2. Indicador para Distribuição (Boxplot):",
                    choices=metricas_disponiveis,
                    selected="Taxa Evasao Total (%)",
                ),
                # 3. Filtro de Intervalo (Slider)
                ui.input_slider(
                    id="filtro_ano",
                    label="3. Período de Referência (Ano):",
                    min=ano_min,
                    max=ano_max,
                    value=[ano_min, ano_max],
                    step=1,
                    sep="",
                ),
                # 4. Agrupamento Dinâmico
                ui.input_switch(
                    id="agrupar_categoria",
                    label="4. Agrupar/Colorir por Turno (Diurno vs. Noturno)",
                    value=True,
                ),
                ui.hr(),
                ui.p(
                    "Dica: Passe o cursor sobre os pontos ou caixas dos gráficos para "
                    "inspecionar detalhes por matriz curricular e ano.",
                    style="font-size: 0.82rem; color: #64748B; margin-bottom: 0;",
                ),
                class_="sidebar-card",
            ),
            width=320,
            bg=FUNDO_NEUTRO,
        ),
        # Área Principal (KPIs + Gráficos Plotly + Tabela Descritiva)
        ui.output_ui("cards_kpi"),
        ui.row(
            ui.column(
                6,
                ui.div(
                    ui.div(
                        "Relação entre Estudantes Vinculados e Concluintes",
                        class_="card-header-ufpb",
                    ),
                    ui.output_ui("grafico_dispersao"),
                    class_="content-card",
                ),
            ),
            ui.column(
                6,
                ui.div(
                    ui.div(
                        "Distribuição Comparativa do Indicador Selecionado",
                        class_="card-header-ufpb",
                    ),
                    ui.output_ui("grafico_boxplot"),
                    class_="content-card",
                ),
            ),
        ),
        ui.div(
            ui.div(
                "Estatísticas Descritivas das Variáveis Numéricas (Reativo aos Filtros)",
                class_="card-header-ufpb",
            ),
            ui.output_ui("tabela_descritiva"),
            class_="content-card",
        ),
    ),
)

# ==============================================================================
# 4. LÓGICA REATIVA DO SERVIDOR (SERVER)
# ==============================================================================
def server(input, output, session):
    @reactive.Calc
    def dados_filtrados():
        df = df_base.copy()
        # Filtro de intervalo (Ano)
        ano_ini, ano_fim = input.filtro_ano()
        df = df[(df["Ano Referencia"] >= ano_ini) & (df["Ano Referencia"] <= ano_fim)]

        # Filtro categórico (Curso)
        if input.filtro_curso() != "Todos os Cursos":
            df = df[df["Curso"] == input.filtro_curso()]

        return df

    # Cartões de KPI no topo
    @output
    @render.ui
    def cards_kpi():
        df = dados_filtrados()
        total_estudantes = int(df["Qtde Estudantes"].sum())
        total_abandono = int(df["Qtde Abandono"].sum())
        total_tranc = int(df["Qtde Trancamentos"].sum())
        total_concluintes = int(df["Qtde Concluintes"].sum())

        taxa_evasao_media = (
            ((total_abandono + total_tranc) / total_estudantes * 100)
            if total_estudantes > 0
            else 0.0
        )

        return ui.row(
            ui.column(
                3,
                ui.div(
                    ui.div("Total de Vínculos Analisados", class_="kpi-label"),
                    ui.div(f"{total_estudantes:,}".replace(",", "."), class_="kpi-value"),
                    class_="kpi-card",
                ),
            ),
            ui.column(
                3,
                ui.div(
                    ui.div("Total de Abandonos", class_="kpi-label"),
                    ui.div(f"{total_abandono:,}".replace(",", "."), class_="kpi-value"),
                    class_="kpi-card",
                ),
            ),
            ui.column(
                3,
                ui.div(
                    ui.div("Total de Trancamentos", class_="kpi-label"),
                    ui.div(f"{total_tranc:,}".replace(",", "."), class_="kpi-value"),
                    class_="kpi-card",
                ),
            ),
            ui.column(
                3,
                ui.div(
                    ui.div("Taxa Global de Evasão/Tranc.", class_="kpi-label"),
                    ui.div(f"{taxa_evasao_media:.2f}%", class_="kpi-value"),
                    class_="kpi-card",
                ),
            ),
        )

    # Gráfico 1: Dispersão (Estudantes Vinculados vs. Concluintes)
    @output
    @render.ui
    def grafico_dispersao():
        df = dados_filtrados()
        if df.empty:
            return ui.p("Nenhum dado encontrado para os filtros selecionados.")

        agrupar = input.agrupar_categoria()

        if agrupar:
            fig = px.scatter(
                df,
                x="Qtde Estudantes",
                y="Qtde Concluintes",
                color="Turno",
                color_discrete_sequence=PALETA_UFPB,
                hover_name="Curso",
                hover_data={
                    "Ano Referencia": True,
                    "Grau Academico": True,
                    "Modalidade": True,
                    "Qtde Abandono": True,
                    "Qtde Trancamentos": True,
                    "Taxa Evasao Total (%)": True,
                },
                labels={
                    "Qtde Estudantes": "Estudantes Vinculados",
                    "Qtde Concluintes": "Estudantes Concluintes",
                    "Turno": "Turno",
                },
            )
        else:
            fig = px.scatter(
                df,
                x="Qtde Estudantes",
                y="Qtde Concluintes",
                color_discrete_sequence=[UFPB_AZUL_ESCURO],
                hover_name="Curso",
                hover_data={
                    "Ano Referencia": True,
                    "Turno": True,
                    "Grau Academico": True,
                    "Qtde Abandono": True,
                    "Qtde Trancamentos": True,
                },
                labels={
                    "Qtde Estudantes": "Estudantes Vinculados",
                    "Qtde Concluintes": "Estudantes Concluintes",
                },
            )
            # Adiciona linha de tendência linear (OLS via NumPy) em Laranja UFPB
            if len(df) >= 2 and df["Qtde Estudantes"].nunique() > 1:
                x_vals = df["Qtde Estudantes"].values
                y_vals = df["Qtde Concluintes"].values
                coef = np.polyfit(x_vals, y_vals, 1)
                x_line = np.linspace(x_vals.min(), x_vals.max(), 100)
                y_line = coef[0] * x_line + coef[1]
                fig.add_trace(
                    go.Scatter(
                        x=x_line,
                        y=y_line,
                        mode="lines",
                        name="Tendência Linear",
                        line=dict(color=UFPB_LARANJA, width=3, dash="dash"),
                    )
                )

        fig.update_traces(marker=dict(size=10, opacity=0.85, line=dict(width=1, color="#FFFFFF")), selector=dict(mode="markers"))
        fig.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#1E293B"),
            margin=dict(l=20, r=20, t=25, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(gridcolor="#E2E8F0", zeroline=False),
            yaxis=dict(gridcolor="#E2E8F0", zeroline=False),
        )
        return ui.HTML(fig.to_html(full_html=False, include_plotlyjs=False))

    # Gráfico 2: Boxplot (Distribuição da Métrica Selecionada)
    @output
    @render.ui
    def grafico_boxplot():
        df = dados_filtrados()
        if df.empty:
            return ui.p("Nenhum dado encontrado para os filtros selecionados.")

        metrica = input.metrica_numerica()
        rotulo_metrica = metricas_disponiveis[metrica]
        agrupar = input.agrupar_categoria()

        # Define o eixo X dinamicamente: se um curso específico foi filtrado, compara por Grau/Modalidade; caso contrário, por Curso
        eixo_x = "Curso" if input.filtro_curso() == "Todos os Cursos" else "Grau Academico"

        if agrupar:
            fig = px.box(
                df,
                x=eixo_x,
                y=metrica,
                color="Turno",
                color_discrete_sequence=PALETA_UFPB,
                points="all",
                hover_name="Curso",
                hover_data=["Ano Referencia", "Modalidade", "Qtde Estudantes"],
                labels={
                    eixo_x: eixo_x,
                    metrica: rotulo_metrica,
                    "Turno": "Turno",
                },
            )
        else:
            fig = px.box(
                df,
                x=eixo_x,
                y=metrica,
                color_discrete_sequence=[UFPB_AZUL_ESCURO],
                points="all",
                hover_name="Curso",
                hover_data=["Ano Referencia", "Turno", "Modalidade"],
                labels={
                    eixo_x: eixo_x,
                    metrica: rotulo_metrica,
                },
            )
            fig.update_traces(marker=dict(color=UFPB_LARANJA, size=7, opacity=0.8))

        fig.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#1E293B"),
            margin=dict(l=20, r=20, t=25, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(gridcolor="#E2E8F0", tickangle=-20),
            yaxis=dict(gridcolor="#E2E8F0", zeroline=False),
        )
        return ui.HTML(fig.to_html(full_html=False, include_plotlyjs=False))

    # Tabela Reativa de Estatísticas Descritivas
    @output
    @render.ui
    def tabela_descritiva():
        df = dados_filtrados()
        if df.empty:
            return ui.p("Sem registros para os filtros selecionados.")

        variaveis_alvo = {
            "Qtde Estudantes": "Estudantes Vinculados",
            "Qtde Abandono": "Abandonos",
            "Qtde Trancamentos": "Trancamentos",
            "Qtde Concluintes": "Concluintes",
            "Taxa Evasao Total (%)": "Taxa Evasão Total (%)",
            "Taxa Conclusao (%)": "Taxa Conclusão (%)",
        }

        agrupar = input.agrupar_categoria()
        linhas = []

        if agrupar:
            grupos = df.groupby("Turno")
            for nome_grupo, grupo_df in grupos:
                for col, rotulo in variaveis_alvo.items():
                    serie = grupo_df[col]
                    linhas.append(
                        {
                            "Turno": nome_grupo,
                            "Variável": rotulo,
                            "Média": f"{serie.mean():.2f}",
                            "Desvio-Padrão": f"{serie.std(ddof=1) if len(serie) > 1 else 0.0:.2f}",
                            "Mínimo": f"{serie.min():.2f}",
                            "Máximo": f"{serie.max():.2f}",
                        }
                    )
        else:
            for col, rotulo in variaveis_alvo.items():
                serie = df[col]
                linhas.append(
                    {
                        "Variável": rotulo,
                        "Média": f"{serie.mean():.2f}",
                        "Desvio-Padrão": f"{serie.std(ddof=1) if len(serie) > 1 else 0.0:.2f}",
                        "Mínimo": f"{serie.min():.2f}",
                        "Máximo": f"{serie.max():.2f}",
                    }
                )

        html_tabela = pd.DataFrame(linhas).to_html(
            index=False,
            border=0,
            justify="left",
            classes="table table-striped table-hover",
        )

        return ui.HTML(html_tabela)


app = App(app_ui, server)
