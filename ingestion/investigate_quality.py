
from pathlib import Path
from decimal import Decimal, InvalidOperation
import contextlib
import re

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "input"
OUTPUT_DIR = BASE_DIR / "docs"

FILES = {
    "faturamento": "faturamento_db.csv",
    "produtos": "cadastro_produto.csv",
    "hierarquia": "hierarquia_comercial.csv",
}

ATRIBUTOS_PRODUTO = [
    "des_material",
    "des_marca",
    "des_categoria",
    "des_subcategoria",
    "des_familia",
]

COLUNAS_FATURAMENTO = [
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
]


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
    """Normaliza identificadores, inclusive valores em notação científica."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    if "E" in value.upper():
        try:
            value = format(Decimal(value), "f")
            if "." in value:
                value = value.rstrip("0").rstrip(".")
        except InvalidOperation:
            pass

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


def investigate_products(produtos):
    print("\n1. CADASTRO DE PRODUTOS")

    produtos_validos = produtos.dropna(subset=["cod_ean"]).copy()
    produtos_validos["ean_normalizado"] = (
        produtos_validos["cod_ean"].apply(normalize_identifier)
    )

    produtos_validos = produtos_validos[
        produtos_validos["ean_normalizado"].notna()
        & produtos_validos["ean_normalizado"].ne("")
    ]

    duplicados_ean = produtos_validos[
        produtos_validos.duplicated(
            "ean_normalizado",
            keep=False
        )
    ].sort_values("ean_normalizado")

    print(f"Linhas no cadastro: {len(produtos)}")
    print(f"Linhas sem EAN: {produtos['cod_ean'].isna().sum()}")
    print(
        "EANs duplicados (grupos):",
        duplicados_ean["ean_normalizado"].nunique()
    )

    if duplicados_ean.empty:
        print("Nenhum EAN duplicado encontrado.")
    else:
        variacao = (
            duplicados_ean.groupby("ean_normalizado")[ATRIBUTOS_PRODUTO]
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
                ["ean_normalizado"] + ATRIBUTOS_PRODUTO
            ].head(20).to_string(index=False)
        )

    produtos_ean = set(produtos_validos["ean_normalizado"])

    return produtos_ean


def investigate_product_integrity(faturamento, produtos_ean):
    print("\n\n2. INTEGRIDADE REFERENCIAL: FATURAMENTO x PRODUTOS")

    faturamento["ean_normalizado"] = (
        faturamento["ean_sku"].apply(normalize_identifier)
    )

    faturamento["valor_numerico"] = (
        faturamento["valor"].apply(parse_brazilian_number)
    )

    sem_produto = (
        faturamento["ean_normalizado"].isna()
        | ~faturamento["ean_normalizado"].isin(produtos_ean)
    )

    vendas_sem_produto = faturamento[sem_produto]

    print("Total de registros:", len(faturamento))
    print(
        "Registros sem correspondência de produto:",
        len(vendas_sem_produto)
    )
    print(
        "EANs distintos sem cadastro:",
        vendas_sem_produto["ean_normalizado"].nunique()
    )
    print(
        "Faturamento associado aos registros sem produto: R$",
        round(vendas_sem_produto["valor_numerico"].sum(), 2)
    )

    print("\nExemplos de EANs sem cadastro:")
    print(
        vendas_sem_produto["ean_normalizado"]
        .value_counts()
        .head(20)
        .to_string()
    )


def investigate_hierarchy(faturamento, hierarquia):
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

    sem_hierarquia = (
        faturamento["cnpj_normalizado"].isna()
        | ~faturamento["cnpj_normalizado"].isin(cnpjs_hierarquia)
    )

    vendas_sem_hierarquia = faturamento[sem_hierarquia]

    print("Total de registros:", len(faturamento))
    print(
        "Registros sem correspondência na hierarquia:",
        len(vendas_sem_hierarquia)
    )
    print(
        "Distribuidores distintos sem correspondência:",
        vendas_sem_hierarquia["cnpj_normalizado"].nunique()
    )

    print("\nComprimentos dos identificadores de distribuidores:")
    print(
        faturamento["cnpj_normalizado"]
        .dropna()
        .str.len()
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nExemplos de identificadores sem correspondência:")
    print(
        vendas_sem_hierarquia["cnpj_distribuidor"]
        .value_counts()
        .head(20)
        .to_string()
    )


def investigate_hierarchy_duplicates(hierarquia):
    print("\n\n4. DUPLICIDADE DE IDENTIFICADORES NA HIERARQUIA")

    hierarquia["cnpj_normalizado"] = (
        hierarquia["cnpj_distribuidor"].apply(normalize_identifier)
    )

    hierarquia_validos = hierarquia[
        hierarquia["cnpj_normalizado"].notna()
        & hierarquia["cnpj_normalizado"].ne("")
    ]

    duplicados = hierarquia_validos[
        hierarquia_validos.duplicated(
            "cnpj_normalizado",
            keep=False
        )
    ].sort_values("cnpj_normalizado")

    print(
        "Identificadores duplicados (grupos):",
        duplicados["cnpj_normalizado"].nunique()
    )
    print("Linhas envolvidas em duplicidade:", len(duplicados))

    if not duplicados.empty:
        print("\nDetalhes dos identificadores duplicados:")
        print(duplicados.to_string(index=False))


def investigate_billing_duplicates(faturamento):
    print("\n\n5. DUPLICIDADE NO FATURAMENTO")

    duplicados = faturamento[
        faturamento.duplicated(
            subset=COLUNAS_FATURAMENTO,
            keep=False
        )
    ]

    grupos_duplicados = (
        duplicados[COLUNAS_FATURAMENTO]
        .drop_duplicates()
        .shape[0]
    )

    print(
        "Grupos de linhas integralmente duplicadas:",
        grupos_duplicados
    )
    print("Linhas envolvidas em duplicidade:", len(duplicados))

    print(
        "Observação: sem identificador de transação, "
        "não é possível afirmar que duplicidades sejam erros."
    )


def investigate_negative_values(faturamento):
    print("\n\n6. ANÁLISE DE VALORES NEGATIVOS")

    valores = faturamento["valor"].apply(parse_brazilian_number)
    valores_negativos = valores[valores < 0]

    print("Registros com valor negativo:", len(valores_negativos))
    print(
        "Valor total negativo: R$",
        round(valores_negativos.sum(), 2)
    )

    print(
        "Observação: podem representar devoluções ou ajustes; "
        "a confirmação depende da análise do CFOP."
    )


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

            produtos_ean = investigate_products(produtos)

            investigate_product_integrity(
                faturamento,
                produtos_ean
            )

            investigate_hierarchy(
                faturamento,
                hierarquia
            )

            investigate_hierarchy_duplicates(hierarquia)

            investigate_billing_duplicates(faturamento)

            investigate_negative_values(faturamento)

            print("\n\n7. RESUMO")
            print("Investigação concluída.")
            print("Os dados originais não foram modificados.")

    print(f"Investigação concluída! Relatório salvo em: {report_path}")


if __name__ == "__main__":
    main()
