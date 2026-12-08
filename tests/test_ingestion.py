
from pathlib import Path
import pandas as pd
import pytest


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"
STAGING_DIR = BASE_DIR / "data" / "staging"

EXPECTED_FILES = {
    "faturamento": {
        "source": "faturamento_db.csv",
        "columns": [
            "dt_fatura",
            "grp_comercial",
            "cnpj_distribuidor",
            "cnpj_cliente",
            "ean_sku",
            "cod_cfop",
            "cod_vendedor",
            "vlr_comissao_vendedor",
            "valor",
            "qtd",
        ],
        "identifiers": ["cnpj_distribuidor", "cnpj_cliente", "ean_sku"],
    },
    "produtos": {
        "source": "cadastro_produto.csv",
        "columns": [
            "cod_ean",
            "des_material",
            "des_marca",
            "des_categoria",
            "des_subcategoria",
            "des_familia",
        ],
        "identifiers": ["cod_ean"],
    },
    "hierarquia": {
        "source": "hierarquia_comercial.csv",
        "columns": [
            "cnpj_distribuidor",
            "grp_comercial",
            "regiao_escritorio_vendas",
            "cd_faturamento",
            "estado_faturamento",
            "head_comercial",
            "gerente",
            "executivo",
            "canal",
        ],
        "identifiers": ["cnpj_distribuidor"],
    },
}


@pytest.mark.parametrize("name", EXPECTED_FILES.keys())
def test_parquet_file_exists(name):
    """Verifica se o arquivo Parquet foi gerado."""
    parquet_path = STAGING_DIR / f"{name}.parquet"

    assert parquet_path.exists()
    assert parquet_path.stat().st_size > 0


@pytest.mark.parametrize("name", EXPECTED_FILES.keys())
def test_row_count_preserved(name):
    """Verifica se a quantidade de registros foi preservada."""
    config = EXPECTED_FILES[name]

    source_path = INPUT_DIR / config["source"]
    parquet_path = STAGING_DIR / f"{name}.parquet"

    source_df = pd.read_csv(
        source_path,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype="string",
    )

    parquet_df = pd.read_parquet(parquet_path)

    assert len(parquet_df) == len(source_df)


@pytest.mark.parametrize("name", EXPECTED_FILES.keys())
def test_expected_columns_exist(name):
    """Verifica se todas as colunas originais estão presentes."""
    config = EXPECTED_FILES[name]
    parquet_path = STAGING_DIR / f"{name}.parquet"

    df = pd.read_parquet(parquet_path)

    for column in config["columns"]:
        assert column in df.columns


@pytest.mark.parametrize("name", EXPECTED_FILES.keys())
def test_identifiers_are_strings(name):
    """Verifica se os identificadores foram preservados como texto."""
    config = EXPECTED_FILES[name]
    parquet_path = STAGING_DIR / f"{name}.parquet"

    df = pd.read_parquet(parquet_path)

    for column in config["identifiers"]:
        values = df[column].dropna()

        assert values.map(lambda value: isinstance(value, str)).all(), (
            f"A coluna {column} da base {name} contém valores que não são texto."
        )


@pytest.mark.parametrize("name", EXPECTED_FILES.keys())
def test_ingestion_metadata_exists(name):
    """Verifica se os metadados de ingestão foram adicionados."""
    parquet_path = STAGING_DIR / f"{name}.parquet"

    df = pd.read_parquet(parquet_path)

    assert "source_file" in df.columns
    assert "ingested_at_utc" in df.columns
    assert df["source_file"].notna().all()
    assert df["ingested_at_utc"].notna().all()
