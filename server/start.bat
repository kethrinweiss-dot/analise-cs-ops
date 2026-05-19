@echo off
echo ===================================================
echo   Seazone CS Ops — Servidor
echo ===================================================
echo.

:: ─── Credenciais AWS ──────────────────────────────────────────────────────────
:: Opção A: descomente e preencha com suas credenciais
:: set AWS_ACCESS_KEY_ID=AKIA...
:: set AWS_SECRET_ACCESS_KEY=...
:: set AWS_REGION=us-east-1
:: set ATHENA_S3_STAGING=s3://seazone-athena-results/staging/

:: Opção B: Se seu DevOps configurou AWS SSO / profile, rode antes:
:: aws sso login --profile seazone
:: E defina o profile:
:: set AWS_PROFILE=seazone

:: ─── Credenciais GCP ──────────────────────────────────────────────────────────
:: Aponte para o arquivo JSON da service account:
:: set GOOGLE_APPLICATION_CREDENTIALS=C:\Users\compu\seazone-gcp-key.json

:: ─── Inicia servidor ──────────────────────────────────────────────────────────
py server.py
pause
