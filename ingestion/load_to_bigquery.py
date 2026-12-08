
from pathlib import Path

from google.cloud import bigquery


# Configurações do projeto
PROJECT_ID = "case-boticario-517018"
DATASET_ID = "case_boticario"
LOCATION = "southamerica-east1"

# Localização da pasta principal do projeto
BASE_DIR = Path(__file__).resolve().parents[1]
STAGING_DIR = BASE_DIR / "data" / "staging"

# Arquivos de origem e respectivas tabelas RAW
TABLES = {
    "faturamento.parquet": "raw_faturamento",
    "produtos.parquet": "raw_produtos",
    "hierarquia.parquet": "raw_hierarquia",
}


def load_parquet_to_bigquery(
    client: bigquery.Client,
    file_path: Path,
    table_name: str,
) -> None:
    """Carrega um arquivo Parquet para uma tabela do BigQuery."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {file_path}"
        )

    table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"

    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )

    print(f"\nIniciando carga: {table_name}")

    with file_path.open("rb") as parquet_file:
        job = client.load_table_from_file(
            parquet_file,
            table_id,
            job_config=job_config,
            location=LOCATION,
        )

    job.result()

    table = client.get_table(table_id)

    print(f"Carga concluída: {table_id}")
    print(f"Total de registros: {table.num_rows}")
    print(f"Total de colunas: {len(table.schema)}")


def main() -> None:
    """Executa a ingestão de todas as tabelas RAW."""

    client = bigquery.Client(project=PROJECT_ID)

    dataset = client.get_dataset(
        f"{PROJECT_ID}.{DATASET_ID}"
    )

    if dataset.location != LOCATION:
        raise ValueError(
            f"Região incorreta: {dataset.location}"
        )

    print("Conexão com BigQuery estabelecida!")
    print(f"Projeto: {PROJECT_ID}")
    print(f"Dataset: {DATASET_ID}")

    for file_name, table_name in TABLES.items():
        file_path = STAGING_DIR / file_name

        load_parquet_to_bigquery(
            client,
            file_path,
            table_name,
        )

    print("\nTodas as cargas foram concluídas!")


if __name__ == "__main__":
    main()
