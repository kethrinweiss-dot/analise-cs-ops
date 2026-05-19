# Seazone CS Ops — Servidor Local

## Pré-requisitos

1. **Python 3.10+** — Instale em https://www.python.org/downloads/windows/
   - Marque ✅ "Add Python to PATH" durante a instalação

2. **Credenciais AWS** (para Athena)
   - Peça ao DevOps: Access Key ID + Secret Access Key
   - Region: `us-east-1`
   - S3 staging bucket: pergunte ao DevOps (algo como `s3://seazone-athena-results/staging/`)

3. **Credenciais GCP** (para BigQuery)
   - Peça ao DevOps: arquivo JSON de service account
   - Project: `data-resources-448418` (já configurado)

## Instalação

```
# 1. Clique duas vezes em install.bat
#    OU rode no terminal:
pip install -r requirements.txt
```

## Configuração de Credenciais

Abra `start.bat` em um editor de texto e preencha:

```bat
set AWS_ACCESS_KEY_ID=AKIA...
set AWS_SECRET_ACCESS_KEY=...
set AWS_REGION=us-east-1
set ATHENA_S3_STAGING=s3://seazone-athena-results/staging/
set GOOGLE_APPLICATION_CREDENTIALS=C:\Users\compu\seazone-gcp-key.json
```

## Iniciar o servidor

```
# Clique duas vezes em start.bat
#    OU rode no terminal:
python server.py
```

Servidor sobe em http://localhost:8000

## Testar

Abra no browser:
- http://localhost:8000/health
- http://localhost:8000/api/imovel/SCO0014

## Usar com o Dashboard

Abra `seazone_cs_ops_v2.html` (em Downloads) no browser.
Com o servidor rodando, basta digitar qualquer código e clicar **Buscar**.

## Estrutura dos Databases

| Database Athena           | Tabelas principais                              |
|---------------------------|------------------------------------------------|
| saprondata-9dkamzx2grjg   | listing_status, listing_otas                   |
| inputdata-kdatqapgmwx1    | setup_groups, special_prices                   |
| revenuedata-ljkritvzunqm  | daily_revenue_sapron_active, reservations_sapron |
| competitorsdata-ytphkan8jhr0 | competitors_plus, daily_revenue_competitors  |
| pricingdata-pzprucbusfet  | last_offered_price, historical_prices          |

| Dataset GCP (BigQuery)    | Tabelas principais                              |
|---------------------------|------------------------------------------------|
| meta                      | output_monthly, performance_dash               |
| system_price              | aggressiveness_prices_and_levels_by_id_seazone |
| competitors               | competitors_historical, listing_category       |
