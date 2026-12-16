# 01_explorar_dados.py
# Objetivo: calcular a cobertura em dias de cada SKU por CD,
# usando a base PharmaChain (Kaggle, CC BY 4.0).
# Cobertura = estoque físico / consumo médio diário.
# Pouca cobertura = risco de ruptura. Muita cobertura = capital parado.

import pandas as pd
from pathlib import Path

PASTA_BRUTO = Path(__file__).parent.parent / "dados" / "bruto"

estoque = pd.read_csv(PASTA_BRUTO / "inventory_daily.csv", parse_dates=["snapshot_date"])
data_hoje = estoque["snapshot_date"].max()
print("Data mais recente da base:", data_hoje.date())

inicio_janela = data_hoje - pd.Timedelta(days=90)
recente = estoque[estoque["snapshot_date"] > inicio_janela]

consumo = (
    recente.groupby(["warehouse_id", "sku_id"])["qty_shipped"]
    .mean()
    .reset_index()
    .rename(columns={"qty_shipped": "consumo_medio_dia"})
)

foto_hoje = estoque[estoque["snapshot_date"] == data_hoje].copy()
painel = foto_hoje.merge(consumo, on=["warehouse_id", "sku_id"], how="left")
painel["cobertura_dias"] = painel["qty_on_hand"] / painel["consumo_medio_dia"]

rompidos = painel[(painel["qty_on_hand"] == 0) & (painel["consumo_medio_dia"] > 0)]
print(f"\nItens já rompidos (estoque zero com consumo): {len(rompidos)}")

em_risco = painel[(painel["qty_on_hand"] > 0) & (painel["cobertura_dias"] < 15)]
em_risco = em_risco.sort_values("cobertura_dias")
print(f"Itens em risco (cobertura < 15 dias): {len(em_risco)}")
print("\n10 primeiros em risco:")
print(em_risco[["warehouse_id", "sku_id", "qty_on_hand", "consumo_medio_dia", "cobertura_dias"]].head(10).to_string())

rompidos_com_compra = rompidos[rompidos["qty_on_order"] > 0]
rompidos_sem_compra = rompidos[rompidos["qty_on_order"] == 0]
print(f"\nRompidos COM compra a caminho: {len(rompidos_com_compra)}")
print(f"Rompidos SEM nada comprado (urgência máxima): {len(rompidos_sem_compra)}")
print("\nSem nada comprado, ordenados por consumo (maior primeiro):")
print(
    rompidos_sem_compra.sort_values("consumo_medio_dia", ascending=False)[
        ["warehouse_id", "sku_id", "consumo_medio_dia"]
    ].head(10).to_string()
)
