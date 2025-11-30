import streamlit as st
import pandas as pd
from supabase import create_client, Client
from datetime import datetime, date
import plotly.express as px
from io import BytesIO

# Sitema de Login
def check_password():
    """Retorna True se o usuário acertar a senha"""
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    st.text_input(
        "Digite a senha de acesso:", 
        type="password", 
        key="password_input", 
        on_change=password_entered
    )
    return False

def password_entered():
    """Checa se a senha digitada bate com a senha secreta"""
    # A senha precisa estar em (secrets.toml)
    if st.session_state["password_input"] == st.secrets["geral"]["senha_sistema"]:
        st.session_state["password_correct"] = True
        del st.session_state["password_input"]  # Limpa o campo por segurança
    else:
        st.error("Senha incorreta")

if not check_password():
    st.stop()  # Se não logar, ele finaliza o codigo


# CONFIGURAÇÃO DA PÁGINA
st.set_page_config(page_title="Gestão Membros", layout="wide")

# CONEXÃO COM O SUPABASE
# Streamlit pega as senhas automaticamente do arquivo secrets.toml
url = st.secrets["supabase"]["url"]
key = st.secrets["supabase"]["key"]
supabase: Client = create_client(url, key)

# FUNÇÕES ÚTEIS
def carregar_dados():
    """Busca todos os membros no banco de dados"""
    response = supabase.table("membros").select("*").execute()
    data = response.data
    return pd.DataFrame(data)

def salvar_membro(dados):
    """Envia um novo membro para o Supabase"""
    try:
        supabase.table("membros").insert(dados).execute()
        return True
    except Exception as e:
        st.error(f"Erro ao salvar: {e}")
        return False

# INTERFACE DO SISTEMA
st.title("⛪ Sistema de Gestão - Igreja Batista Manaaim Em Araruama")
st.markdown("---")


aba1, aba2 = st.tabs(["📝 Novo Cadastro", "📊 Dashboard e Relatórios"])


# ABA 1: FORMULÁRIO DE CADASTRO

with aba1:
    st.header("Ficha de Membro")
    st.caption("Preencha os dados conforme a ficha de papel.")
    
    with st.form("form_cadastro", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            nome = st.text_input("Nome Completo *")
            cargo = st.selectbox("Cargo", ["Membro", "Diácono", "Presbítero", "Pastor", "Músico", "Líder de Ministério"])
            sexo = st.radio("Sexo", ["Masculino", "Feminino"], horizontal=True)
            nacionalidade = st.text_input("Nacionalidade", value="Brasileira")
            estado_civil = st.selectbox("Estado Civil", ["Solteiro(a)", "Casado(a)", "Viúvo(a)", "Divorciado(a)"])
            
        with col2:
            pai = st.text_input("Nome do Pai")
            mae = st.text_input("Nome da Mãe")
            nascimento = st.date_input("Data de Nascimento", min_value=datetime(1920, 1, 1))
            batismo = st.date_input("Data de Batismo")
        
        submit = st.form_submit_button("💾 SALVAR NO BANCO DE DADOS")
        
        if submit:
            if nome:
                # Prepara os dados para o Supabase (JSON)
                # IMPORTANTE: As chaves aqui devem ser IGUAIS ao nome da coluna no Supabase
                novo_membro = {
                    "nome": nome,
                    "cargo": cargo,
                    "sexo": sexo,
                    "nacionalidade": nacionalidade,
                    "estado_civil": estado_civil,
                    "pai": pai,
                    "mae": mae,
                    "nascimento": str(nascimento),
                    "batismo": str(batismo)
                }
                
                if salvar_membro(novo_membro):
                    st.success(f"Membro '{nome}' cadastrado com sucesso!")
                    st.balloons()
            else:
                st.warning("O campo Nome é obrigatório.")


# ABA 2: DASHBOARD

with aba2:
    st.header("Análise da Congregação")
    
    # Botão para atualizar os dados
    if st.button("🔄 Atualizar Dados"):
        st.rerun()
    
    df = carregar_dados()
    
    if not df.empty:
        # Limpeza e enriquecimento
        # Converte datas e calcula idade
        def _to_date_safe(x):
            try:
                return pd.to_datetime(x).date()
            except Exception:
                return None

        df['nascimento'] = df['nascimento'].apply(_to_date_safe)
        df['batismo'] = df['batismo'].apply(_to_date_safe)
        today = date.today()
        df['idade'] = df['nascimento'].apply(lambda d: (today.year - d.year - ((today.month, today.day) < (d.month, d.day))) if isinstance(d, date) else None)
        df['ano_batismo'] = df['batismo'].apply(lambda d: d.year if isinstance(d, date) else None)

        # 1. KPIs (Indicadores)
        total = len(df)
        homens = len(df[df['sexo'] == 'Masculino'])
        mulheres = len(df[df['sexo'] == 'Feminino'])
        batizados = df['batismo'].notna().sum()
        media_idade = round(df['idade'].dropna().mean(), 1) if df['idade'].notna().any() else '-'
        
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        kpi1.metric("Total de Membros", total)
        kpi2.metric("Homens", homens)
        kpi3.metric("Mulheres", mulheres)
        kpi4.metric("Batizados", int(batizados))

        kpi5, _ = st.columns([1, 3])
        kpi5.metric("Média de Idade", media_idade)
        
        st.divider()
        
        # 2. Gráficos
        st.subheader("Visualizações")
        tipo_grafico = st.segmented_control(
            "Estilo de gráfico",
            options=["Pizza", "Barra"],
            default="Pizza"
        )
        g1, g2 = st.columns(2)
        
        with g1:
            st.subheader("Por Estado Civil")
            contagem_civil = df['estado_civil'].value_counts().reset_index()
            contagem_civil.columns = ['estado_civil', 'quantidade']
            if tipo_grafico == "Pizza":
                fig_civil = px.pie(contagem_civil, names='estado_civil', values='quantidade', hole=0.35)
                fig_civil.update_layout(title_text='Distribuição por Estado Civil')
            else:
                fig_civil = px.bar(contagem_civil, x='estado_civil', y='quantidade', color='estado_civil', title='Distribuição por Estado Civil')
            st.plotly_chart(fig_civil, use_container_width=True)
            
        with g2:
            st.subheader("Por Cargo")
            contagem_cargo = df['cargo'].value_counts().reset_index()
            contagem_cargo.columns = ['cargo', 'quantidade']
            if tipo_grafico == "Pizza":
                fig_cargo = px.pie(contagem_cargo, names='cargo', values='quantidade', hole=0.35)
                fig_cargo.update_layout(title_text='Distribuição por Cargo')
            else:
                fig_cargo = px.bar(contagem_cargo, x='cargo', y='quantidade', color='cargo', title='Distribuição por Cargo')
            st.plotly_chart(fig_cargo, use_container_width=True)

        g3, g4 = st.columns(2)
        with g3:
            st.subheader("Distribuição de Idade")
            if df['idade'].dropna().size > 0:
                # Faixas etárias
                bins = [0, 12, 17, 35, 59, 150]
                labels = ['0–12', '13–17', '18–35', '36–59', '60+']
                df['faixa_etaria'] = pd.cut(df['idade'], bins=bins, labels=labels, right=True)
                contagem_idade = df['faixa_etaria'].value_counts().reindex(labels).reset_index()
                contagem_idade.columns = ['faixa_etaria', 'quantidade']
                if tipo_grafico == "Pizza":
                    fig_idade = px.pie(contagem_idade, names='faixa_etaria', values='quantidade', hole=0.35)
                    fig_idade.update_layout(title_text='Membros por Faixa Etária')
                else:
                    fig_idade = px.bar(contagem_idade, x='faixa_etaria', y='quantidade', color='faixa_etaria', title='Membros por Faixa Etária')
                st.plotly_chart(fig_idade, use_container_width=True)
            else:
                st.caption("Sem dados de idade válidos.")

        with g4:
            st.subheader("Batismos por Ano")
            batismos_ano = df.dropna(subset=['ano_batismo'])['ano_batismo'].value_counts().sort_index().reset_index()
            batismos_ano.columns = ['ano', 'quantidade']
            if not batismos_ano.empty:
                fig_batismo = px.line(batismos_ano, x='ano', y='quantidade', markers=True, title='Batismos por Ano')
                st.plotly_chart(fig_batismo, use_container_width=True)
            else:
                st.caption("Sem dados de batismo válidos.")

        st.divider()
            
        # 3. Tabela de Dados (Dataframe)
        st.subheader("Lista Completa")
        st.dataframe(df, use_container_width=True)

        # 4. Botão para baixar em Excel (abaixo da tabela)
        def to_excel_bytes(dataframe: pd.DataFrame) -> bytes:
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                dataframe.to_excel(writer, index=False, sheet_name='membros')
                wb = writer.book
                ws = writer.sheets['membros']

                # Estilos básicos
                from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
                header_fill = PatternFill(start_color="F0F4FF", end_color="F0F4FF", fill_type="solid")
                header_font = Font(bold=True, color="000000")
                center_alignment = Alignment(horizontal="center", vertical="center")
                thin = Side(border_style="thin", color="DDDDDD")
                border = Border(left=thin, right=thin, top=thin, bottom=thin)

                # Cabeçalhos
                for cell in ws[1]:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = center_alignment
                    cell.border = border

                # Largura de colunas baseada no conteúdo (com margens)
                for col in ws.columns:
                    max_len = 0
                    col_letter = col[0].column_letter
                    for cell in col:
                        try:
                            val = str(cell.value) if cell.value is not None else ""
                        except Exception:
                            val = ""
                        max_len = max(max_len, len(val))
                    ws.column_dimensions[col_letter].width = min(max_len + 4, 40)

                # Congelar cabeçalho e filtro automático
                ws.freeze_panes = "A2"
                ws.auto_filter.ref = ws.dimensions

            return output.getvalue()

        excel_bytes = to_excel_bytes(df)
        st.download_button(
            label="⬇️ Baixar Excel",
            data=excel_bytes,
            file_name=f"membros_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            help="Baixa a tabela completa em formato Excel"
        )
        
    else:
        st.info("Nenhum dado encontrado no banco. Cadastre o primeiro membro na aba ao lado!")