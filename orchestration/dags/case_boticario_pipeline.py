
from datetime import datetime, timedelta, timezone
from pathlib import Path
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
    """Valida volume, integridade, consistência financeira e qualidade dos dados."""
    client = bigquery.Client(project=PROJECT_ID)

    sql = f"""
        WITH origem AS (
            SELECT COUNT(*) AS registros_raw
            FROM `{PROJECT_ID}.{DATASET_ID}.raw_faturamento`
        ),

        analitico AS (
            SELECT
                COUNT(*) AS linhas_analiticas,
                COALESCE(SUM(qt_registros_origem), 0) AS registros_origem,
                COALESCE(SUM(vlr_total_faturado), 0) AS faturamento_total,
                COALESCE(SUM(qt_total_faturada), 0) AS quantidade_total,
                COALESCE(SUM(vlr_total_gmv), 0) AS gmv_total,

                COUNTIF(dt_mes_fatura IS NULL) AS datas_nulas,
                COUNTIF(vlr_total_faturado IS NULL) AS faturamento_nulo,
                COUNTIF(qt_total_faturada IS NULL) AS quantidade_nula,
                COUNTIF(vlr_total_gmv IS NULL) AS gmv_nulo,

                COUNTIF(
                    ABS(vlr_total_gmv - vlr_total_faturado * 1.2) > 0.01
                ) AS divergencias_gmv,

                COUNTIF(flg_produto_encontrado IS NULL)
                    AS flags_produto_nulas,

                COUNTIF(flg_hierarquia_encontrada IS NULL)
                    AS flags_hierarquia_nulas,

                COALESCE(
                    SUM(IF(
                        flg_produto_encontrado = FALSE,
                        qt_registros_origem,
                        0
                    )),
                    0
                ) AS registros_sem_produto,

                COALESCE(
                    SUM(IF(
                        flg_hierarquia_encontrada = FALSE,
                        qt_registros_origem,
                        0
                    )),
                    0
                ) AS registros_sem_hierarquia

            FROM `{PROJECT_ID}.{DATASET_ID}.fato_faturamento`
        ),

        duplicidades AS (
            SELECT
                COUNT(*) AS grupos_duplicados,
                COALESCE(SUM(registros_excedentes), 0)
                    AS registros_excedentes
            FROM (
                SELECT
                    COUNT(*) - 1 AS registros_excedentes
                FROM `{PROJECT_ID}.{DATASET_ID}.fato_faturamento`
                GROUP BY
                    dt_mes_fatura,
                    des_grupo_comercial,
                    cnpj_cliente,
                    ean_sku,
                    des_marca,
                    des_categoria,
                    des_head_comercial,
                    flg_produto_encontrado,
                    flg_hierarquia_encontrada
                HAVING COUNT(*) > 1
            )
        )

        SELECT *
        FROM origem
        CROSS JOIN analitico
        CROSS JOIN duplicidades
    """

    row = next(
        iter(client.query(sql, location=LOCATION).result())
    )

    print("\n========== VALIDAÇÃO ANALÍTICA ==========")

    print(f"Registros na origem: {row.registros_raw}")
    print(f"Linhas analíticas: {row.linhas_analiticas}")
    print(f"Registros representados: {row.registros_origem}")
    print(f"Faturamento total: R$ {row.faturamento_total}")
    print(f"Quantidade total: {row.quantidade_total}")
    print(f"GMV total: R$ {row.gmv_total}")

    print("\n--- Integridade ---")
    print(f"Datas nulas: {row.datas_nulas}")
    print(f"Faturamento nulo: {row.faturamento_nulo}")
    print(f"Quantidade nula: {row.quantidade_nula}")
    print(f"GMV nulo: {row.gmv_nulo}")
    print(f"Divergências no GMV: {row.divergencias_gmv}")

    print("\n--- Relacionamentos ---")
    print(f"Registros sem produto: {row.registros_sem_produto}")
    print(f"Registros sem hierarquia: {row.registros_sem_hierarquia}")
    print(f"Flags de produto nulas: {row.flags_produto_nulas}")
    print(f"Flags de hierarquia nulas: {row.flags_hierarquia_nulas}")

    print("\n--- Granularidade ---")
    print(f"Grupos duplicados: {row.grupos_duplicados}")
    print(f"Registros excedentes: {row.registros_excedentes}")

    if row.registros_raw == 0:
        raise ValueError("Tabela de origem vazia.")

    if row.registros_origem != row.registros_raw:
        raise ValueError(
            "Divergência entre registros de origem e analíticos."
        )

    if row.datas_nulas > 0:
        raise ValueError("Existem datas nulas na tabela analítica.")

    if (
        row.faturamento_nulo > 0
        or row.quantidade_nula > 0
        or row.gmv_nulo > 0
    ):
        raise ValueError(
            "Existem valores financeiros ou quantitativos nulos."
        )

    if row.divergencias_gmv > 0:
        raise ValueError(
            "Existem divergências na regra de cálculo do GMV."
        )

    if (
        row.flags_produto_nulas > 0
        or row.flags_hierarquia_nulas > 0
    ):
        raise ValueError("Existem flags de identificação nulas.")

    if row.grupos_duplicados > 0:
        raise ValueError(
            "Existem duplicidades na granularidade da fato."
        )

    print("\nATENÇÃO: registros sem produto ou hierarquia foram identificados.")
    print("Essas ocorrências são monitoradas e não bloqueiam o pipeline.")

    print("\nTodas as validações críticas foram aprovadas.")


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
