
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
    """
    Carrega os dados preservando os valores originais como texto.

    Evita alterações em identificadores como EANs e CNPJs
    durante a leitura dos arquivos.
    """
    return pd.read_csv(
        file_path,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype="string"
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

    print("\nTipos de dados na leitura:")
    print(df.dtypes.to_string())

    print("\nValores nulos:")
    print(df.isnull().sum().to_string())

    # Análise detalhada de duplicidades
    mascara_duplicados = df.duplicated(keep=False)

    grupos_duplicados = (
        df.loc[mascara_duplicados]
        .drop_duplicates()
        .shape[0]
    )

    linhas_envolvidas = int(mascara_duplicados.sum())
    linhas_excedentes = int(df.duplicated().sum())

    print("\nAnálise de duplicidades:")
    print(f"Grupos de linhas integralmente duplicadas: {grupos_duplicados}")
    print(f"Linhas envolvidas em duplicidades: {linhas_envolvidas}")
    print(f"Linhas excedentes após a primeira ocorrência: {linhas_excedentes}")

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
