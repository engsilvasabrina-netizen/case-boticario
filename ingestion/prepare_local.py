
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"
STAGING_DIR = BASE_DIR / "data" / "staging"

FILES = {
    "faturamento": {
        "filename": "faturamento_db.csv",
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
    },
    "produtos": {
        "filename": "cadastro_produto.csv",
        "columns": [
            "cod_ean",
            "des_material",
            "des_marca",
            "des_categoria",
            "des_subcategoria",
            "des_familia",
        ],
    },
    "hierarquia": {
        "filename": "hierarquia_comercial.csv",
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
    },
}


def load_and_validate(name, config):
    """Lê o CSV e valida sua estrutura."""

    file_path = INPUT_DIR / config["filename"]

    if not file_path.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {file_path}"
        )

    df = pd.read_csv(
        file_path,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype="string",
    )

    missing_columns = set(config["columns"]) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"{name}: colunas obrigatórias ausentes: "
            f"{sorted(missing_columns)}"
        )

    print(f"\nBase: {name}")
    print(f"Arquivo: {config['filename']}")
    print(f"Registros lidos: {len(df)}")
    print(f"Colunas validadas: {len(config['columns'])}")

    return df


def main():
    STAGING_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("INÍCIO DA PREPARAÇÃO LOCAL DOS DADOS")
    print("=" * 55)

    # Primeiro valida todas as bases.
    dataframes = {}

    for name, config in FILES.items():
        dataframes[name] = load_and_validate(name, config)

    # Só grava os arquivos depois que todas as bases passaram.
    ingestion_time = datetime.now(timezone.utc).isoformat()

    for name, df in dataframes.items():
        df = df.copy()

        df["source_file"] = FILES[name]["filename"]
        df["ingested_at_utc"] = ingestion_time

        output_path = STAGING_DIR / f"{name}.parquet"

        df.to_parquet(
            output_path,
            engine="pyarrow",
            index=False,
        )

        print(f"Parquet gerado: {output_path}")

    print("\n" + "=" * 55)
    print("PREPARAÇÃO CONCLUÍDA COM SUCESSO!")
    print("=" * 55)


if __name__ == "__main__":
    main()
