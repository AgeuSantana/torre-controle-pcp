# 02_painel.py
# Torre de Controle do PCP — Módulo 1: material e risco de ruptura.
# Base: PharmaChain US (Kaggle, CC BY 4.0), distribuidora fictícia.
# A diretoria não quer código: quer 4 números e a fila de ação.

import pandas as pd
import streamlit as st
from pathlib import Path

PASTA_BRUTO = Path(__file__).parent.parent / "dados" / "bruto"

st.set_page_config(page_title="Torre de Controle PCP", layout="wide")

st.markdown("""
<style>
.cartao { border-radius: 12px; padding: 18px 20px; color: white;
          box-shadow: 0 2px 8px rgba(0,0,0,0.15); }
.cartao .rotulo { font-size: 15px; opacity: 0.9; }
.cartao .numero { font-size: 40px; font-weight: 700; line-height: 1.1; }
.vermelho { background: linear-gradient(135deg, #c62828, #e53935); }
.laranja  { background: linear-gradient(135deg, #e65100, #fb8c00); }
.preto    { background: linear-gradient(135deg, #263238, #455a64); }
.azul     { background: linear-gradient(135deg, #1565c0, #1e88e5); }
</style>
""", unsafe_allow_html=True)

def cartao(coluna, cor, rotulo, numero):
    coluna.markdown(
        f'<div class="cartao {cor}"><div class="rotulo">{rotulo}</div>'
        f'<div class="numero">{numero}</div></div>',
        unsafe_allow_html=True,
    )

@st.cache_data
def carregar_painel():
    estoque = pd.read_csv(PASTA_BRUTO / "inventory_daily.csv", parse_dates=["snapshot_date"])
    data_hoje = estoque["snapshot_date"].max()
    inicio_janela = data_hoje - pd.Timedelta(days=90)
    recente = estoque[estoque["snapshot_date"] > inicio_janela]
    consumo = (
        recente.groupby(["warehouse_id", "sku_id"])["qty_shipped"]
        .mean().reset_index()
        .rename(columns={"qty_shipped": "consumo_medio_dia"})
    )
    foto_hoje = estoque[estoque["snapshot_date"] == data_hoje].copy()
    painel = foto_hoje.merge(consumo, on=["warehouse_id", "sku_id"], how="left")
    painel["cobertura_dias"] = painel["qty_on_hand"] / painel["consumo_medio_dia"]
    produtos = pd.read_csv(PASTA_BRUTO / "products.csv", usecols=["sku_id", "unit_cost"])
    painel = painel.merge(produtos, on="sku_id", how="left")
    painel["capital_parado"] = painel["qty_on_hand"] * painel["unit_cost"]
    return painel, data_hoje

@st.cache_data
def carregar_compras():
    compras = pd.read_csv(
        PASTA_BRUTO / "purchase_orders.csv",
        parse_dates=["order_date", "expected_delivery_date", "received_date"],
    )
    recebidos = compras[compras["received_date"].notna()].copy()
    recebidos["atraso_dias"] = (
        recebidos["received_date"] - recebidos["expected_delivery_date"]
    ).dt.days
    recebidos["no_prazo"] = recebidos["atraso_dias"] <= 0
    recebidos["completo"] = recebidos["qty_received"] >= recebidos["qty_ordered"]
    return recebidos

painel, data_hoje = carregar_painel()
compras = carregar_compras()

st.title("Torre de Controle do PCP")
st.caption(f"Módulo 1 — Material e risco de ruptura | Foto de {data_hoje.date()} | Base PharmaChain (Kaggle, CC BY 4.0)")

cds = ["Todos"] + sorted(painel["warehouse_id"].unique())
cd_escolhido = st.sidebar.selectbox("Centro de distribuição", cds)
painel_filtrado = painel if cd_escolhido == "Todos" else painel[painel["warehouse_id"] == cd_escolhido]

rompidos = painel_filtrado[(painel_filtrado["qty_on_hand"] == 0) & (painel_filtrado["consumo_medio_dia"] > 0)]
sem_compra = rompidos[rompidos["qty_on_order"] == 0]
em_risco = painel_filtrado[(painel_filtrado["qty_on_hand"] > 0) & (painel_filtrado["cobertura_dias"] < 15)]
excesso = painel_filtrado[painel_filtrado["cobertura_dias"] > 180].sort_values("capital_parado", ascending=False)

col1, col2, col3, col4 = st.columns(4)
cartao(col1, "vermelho", "🔴 Rompidos", len(rompidos))
cartao(col2, "laranja", "🟠 Em risco (< 15 dias)", len(em_risco))
cartao(col3, "preto", "⚫ Sem nada comprado", len(sem_compra))
cartao(col4, "azul", "📦 Itens monitorados", len(painel_filtrado))
st.write("")

st.subheader("Exceções por centro de distribuição")
grafico = pd.DataFrame({
    "Rompidos": painel[(painel["qty_on_hand"] == 0) & (painel["consumo_medio_dia"] > 0)].groupby("warehouse_id").size(),
    "Em risco": painel[(painel["qty_on_hand"] > 0) & (painel["cobertura_dias"] < 15)].groupby("warehouse_id").size(),
}).fillna(0)
st.bar_chart(grafico, color=["#e53935", "#fb8c00"])

aba_rompidos, aba_risco, aba_excesso, aba_acuracia = st.tabs(
    ["🔴 Rompidos", "🟠 Em risco", "🟡 Excesso", "🎯 Acurácia de compra"]
)

with aba_rompidos:
    st.subheader("Rompeu: estoque zero com consumo acontecendo")
    tabela = rompidos.sort_values("consumo_medio_dia", ascending=False)[
        ["warehouse_id", "sku_id", "consumo_medio_dia", "qty_on_order"]
    ].rename(columns={"warehouse_id": "CD", "sku_id": "SKU",
                      "consumo_medio_dia": "Consumo/dia", "qty_on_order": "Compra a caminho"})
    st.dataframe(tabela.round(1), use_container_width=True, hide_index=True)

with aba_risco:
    st.subheader("Vai romper: cobertura menor que 15 dias")
    tabela = em_risco.sort_values("cobertura_dias")[
        ["warehouse_id", "sku_id", "qty_on_hand", "consumo_medio_dia", "cobertura_dias"]
    ].rename(columns={"warehouse_id": "CD", "sku_id": "SKU", "qty_on_hand": "Estoque",
                      "consumo_medio_dia": "Consumo/dia", "cobertura_dias": "Cobertura (dias)"})
    st.dataframe(tabela.round(1), use_container_width=True, hide_index=True)

with aba_excesso:
    st.subheader("Excesso: cobertura maior que 180 dias")
    st.metric("💰 Capital parado em excesso", f"R$ {excesso['capital_parado'].sum():,.0f}")
    tabela = excesso[
        ["warehouse_id", "sku_id", "qty_on_hand", "cobertura_dias", "capital_parado"]
    ].rename(columns={"warehouse_id": "CD", "sku_id": "SKU", "qty_on_hand": "Estoque",
                      "cobertura_dias": "Cobertura (dias)", "capital_parado": "Capital parado (R$)"})
    st.dataframe(tabela.round(1), use_container_width=True, hide_index=True)

with aba_acuracia:
    st.subheader("Prometeu x entregou: acurácia dos pedidos de compra")
    pct_prazo = compras["no_prazo"].mean() * 100
    pct_completo = compras["completo"].mean() * 100
    atraso_medio = compras.loc[compras["atraso_dias"] > 0, "atraso_dias"].mean()
    col1, col2, col3 = st.columns(3)
    cartao(col1, "azul", "🎯 Entregues no prazo", f"{pct_prazo:.0f}%")
    cartao(col2, "laranja", "⏰ Atraso médio (quando atrasa)", f"{atraso_medio:.0f} dias")
    cartao(col3, "preto", "📦 Entregues completos", f"{pct_completo:.0f}%")
    st.write("")
    st.subheader("Fornecedores que mais atrasam")
    ranking = (
        compras.groupby("supplier_id")
        .agg(pedidos=("po_line_id", "count"), pct_no_prazo=("no_prazo", "mean"),
             atraso_medio=("atraso_dias", "mean"))
        .reset_index()
    )
    ranking["pct_no_prazo"] = (ranking["pct_no_prazo"] * 100).round(0)
    ranking = ranking.sort_values("atraso_medio", ascending=False).rename(columns={
        "supplier_id": "Fornecedor", "pedidos": "Pedidos",
        "pct_no_prazo": "% no prazo", "atraso_medio": "Atraso médio (dias)"})
    st.dataframe(ranking.round(1), use_container_width=True, hide_index=True)
