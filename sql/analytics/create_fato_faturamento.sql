
-- ============================================================
-- CAMADA ANALITICA - FATO FATURAMENTO
-- Granularidade:
-- Mes + Cliente + Produto + Dimensoes Comerciais
--
-- Objetivo:
-- Enriquecer os dados de faturamento com cadastro de produtos
-- e hierarquia comercial, preservando registros sem correspondencia.
-- ============================================================

CREATE OR REPLACE PROCEDURE
  `case-boticario-517018.case_boticario.sp_atualiza_fato_faturamento`()
BEGIN

  CREATE OR REPLACE TABLE
    `case-boticario-517018.case_boticario.fato_faturamento` AS

  WITH faturamento_tratado AS (

    SELECT
      SAFE.PARSE_DATE('%Y-%m-%d', TRIM(dt_fatura))
        AS dt_fatura,

      TRIM(grp_comercial) AS des_grupo_comercial,

      REGEXP_REPLACE(
        TRIM(cnpj_distribuidor),
        r'[^0-9]',
        ''
      ) AS cnpj_distribuidor,

      REGEXP_REPLACE(
        TRIM(cnpj_cliente),
        r'[^0-9]',
        ''
      ) AS cnpj_cliente,

      REGEXP_REPLACE(
        TRIM(ean_sku),
        r'[^0-9]',
        ''
      ) AS ean_sku,

      SAFE_CAST(
        REPLACE(TRIM(valor), ',', '.') AS NUMERIC
      ) AS vlr_faturado,

      SAFE_CAST(TRIM(qtd) AS INT64)
        AS qt_faturada

    FROM
      `case-boticario-517018.case_boticario.raw_faturamento`
  ),

  -- ==========================================================
  -- NORMALIZACAO DO CADASTRO DE PRODUTOS
  -- Expande EANs em notacao cientifica antes da comparacao.
  -- Preserva os identificadores que ja estao em formato texto.
  -- ==========================================================

  produtos_normalizados AS (

    SELECT
      CASE
        WHEN REGEXP_CONTAINS(
          TRIM(cod_ean),
          r'^[0-9]+(\.[0-9]+)?[eE][+-]?[0-9]+$'
        )
        THEN COALESCE(
          REGEXP_REPLACE(
            CAST(
              SAFE_CAST(TRIM(cod_ean) AS BIGNUMERIC)
              AS STRING
            ),
            r'[^0-9]',
            ''
          ),
          REGEXP_REPLACE(
            TRIM(cod_ean),
            r'[^0-9]',
            ''
          )
        )

        ELSE REGEXP_REPLACE(
          TRIM(cod_ean),
          r'[^0-9]',
          ''
        )
      END AS ean_sku,

      TRIM(des_material) AS des_material,
      TRIM(des_marca) AS des_marca,
      TRIM(des_categoria) AS des_categoria

    FROM
      `case-boticario-517018.case_boticario.raw_produtos`

    WHERE
      cod_ean IS NOT NULL
      AND TRIM(cod_ean) != ''
  ),

  -- ==========================================================
  -- DEDUPLICACAO DO CADASTRO DE PRODUTOS
  -- Mantem um registro por EAN normalizado.
  -- ==========================================================

  produtos_tratados AS (

    SELECT
      ean_sku,
      des_marca,
      des_categoria,

      ROW_NUMBER() OVER (
        PARTITION BY ean_sku
        ORDER BY
          des_material,
          des_marca,
          des_categoria
      ) AS rn

    FROM
      produtos_normalizados
  ),

  dim_produtos AS (

    SELECT
      ean_sku,
      des_marca,
      des_categoria

    FROM
      produtos_tratados

    WHERE
      rn = 1
  ),

  -- ==========================================================
  -- TRATAMENTO DA HIERARQUIA COMERCIAL
  -- ==========================================================

  hierarquia_tratada AS (

    SELECT
      REGEXP_REPLACE(
        TRIM(cnpj_distribuidor),
        r'[^0-9]',
        ''
      ) AS cnpj_distribuidor,

      TRIM(head_comercial) AS des_head_comercial,

      ROW_NUMBER() OVER (
        PARTITION BY
          REGEXP_REPLACE(
            TRIM(cnpj_distribuidor),
            r'[^0-9]',
            ''
          )
        ORDER BY
          head_comercial
      ) AS rn

    FROM
      `case-boticario-517018.case_boticario.raw_hierarquia`

    WHERE
      cnpj_distribuidor IS NOT NULL
      AND TRIM(cnpj_distribuidor) != ''
  ),

  dim_hierarquia AS (

    SELECT
      cnpj_distribuidor,
      des_head_comercial

    FROM
      hierarquia_tratada

    WHERE
      rn = 1
  ),

  -- ==========================================================
  -- ENRIQUECIMENTO DO FATURAMENTO
  -- LEFT JOIN preserva registros sem cadastro.
  -- ==========================================================

  faturamento_enriquecido AS (

    SELECT
      DATE_TRUNC(f.dt_fatura, MONTH) AS dt_mes_fatura,

      f.cnpj_cliente,
      f.ean_sku,
      f.des_grupo_comercial,

      COALESCE(
        p.des_marca,
        'Sem cadastro'
      ) AS des_marca,

      COALESCE(
        p.des_categoria,
        'Sem categoria'
      ) AS des_categoria,

      COALESCE(
        h.des_head_comercial,
        'Sem cadastro'
      ) AS des_head_comercial,

      f.vlr_faturado,
      f.qt_faturada,

      p.ean_sku IS NOT NULL
        AS flg_produto_encontrado,

      h.cnpj_distribuidor IS NOT NULL
        AS flg_hierarquia_encontrada

    FROM
      faturamento_tratado f

    LEFT JOIN
      dim_produtos p
      ON f.ean_sku = p.ean_sku

    LEFT JOIN
      dim_hierarquia h
      ON f.cnpj_distribuidor = h.cnpj_distribuidor
  )

  -- ==========================================================
  -- AGREGACAO DA TABELA FATO
  -- ==========================================================

  SELECT
    dt_mes_fatura,
    des_grupo_comercial,
    cnpj_cliente,
    ean_sku,
    des_marca,
    des_categoria,
    des_head_comercial,

    SUM(vlr_faturado) AS vlr_total_faturado,

    SUM(qt_faturada) AS qt_total_faturada,

    SUM(vlr_faturado) * 1.2 AS vlr_total_gmv,

    flg_produto_encontrado,
    flg_hierarquia_encontrada,

    COUNT(*) AS qt_registros_origem

  FROM
    faturamento_enriquecido

  GROUP BY
    dt_mes_fatura,
    des_grupo_comercial,
    cnpj_cliente,
    ean_sku,
    des_marca,
    des_categoria,
    des_head_comercial,
    flg_produto_encontrado,
    flg_hierarquia_encontrada;

END;
