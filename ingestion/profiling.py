
from pathlib import Path
import pandas as pd
import contextlib

# Diretório principal do projeto
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"
OUTPUT_DIR = BASE_DIR / "docs"

# Arquivos que serão analisados
FILES = {
    "faturamento": "faturamento_db.csv",
    "produtos": "cadastro_produto.csv",
    "hierarquia": "hierarquia_comercial.csv",
}


def load_csv(file_path):
    """Carrega um arquivo CSV."""
    return pd.read_csv(
        file_path,
        sep=None,
        engine="python",
        encoding="utf-8-sig"
    )


def profile_dataframe(name, df):
    """Analisa a estrutura e a qualidade dos dados."""

    print("\n" + "=" * 60)
    print(f"BASE: {name.upper()}")
    print("=" * 60)

    print(f"Linhas: {df.shape[0]}")
    print(f"Colunas: {df.shape[1]}")

    print("\nNomes das colunas:")
    print(df.columns.tolist())

    print("\nTipos de dados:")
    print(df.dtypes.to_string())

    print("\nValores nulos:")
    print(df.isnull().sum().to_string())

    print(f"\nLinhas duplicadas: {df.duplicated().sum()}")

    print("\nValores distintos por coluna:")
    print(df.nunique(dropna=True).to_string())


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = OUTPUT_DIR / "profiling_report.txt"

    with open(report_path, "w", encoding="utf-8") as report:
        with contextlib.redirect_stdout(report):

            for name, filename in FILES.items():
                file_path = INPUT_DIR / filename

                if not file_path.exists():
                    print(f"Arquivo não encontrado: {filename}")
                    continue

                df = load_csv(file_path)
                profile_dataframe(name, df)

    print(f"Análise concluída! Relatório salvo em: {report_path}")


if __name__ == "__main__":
    main()
