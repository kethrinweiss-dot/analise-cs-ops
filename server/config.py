"""
Seazone CS Ops — Configuração do servidor
Edite este arquivo com suas credenciais antes de iniciar.
"""
import os

# ─── AWS / Athena ─────────────────────────────────────────────────────────────
AWS_REGION            = os.getenv("AWS_REGION",            "us-east-1")
AWS_ACCESS_KEY_ID     = os.getenv("AWS_ACCESS_KEY_ID",     "")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
AWS_SESSION_TOKEN     = os.getenv("AWS_SESSION_TOKEN",     "")   # SSO / assume-role
ATHENA_S3_STAGING     = os.getenv("ATHENA_S3_STAGING",     "")   # ex: s3://seazone-athena-results/
ATHENA_WORKGROUP      = os.getenv("ATHENA_WORKGROUP",      "primary")

# ─── GCP / BigQuery ───────────────────────────────────────────────────────────
GCP_PROJECT              = os.getenv("GCP_PROJECT",              "data-resources-448418")
GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")  # path ao JSON

# ─── Nomes dos databases Athena (sufixos aleatórios — não mudam) ──────────────
DB_SAPRON       = "saprondata-9dkamzx2grjg"
DB_INPUT        = "inputdata-kdatqapgmwx1"
DB_PRICING      = "pricingdata-pzprucbusfet"
DB_REVENUE      = "revenuedata-ljkritvzunqm"
DB_COMPETITORS  = "competitorsdata-ytphkan8jhr0"

# ─── Server ───────────────────────────────────────────────────────────────────
SERVER_PORT = int(os.getenv("PORT", 8000))
