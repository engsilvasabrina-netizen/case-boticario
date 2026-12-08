# Engenharia Analítica de Dados | Grupo Boticário

**Case técnico — Analytics Engineer III**

Projeto de engenharia analítica desenvolvido para estruturar uma solução de dados de ponta a ponta, integrando preparação, ingestão, transformação, orquestração, validação de qualidade e visualização de indicadores comerciais.

O objetivo é transformar dados operacionais de faturamento, cadastro de produtos e hierarquia comercial em uma camada analítica confiável, rastreável e adequada à análise de desempenho do negócio.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 1. Dashboard analítico

**[Acessar o Dashboard — Painel de Desempenho Comercial | Grupo Boticário](https://datastudio.google.com/reporting/59742793-ae9e-4264-b3d0-583aa345392a)**

O dashboard foi desenvolvido no Looker Studio e está organizado em três perspectivas complementares:

-Páginas:
Visão Executiva: Acompanhar os principais indicadores de faturamento e desempenho comercial.
Análise de Produtos e Marcas:  Explorar o desempenho por produtos, marcas e categorias, identificando oportunidades e lacunas cadastrais. 
Qualidade e Confiabilidade dos Dados: Monitorar a integridade dos relacionamentos e a identificação de produtos e hierarquia comercial. 

A proposta é conectar indicadores de desempenho comercial à confiabilidade dos dados que sustentam essas análises.

-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 2. Objetivos da solução

A solução foi construída para atender a quatro objetivos principais:

- **Integrar diferentes fontes:** relacionar informações de faturamento, cadastro de produtos e hierarquia comercial.
- **Construir uma camada analítica:** disponibilizar dados transformados e organizados para consumo por ferramentas de BI.
- **Garantir rastreabilidade:** preservar registros sem correspondência cadastral, evitando perda silenciosa de informações durante os relacionamentos.
- **Evidenciar problemas de qualidade:** quantificar inconsistências e disponibilizar indicadores que apoiem sua investigação e correção.

Mais do que produzir um dashboard, o projeto busca estabelecer um fluxo reproduzível e transparente, no qual as decisões de tratamento dos dados sejam documentadas e passíveis de validação.

---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 3. Arquitetura da solução

A arquitetura foi organizada em etapas independentes, separando preparação, ingestão, transformação e consumo analítico.

                 FONTES DE DADOS
        ┌────────────┬────────────┬─────────────┐
        │ Faturamento│  Produtos  │  Hierarquia │
        │    CSV     │    CSV     │     CSV     │
        └────────────┴────────────┴─────────────┘
                          |
                          v
              PREPARAÇÃO E PROFILING
                   Python + Pandas
                          |
                          v
                  STAGING LOCAL
                      Parquet
                          |
                          v
                 GOOGLE BIGQUERY
                    CAMADA RAW
             ┌────────────┬────────────┐
             │ raw_fatura-│ raw_produtos│
             │   mento    │             │
             └────────────┴────────────┘
                          |
                  raw_hierarquia
                          |
                          v
                TRANSFORMAÇÃO SQL
              Stored Procedure BigQuery
                          |
                          v
                 CAMADA ANALÍTICA
                 fato_faturamento
                          |
                 VALIDAÇÃO DOS DADOS
                          |
                          v
                   LOOKER STUDIO
                Dashboard Comercial


A execução das etapas é coordenada por uma DAG no Apache Airflow.

### Componentes da arquitetura

| Componente:
| Python e Pandas: Leitura, preparação, profiling e investigação das bases.
| Parquet: Armazenamento intermediário dos dados preparados. 
| BigQuery RAW: Persistência das fontes originais carregadas. 
| SQL / Stored Procedure: Normalização, relacionamentos, agregações e construção da camada analítica. 
| Apache Airflow: Orquestração e dependências entre as etapas da pipeline. 
| BigQuery Analytics:  Disponibilização da tabela analítica para consumo. 
| Looker Studio: Visualização dos indicadores e exploração dos resultados. 

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 4. Tecnologias utilizadas

- **Linguagem:** Python e SQL.
- **Manipulação de dados:** Pandas.
- **Armazenamento intermediário:** Apache Parquet.
- **Orquestração:** Apache Airflow.
- **Plataforma de dados:** Google Cloud Platform.
- **Data Warehouse:** Google BigQuery.
- **Visualização:** Looker Studio.
- **Versionamento:** Git e GitHub.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 5. Organização do repositório

case-boticario/
│
├── data/
│   └── input/
│       ├── faturamento_db.csv
│       ├── cadastro_produto.csv
│       └── hierarquia_comercial.csv
│
├── docs/
│   ├── data_quality.md
│   ├── profiling_report.txt
│   └── quality_investigation.txt
│
├── ingestion/
│   ├── prepare_local.py
│   ├── load_to_bigquery.py
│   ├── profiling.py
│   └── investigate_quality.py
│
├── orchestration/
│   └── dags/
│       └── case_boticario_pipeline.py
│
├── sql/
│   └── analytics/
│       └── create_fato_faturamento.sql
│
├── tests/
│   └── test_ingestion.py
│
├── requirements.txt
└── README.md

### Responsabilidade dos principais módulos

**'ingestion/prepare_local.py'**

Realiza a leitura dos arquivos de origem, preservando os valores como texto durante a preparação. Essa decisão é especialmente importante para identificadores, como EANs e CNPJs, que não devem ser tratados como medidas numéricas.

Também gera os arquivos Parquet utilizados na ingestão.

**`ingestion/load_to_bigquery.py`**

Responsável pelo carregamento dos arquivos preparados para as tabelas RAW do BigQuery.

**`ingestion/profiling.py`**

Executa o profiling estrutural das fontes, identificando dimensões, tipos de dados, valores nulos, cardinalidade e duplicidades.

**`ingestion/investigate_quality.py`**

Concentra investigações mais específicas de qualidade, incluindo integridade referencial, duplicidade de identificadores e análise de valores negativos.

**`orchestration/dags/case_boticario_pipeline.py`**

Define a DAG responsável pela execução coordenada das etapas da pipeline.

**`sql/analytics/create_fato_faturamento.sql`**

Contém a lógica SQL para construção da camada analítica e atualização da tabela de faturamento.

**`docs/`**

Reúne os relatórios e a documentação das regras, investigações e resultados de qualidade dos dados.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 6. Pipeline de dados e orquestração

A pipeline foi implementada com Apache Airflow e organizada em quatro tarefas sequenciais.

**DAG:** `case_boticario_pipeline`

| Tarefa
| `prepare_data`: Lê as fontes CSV, preserva identificadores como texto e gera arquivos Parquet. 
| `load_raw_tables`: Carrega os arquivos preparados para as tabelas RAW do BigQuery. 
| `run_transformation`: Executa a transformação responsável pela atualização da camada analítica. 
| `validate_analytics`: Verifica os resultados e a consistência da tabela analítica. 

A separação das tarefas facilita a identificação de falhas, a manutenção e a evolução independente das etapas.

### Estratégia de execução

O fluxo segue a sequência:

1. Preparação local dos dados.
2. Carga das fontes na camada RAW.
3. Execução da transformação analítica.
4. Validação dos resultados.

A DAG permite acompanhar o estado de cada tarefa e identificar em qual etapa uma eventual falha ocorreu.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 7. Modelagem e transformação analítica

A camada analítica foi construída no BigQuery, tendo como principal estrutura a tabela:

`case-boticario-517018.case_boticario.fato_faturamento`

A transformação é executada pela stored procedure:

`case-boticario-517018.case_boticario.sp_atualiza_fato_faturamento`

### Granularidade

A tabela `fato_faturamento` apresenta granularidade agregada pela combinação de:

- Mês de faturamento.
- Cliente.
- Produto.
- Grupo comercial.
- Dimensões da hierarquia comercial.

Essa definição permite analisar o faturamento em diferentes perspectivas, mantendo uma referência à quantidade de registros que originaram cada linha agregada.

### Principais tratamentos realizados

**Normalização de identificadores**

Os identificadores são tratados como strings, evitando conversões numéricas indevidas, perda de precisão e alterações em valores utilizados nos relacionamentos.

Também foi implementado tratamento específico para EANs representados em notação científica, permitindo recuperar sua representação decimal antes da comparação com os identificadores do faturamento.

**Deduplicação cadastral**

Os EANs repetidos no cadastro de produtos foram investigados. Como os grupos identificados não apresentaram divergências nos atributos analisados, foi adotada uma estratégia de deduplicação para evitar multiplicação indevida de registros nos relacionamentos.

**Relacionamentos entre fontes**

Foram utilizados relacionamentos do tipo `LEFT JOIN` para preservar os registros de faturamento mesmo quando não existe correspondência no cadastro de produtos ou na hierarquia comercial.

**Indicadores de identificação**

A camada analítica disponibiliza flags que permitem distinguir registros com e sem correspondência cadastral, viabilizando análises de integridade referencial no dashboard.

**Agregações**

Os valores de faturamento são consolidados por meio de soma, mantendo a quantidade de registros de origem para apoiar as análises e as métricas de qualidade.

A modelagem preserva a distinção entre métricas comerciais e métricas de qualidade, evitando interpretar a quantidade de linhas agregadas como se fosse a quantidade original de transações.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 8. Diagnóstico e qualidade dos dados

O diagnóstico foi realizado antes e durante a construção da camada analítica, combinando profiling estrutural e investigações de integridade.

Os resultados evidenciaram problemas relevantes nas fontes e orientaram as decisões de transformação.

### 8.1 Perfil das fontes

| Fonte | Registros | Principais observações |
| Faturamento | 9.493 | Ausência de valores nulos nas colunas analisadas e presença de duplicidades integrais. |
| Cadastro de produtos | 973 | Um registro sem EAN e 11 grupos de EANs duplicados. |
| Hierarquia comercial | 103 | Ausência de preenchimento em algumas dimensões e identificadores duplicados. |

### 8.2 Integridade referencial — cadastro de produtos

A comparação entre faturamento e cadastro identificou:

| Indicador | Resultado |
| Registros de faturamento analisados | 9.493 |
| Registros sem correspondência de produto | 489 |
| EANs distintos sem cadastro | 161 |
| Faturamento associado aos registros sem produto | R$ 25.410,15 |

Os registros sem correspondência representam aproximadamente 5,15% dos registros de origem.

Esse resultado evidencia uma oportunidade de melhoria no processo de manutenção e integração do cadastro de produtos.

### 8.3 Integridade referencial — hierarquia comercial

Foram identificados 21 registros de faturamento sem correspondência na hierarquia comercial, associados a um identificador distinto de distribuidor.

A investigação também identificou particularidades na representação dos identificadores, incluindo valores em notação científica.

O tratamento desses casos requer validação da regra de identificação utilizada na origem, evitando assumir que diferenças de representação sejam necessariamente diferenças de identidade.

### 8.4 Duplicidades no cadastro de produtos

Foram identificados 11 grupos de EANs duplicados.

A análise dos atributos associados não identificou divergências entre os registros duplicados. Por isso, a deduplicação cadastral foi considerada adequada para evitar duplicações artificiais nos relacionamentos.

### 8.5 Duplicidades no faturamento

Foram encontrados seis grupos de linhas integralmente duplicadas, envolvendo 12 registros.

Entretanto, a ausência de um identificador único de transação impede concluir que essas linhas sejam necessariamente erros de origem.

Por esse motivo, os registros foram preservados, mantendo a rastreabilidade e deixando a decisão de exclusão condicionada à validação da regra de negócio.

### 8.6 Valores negativos

Foram identificados 101 registros com valores negativos, totalizando -R$ 5.349,68.

Esses valores podem representar devoluções, ajustes ou outras movimentações comerciais. Sua classificação definitiva depende da análise dos CFOPs e da confirmação das regras de negócio.

### Princípio adotado

A estratégia de qualidade prioriza:

- Preservação dos dados de origem.
- Tratamentos fundamentados em evidências.
- Transparência sobre registros sem correspondência.
- Não exclusão de informações sem justificativa de negócio.
- Exposição de métricas que permitam acompanhar a evolução da qualidade.

Os detalhes das investigações e das regras adotadas estão disponíveis em:

- `docs/data_quality.md`
- `docs/profiling_report.txt`
- `docs/quality_investigation.txt`

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 9. Indicadores e análise de negócio

O dashboard conecta os dados tratados às principais perspectivas de análise comercial.

### Desempenho comercial

A visão executiva permite acompanhar o comportamento do faturamento e seus principais indicadores, apoiando uma leitura consolidada do desempenho.

### Produtos e marcas

A análise por produto e marca permite identificar concentrações de faturamento, diferenças de desempenho e lacunas de identificação cadastral.

### Confiabilidade dos dados

A página de qualidade apresenta indicadores de identificação de produtos e hierarquia comercial, além de quantificar o impacto financeiro dos registros sem correspondência.

Essa perspectiva permite que problemas de qualidade deixem de ser apenas ocorrências técnicas e passem a ser acompanhados como dimensões relevantes da gestão do negócio.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 10. Segurança e boas práticas

O projeto considera práticas importantes para a manutenção de uma solução de dados:

- Uso de Application Default Credentials (ADC) para autenticação no Google Cloud.
- Não versionamento de credenciais ou arquivos de autenticação.
- Separação entre dados de entrada, arquivos intermediários, código e documentação.
- Uso de Git para versionamento das alterações.
- Organização da pipeline em etapas independentes.
- Preservação das fontes RAW para rastreabilidade.
- Documentação das decisões de tratamento e das limitações identificadas.

As credenciais devem permanecer fora do repositório e ser configuradas de acordo com o ambiente de execução.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 11. Como executar o projeto

### Pré-requisitos

- Python compatível com as dependências do projeto.
- Acesso a um projeto Google Cloud com permissões adequadas no BigQuery.
- Application Default Credentials configuradas.
- Dependências listadas em `requirements.txt`.
- Arquivos de origem disponíveis em `data/input/`.

### Instalação das dependências

bash
pip install -r requirements.txt


### Preparação dos dados

bash
python ingestion/prepare_local.py


### Carregamento para o BigQuery

bash
python ingestion/load_to_bigquery.py


### Execução da transformação

A transformação pode ser executada no BigQuery por meio da stored procedure:

sql
CALL `case-boticario-517018.case_boticario.sp_atualiza_fato_faturamento`();

### Orquestração

A execução completa é definida na DAG `case_boticario_pipeline`, localizada em `orchestration/dags/`.

As configurações de ambiente, autenticação e conexão com o Google Cloud devem estar disponíveis para o ambiente em que o Airflow será executado.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 12. Limitações e oportunidades de evolução

Alguns pontos identificados foram mantidos como oportunidades de evolução, em vez de receberem tratamentos automáticos sem confirmação de negócio.

| Tema | Oportunidade de evolução |
| Produtos sem cadastro | Investigar e corrigir os EANs sem correspondência na origem. |
| Hierarquia comercial | Validar os identificadores sem correspondência e as regras de normalização. |
| Duplicidades no faturamento | Confirmar a existência de uma chave transacional para distinguir duplicidade real de registros legítimos. |
| Valores negativos | Validar a classificação dos registros por CFOP e regras comerciais. |
| Qualidade contínua | Implementar monitoramento recorrente e alertas para indicadores de qualidade. |
| Testes | Ampliar a cobertura de testes automatizados para transformações e regras de negócio. |
| Escalabilidade | Evoluir a solução para execução incremental, conforme disponibilidade de chaves e critérios de atualização das fontes. |

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

## 13. Considerações finais

O projeto demonstra a implementação de um fluxo de engenharia analítica de ponta a ponta, desde a preparação das fontes até a disponibilização de indicadores para análise.

As decisões técnicas foram orientadas por três princípios:

1. **Confiabilidade:** garantir que os dados utilizados nas análises sejam tratados de maneira consistente.
2. **Rastreabilidade:** preservar informações e tornar explícitas as limitações e inconsistências identificadas.
3. **Valor para o negócio:** transformar problemas técnicos em indicadores que apoiem a tomada de decisão.

A solução integra engenharia de dados, modelagem analítica e visualização, estabelecendo uma base estruturada para análises comerciais e evolução contínua da qualidade dos dados.

----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

**Dashboard:** [Painel de Desempenho Comercial | Grupo Boticário](https://datastudio.google.com/reporting/59742793-ae9e-4264-b3d0-583aa345392a)