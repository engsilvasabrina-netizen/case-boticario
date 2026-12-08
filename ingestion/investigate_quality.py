
from pathlib import Path
from decimal import Decimal, InvalidOperation
import contextlib
import pandas as pd
import re


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"
OUTPUT_DIR = BASE_DIR / "docs"

FILES = {
    "faturamento": "faturamento_db.csv",
    "produtos": "cadastro_produto.csv",
    "hierarquia": "hierarquia_comercial.csv",
}


def load_csv(filename):
    """Lê os identificadores como texto para preservar seus dígitos."""
    return pd.read_csv(
        INPUT_DIR / filename,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype=str
    )


def normalize_identifier(value):
    """Remove formatação e normaliza identificadores."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    # Trata notação científica sem conversão intermediária para float.
    if "E" in value.upper():
        try:
            value = format(Decimal(value), "f")
            if "." in value:
                value = value.rstrip("0").rstrip(".")
        except InvalidOperation:
            pass

    # Remove pontuação, espaços e outros caracteres.
    return re.sub(r"\D", "", value)


def parse_brazilian_number(value):
    """Converte números no padrão brasileiro para float."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    value = value.replace(".", "").replace(",", ".")

    try:
        return float(value)
    except ValueError:
        return None


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    faturamento = load_csv(FILES["faturamento"])
    produtos = load_csv(FILES["produtos"])
    hierarquia = load_csv(FILES["hierarquia"])

    report_path = OUTPUT_DIR / "quality_investigation.txt"

    with open(report_path, "w", encoding="utf-8") as report:
        with contextlib.redirect_stdout(report):

            print("=" * 65)
            print("INVESTIGAÇÃO DE QUALIDADE DOS DADOS")
            print("=" * 65)

            # 1. INVESTIGAÇÃO DE PRODUTOS
            print("\n1. CADASTRO DE PRODUTOS")

            produtos_validos = produtos.dropna(subset=["cod_ean"]).copy()
            produtos_validos["ean_normalizado"] = (
                produtos_validos["cod_ean"].apply(normalize_identifier)
            )

            duplicados_ean = produtos_validos[
                produtos_validos.duplicated(
                    "ean_normalizado", keep=False
                )
            ].sort_values("ean_normalizado")

            print(f"Linhas no cadastro: {len(produtos)}")
            print(f"Linhas sem EAN: {produtos['cod_ean'].isna().sum()}")
            print(
                "EANs duplicados (grupos):",
                duplicados_ean["ean_normalizado"].nunique()
            )

            atributos = [
                "des_material",
                "des_marca",
                "des_categoria",
                "des_subcategoria",
                "des_familia",
            ]

            if not duplicados_ean.empty:
                variacao = (
                    duplicados_ean.groupby("ean_normalizado")[atributos]
                    .nunique(dropna=False)
                )

                conflitos = variacao[(variacao > 1).any(axis=1)]

                print(
                    "EANs duplicados com divergência de atributos:",
                    len(conflitos)
                )

                if not conflitos.empty:
                    print("\nExemplos de EANs com divergências:")
                    print(conflitos.head(20).to_string())

                print("\nExemplos de EANs duplicados:")
                print(
                    duplicados_ean[
                        ["ean_normalizado"] + atributos
                    ].head(20).to_string(index=False)
                )
            else:
                print("Nenhum EAN duplicado encontrado.")

            # 2. FATURAMENTO SEM PRODUTO
            print("\n\n2. INTEGRIDADE REFERENCIAL: FATURAMENTO x PRODUTOS")

            faturamento["ean_normalizado"] = (
                faturamento["ean_sku"].apply(normalize_identifier)
            )

            produtos_ean = set(
                produtos_validos["ean_normalizado"].dropna()
            )

            sem_produto = ~faturamento["ean_normalizado"].isin(produtos_ean)

            faturamento["valor_numerico"] = (
                faturamento["valor"].apply(parse_brazilian_number)
            )

            vendas_sem_produto = faturamento[sem_produto]

            print("Total de vendas:", len(faturamento))
            print("Vendas sem correspondência de produto:", len(vendas_sem_produto))
            print(
                "EANs distintos sem cadastro:",
                vendas_sem_produto["ean_normalizado"].nunique()
            )
            print(
                "Faturamento associado às vendas sem produto: R$",
                round(vendas_sem_produto["valor_numerico"].sum(), 2)
            )

            print("\nExemplos de EANs sem cadastro:")
            print(
                vendas_sem_produto["ean_normalizado"]
                .value_counts()
                .head(20)
                .to_string()
            )

            # 3. INTEGRIDADE REFERENCIAL: HIERARQUIA
            print("\n\n3. INTEGRIDADE REFERENCIAL: FATURAMENTO x HIERARQUIA")

            faturamento["cnpj_normalizado"] = (
                faturamento["cnpj_distribuidor"].apply(normalize_identifier)
            )

            hierarquia["cnpj_normalizado"] = (
                hierarquia["cnpj_distribuidor"].apply(normalize_identifier)
            )

            cnpjs_hierarquia = set(
                hierarquia["cnpj_normalizado"].dropna()
            )

            cnpj_valido = faturamento["cnpj_normalizado"].str.len() == 14
            sem_hierarquia = ~faturamento["cnpj_normalizado"].isin(
                cnpjs_hierarquia
            )

            print("Total de vendas:", len(faturamento))
            print(
                "Vendas sem correspondência de CNPJ na hierarquia:",
                int(sem_hierarquia.sum())
            )
            print(
                "CNPJs de distribuidores com tamanho diferente de 14 dígitos:",
                int((~cnpj_valido).sum())
            )

            print("\nExemplos de CNPJs sem correspondência:")
            print(
                faturamento.loc[
                    sem_hierarquia, "cnpj_distribuidor"
                ].value_counts().head(20).to_string()
            )

            # 4. DUPLICIDADE NA CHAVE DA HIERARQUIA
            print("\n\n4. DUPLICIDADE DE CNPJ NA HIERARQUIA")

            cnpj_duplicado = hierarquia[
                hierarquia.duplicated("cnpj_normalizado", keep=False)
            ].sort_values("cnpj_normalizado")

            print(
                "CNPJs duplicados após normalização:",
                cnpj_duplicado["cnpj_normalizado"].nunique()
            )

            if not cnpj_duplicado.empty:
                print(cnpj_duplicado.to_string(index=False))

            # 5. RESUMO
            print("\n\n5. RESUMO")
            print("Investigação concluída.")
            print("Os dados originais não foram modificados.")

    print(f"Investigação concluída! Relatório salvo em: {report_path}")


if __name__ == "__main__":
    main()
