
from datetime import datetime, timedelta, timezone
from pathlib import Path
from decimal import Decimal
import sys

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator

from google.cloud import bigquery


PROJECT_ID = "case-boticario-517018"
DATASET_ID = "case_boticario"
LOCATION = "southamerica-east1"

PROJECT_DIR = Path(__file__).resolve().parents[2]
PYTHON = sys.executable


def run_transformation():
    """Executa a procedure que materializa a tabela analítica."""
    client = bigquery.Client(project=PROJECT_ID)

    sql = f"""
        CALL `{PROJECT_ID}.{DATASET_ID}.sp_atualiza_fato_faturamento`();
    """

    job = client.query(sql, location=LOCATION)
    job.result()

    print("Stored procedure executada com sucesso.")


def validate_analytics():
    """Compara os registros da origem com a tabela analítica."""
    client = bigquery.Client(project=PROJECT_ID)

    sql = f"""
        WITH origem AS (
            SELECT COUNT(*) AS registros_raw
            FROM `{PROJECT_ID}.{DATASET_ID}.raw_faturamento`
        ),
        analitico AS (
            SELECT
                COUNT(*) AS linhas_analiticas,
                SUM(qt_registros_origem) AS registros_origem,
                SUM(vlr_total_faturado) AS faturamento_total,
                SUM(qt_total_faturada) AS quantidade_total,
                SUM(vlr_total_gmv) AS gmv_total,
                COUNTIF(dt_mes_fatura IS NULL) AS datas_nulas
            FROM `{PROJECT_ID}.{DATASET_ID}.fato_faturamento`
        )
        SELECT *
        FROM origem
        CROSS JOIN analitico
    """

    row = next(
        iter(client.query(sql, location=LOCATION).result())
    )

    print(f"Registros na origem: {row.registros_raw}")
    print(f"Linhas analíticas: {row.linhas_analiticas}")
    print(f"Registros representados: {row.registros_origem}")
    print(f"Faturamento: {row.faturamento_total}")
    print(f"Quantidade: {row.quantidade_total}")
    print(f"GMV: {row.gmv_total}")
    print(f"Datas nulas: {row.datas_nulas}")

    if row.registros_raw == 0:
        raise ValueError("Tabela de origem vazia.")

    if row.registros_origem != row.registros_raw:
        raise ValueError(
            "Divergência entre registros de origem e analíticos."
        )

    if row.datas_nulas > 0:
        raise ValueError(
            "Existem datas nulas na tabela analítica."
        )

    if abs(
        row.gmv_total - row.faturamento_total * Decimal("1.2")
    ) > Decimal("0.01"):
        raise ValueError(
            "Regra de cálculo do GMV não foi atendida."
        )

    print("Todas as validações foram aprovadas.")


with DAG(
    dag_id="case_boticario_pipeline",
    description="Pipeline de ingestão, transformação e validação de faturamento",
    start_date=datetime(2026, 12, 7, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "analytics_engineering",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["boticario", "bigquery", "analytics"],
) as dag:

    prepare_data = BashOperator(
        task_id="prepare_data",
        bash_command=(
            f'cd "{PROJECT_DIR}" && '
            f'"{PYTHON}" "{PROJECT_DIR}/ingestion/prepare_local.py"'
        ),
    )

    load_raw_tables = BashOperator(
        task_id="load_raw_tables",
        bash_command=(
            f'cd "{PROJECT_DIR}" && '
            f'"{PYTHON}" "{PROJECT_DIR}/ingestion/load_to_bigquery.py"'
        ),
    )

    transform_data = PythonOperator(
        task_id="run_transformation",
        python_callable=run_transformation,
    )

    validate_data = PythonOperator(
        task_id="validate_analytics",
        python_callable=validate_analytics,
    )

    prepare_data >> load_raw_tables >> transform_data >> validate_data
