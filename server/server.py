"""
Seazone CS Ops — Servidor local (FastAPI)
Inicie com: python server.py  (ou via start.bat)
Acesse:     http://localhost:8000/api/imovel/SCO0014
"""

import os, sys, json
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Any

import pandas as pd
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# ── Importações condicionais (mostram erro amigável se pacote faltar) ──────────
try:
    from pyathena import connect as athena_connect
    from pyathena.pandas.cursor import PandasCursor
    HAS_ATHENA = True
except ImportError:
    HAS_ATHENA = False

try:
    from google.cloud import bigquery as bq
    HAS_BQ = True
except ImportError:
    HAS_BQ = False

# ── Config ─────────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from config import (
    AWS_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN,
    ATHENA_S3_STAGING, ATHENA_WORKGROUP,
    GCP_PROJECT, GOOGLE_APPLICATION_CREDENTIALS,
    DB_SAPRON, DB_INPUT, DB_PRICING, DB_REVENUE, DB_COMPETITORS,
    SERVER_PORT,
)
from queries import (
    sql_listing_info, sql_special_prices,
    sql_revenue_13m, sql_future_prices,
    sql_meta_performance, sql_system_price,
)

# ── Conexões ───────────────────────────────────────────────────────────────────

def get_athena_connection(schema: str):
    """Cria conexão Athena com PandasCursor."""
    if not HAS_ATHENA:
        raise RuntimeError("pyathena não instalado. Execute: pip install pyathena[pandas]")
    if not ATHENA_S3_STAGING:
        raise RuntimeError("ATHENA_S3_STAGING não configurado. Veja as instruções de setup.")
    kwargs = dict(
        s3_staging_dir=ATHENA_S3_STAGING,
        region_name=AWS_REGION,
        work_group=ATHENA_WORKGROUP,
        schema_name=schema,
        cursor_class=PandasCursor,
    )
    if AWS_ACCESS_KEY_ID:
        kwargs["aws_access_key_id"]     = AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = AWS_SECRET_ACCESS_KEY
        if AWS_SESSION_TOKEN:
            kwargs["aws_session_token"] = AWS_SESSION_TOKEN
    # Sem credenciais explícitas → usa boto3 default chain (~/.aws/credentials, env, IAM role)
    return athena_connect(**kwargs)


def get_bq_client():
    """Cria client BigQuery."""
    if not HAS_BQ:
        raise RuntimeError("google-cloud-bigquery não instalado. Execute: pip install google-cloud-bigquery")
    if GOOGLE_APPLICATION_CREDENTIALS:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GOOGLE_APPLICATION_CREDENTIALS
    return bq.Client(project=GCP_PROJECT)


def run_athena(sql: str, schema: str) -> pd.DataFrame:
    conn = get_athena_connection(schema)
    cursor = conn.cursor()
    return cursor.execute(sql.strip()).as_pandas()


def run_bq(sql: str) -> pd.DataFrame:
    client = get_bq_client()
    return client.query(sql.strip()).to_dataframe()


# ── Helpers ────────────────────────────────────────────────────────────────────

def df_to_list(df: pd.DataFrame) -> list[dict]:
    """Converte DataFrame para lista de dicts JSON-safe."""
    def fix(v):
        if pd.isna(v) if isinstance(v, float) else False:
            return None
        if isinstance(v, (date, datetime)):
            return v.isoformat()
        if hasattr(v, "item"):  # numpy scalar
            return v.item()
        return v

    return [{k: fix(v) for k, v in row.items()} for row in df.to_dict("records")]


# ── FastAPI ────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("\n" + "="*60)
    print("  Seazone CS Ops - Servidor iniciado!")
    print(f"  URL: http://localhost:{SERVER_PORT}")
    print(f"  Athena:   {'[OK] pyathena' if HAS_ATHENA else '[FALTA] pip install pyathena[pandas]'}")
    print(f"  BigQuery: {'[OK] google-cloud-bigquery' if HAS_BQ else '[FALTA] pip install google-cloud-bigquery'}")
    print(f"  S3 staging: {ATHENA_S3_STAGING or '[NAO CONFIGURADO - edite start.bat]'}")
    print("="*60 + "\n")
    yield


app = FastAPI(
    title="Seazone CS Ops API",
    description="Dados consolidados de imóveis para o time de CS",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "athena": HAS_ATHENA, "bigquery": HAS_BQ}


@app.get("/api/imovel/{code}")
def get_imovel(code: str):
    code = code.strip().upper()
    if not code:
        raise HTTPException(400, "Código não fornecido")

    result: dict[str, Any] = {"code": code}
    errors: list[str] = []

    # ── 1. Listing info (Athena / saprondata) ─────────────────────────────────
    try:
        sqls = sql_listing_info(code, DB_SAPRON, DB_INPUT)

        df_status = run_athena(sqls["listing_status"], DB_SAPRON)
        if df_status.empty:
            raise HTTPException(404, f"Imóvel '{code}' não encontrado no data lake")
        result["info"] = df_to_list(df_status)[0]

        df_grupos = run_athena(sqls["setup_groups"], DB_INPUT)
        result["grupos"] = df_to_list(df_grupos)

    except HTTPException:
        raise
    except Exception as e:
        errors.append(f"listing_info: {e}")
        result["info"]   = {}
        result["grupos"] = []

    # ── 2. Preços especiais (Athena / inputdata) ──────────────────────────────
    try:
        df_sp = run_athena(sql_special_prices(code, DB_INPUT), DB_INPUT)
        result["precos_especiais"] = df_to_list(df_sp)
    except Exception as e:
        errors.append(f"special_prices: {e}")
        result["precos_especiais"] = []

    # ── 3. Performance 13 meses (Athena / revenue + competitors) ─────────────
    try:
        df_perf = run_athena(
            sql_revenue_13m(code, DB_REVENUE, DB_COMPETITORS),
            DB_REVENUE
        )
        result["performance"] = df_to_list(df_perf)
    except Exception as e:
        errors.append(f"revenue_13m: {e}")
        result["performance"] = []

    # ── 4. Calendário de preços futuros (Athena / pricingdata) ───────────────
    try:
        df_cal = run_athena(sql_future_prices(code, DB_PRICING), DB_PRICING)
        result["calendario"] = df_to_list(df_cal)
    except Exception as e:
        errors.append(f"future_prices: {e}")
        result["calendario"] = []

    # ── 5. Meta performance (BigQuery / meta) ─────────────────────────────────
    try:
        df_meta = run_bq(sql_meta_performance(code))
        result["meta"] = df_to_list(df_meta)
    except Exception as e:
        errors.append(f"meta_performance: {e}")
        result["meta"] = []

    # ── 6. System price / agressividade (BigQuery / system_price) ────────────
    try:
        df_sys = run_bq(sql_system_price(code))
        result["system_price"] = df_to_list(df_sys)
    except Exception as e:
        errors.append(f"system_price: {e}")
        result["system_price"] = []

    if errors:
        result["warnings"] = errors

    return JSONResponse(content=result)


if __name__ == "__main__":
    uvicorn.run("server:app", host="127.0.0.1", port=SERVER_PORT, reload=False)
