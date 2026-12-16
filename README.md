# Torre de Controle do PCP

Camada de decisão para o planejador de PCP: em vez de olhar milhares de itens, olhar só as exceções que exigem ação hoje.

O ERP registra. Esta torre ajuda a decidir.

## O problema

Numa operação com centenas de combinações de item × centro de distribuição, o planejador perde tempo caçando problema em relatório. Enquanto isso, o paradoxo clássico acontece: **item rompido de um lado, capital parado em excesso do outro** — compra muito do que não precisa, falta do que importa.

## O que o Módulo 1 faz

A partir dos relatórios de estoque, cadastro e pedidos de compra, o painel responde em segundos:

- **Rompeu** — estoque zero com consumo acontecendo, priorizado por consumo diário
- **Vai romper** — cobertura menor que 15 dias, ordenado pela urgência
- **Sem nada comprado** — rompido e sem pedido a caminho: urgência máxima
- **Excesso** — cobertura maior que 180 dias, com o capital parado em R$
- **Acurácia de compra** — prometeu × entregou: % no prazo, atraso médio, % completo e ranking de fornecedores

A lógica central é a que o PCP usa todo dia:

```text
cobertura (dias) = estoque físico / consumo médio diário
```

Pouca cobertura é risco de ruptura. Muita cobertura é capital dormindo na prateleira.

## O que os dados mostraram

Na foto de 31/12/2025 da base de estudo, com 641 combinações item × CD monitoradas:

| Indicador | Resultado |
|---|---:|
| Itens rompidos | 31 |
| Em risco (cobertura < 15 dias) | 49 |
| Rompidos sem nada comprado | 3 |
| Capital parado em excesso | R$ 284 mil |
| Pedidos entregues no prazo | 52% |
| Atraso médio quando atrasa | 11 dias |
| Pedidos entregues completos | 89% |

O achado mais importante: os 3 itens rompidos sem compra eram **o mesmo SKU, rompido em três CDs ao mesmo tempo**. Olhando CD por CD, isso parece falha local. Olhando o item inteiro, é falha de parâmetro ou de fornecedor — e a acurácia de compra confirma: com metade dos pedidos atrasando cerca de 11 dias, nenhum estoque de segurança calculado sobre o lead time oficial segura.

## Como rodar

```bash
pip install -r requirements.txt
streamlit run codigo/02_painel.py
```

Antes, baixe a base (link abaixo) e extraia os CSVs em `dados/bruto/`, sem renomear.

Para só explorar os cálculos no terminal:

```bash
python codigo/01_explorar_dados.py
```

## Estrutura

```text
torre-controle-pcp/
├── dados/
│   ├── bruto/       # CSVs originais, nunca editados
│   └── tratado/     # saídas geradas pelo código
├── codigo/
│   ├── 01_explorar_dados.py   # motor: consumo, cobertura e filas
│   └── 02_painel.py           # vitrine: dashboard Streamlit
└── documentos/
```

Conta e tela são separadas de propósito: se a vitrine mudar, o motor continua.

## Base de dados e crédito

Projeto de estudo construído sobre a base pública **PharmaChain US — Pharma Supply Chain 2024–2025**, de Geetha Sagar Bonthu, no Kaggle, licenciada sob **CC BY 4.0**:

https://www.kaggle.com/datasets/geethasagarbonthu/pharmachain-us-pharma-supply-chain-2024-2025

É uma distribuidora farmacêutica fictícia, com 91 SKUs, 8 centros de distribuição e 2 anos de operação simulada. Os CSVs não são versionados neste repositório; baixe-os da fonte.

> Limitação conhecida: a base é de distribuição, não de manufatura — não tem BOM, MPS nem ordens de produção. O Módulo 1 valida a lógica de material, cobertura e acurácia de compra. A demonstração de MRP de fábrica virá com uma base sintética própria de metalúrgica.

## Roadmap

- [x] Módulo 1 — Material: ruptura, risco, excesso, capital parado e acurácia de compra
- [ ] Módulo 2 — Entrega: pedidos de venda × realizado, com risco de atraso
- [ ] Módulo 3 — Simulação de cenários sobre a base de material
- [ ] Base sintética de manufatura (BOM multinível, MPS, ordens de produção)
- [ ] Entrada por upload de relatório de ERP (Protheus/SAP) e, depois, conexão com banco

## Autor

**Ageu Santana Souza** — Analista de PCP/MRP Sênior, com experiência em MPS, MRP, S&OP/S&OE e estoques, e automação com Python, SQL e Power BI.

LinkedIn: https://www.linkedin.com/in/ageu-santana/
