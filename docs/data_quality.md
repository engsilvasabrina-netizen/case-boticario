# Diagnóstico de Qualidade dos Dados

## 1. Objetivo

Documentar os problemas identificados nas bases de faturamento, cadastro de produtos e hierarquia comercial, bem como as estratégias de tratamento adotadas na construção do pipeline analítico.

O objetivo é preservar a rastreabilidade dos dados de origem, garantir a integridade dos relacionamentos e disponibilizar informações de qualidade para análise e acompanhamento.

## 2. Visão geral das bases

| Base | Registros de origem |
|---|---:|
| Faturamento | 9.493 |
| Cadastro de produtos | 973 |
| Hierarquia comercial | 103 |

## 3. Problemas identificados e tratamentos

### 3.1. Cadastro de produtos

**Diagnóstico:**
- 973 registros na base original.
- 1 registro sem EAN.
- 11 grupos de EANs duplicados.
- Nenhuma divergência de atributos entre os registros com EAN duplicado.

**Tratamento adotado:**
- Normalização dos identificadores EAN antes do relacionamento.
- Tratamento de valores em notação científica para evitar perda ou alteração de dígitos.
- Deduplicação do cadastro por EAN, mantendo um registro representativo quando os atributos são equivalentes.
- Preservação da base original na camada RAW.

A deduplicação é aplicada à dimensão de produtos, não aos registros de faturamento.

### 3.2. Faturamento sem correspondência de produto

**Diagnóstico:**
- 9.493 registros de faturamento.
- 489 registros sem correspondência no cadastro de produtos.
- 161 EANs distintos sem cadastro.
- R$ 25.410,15 associados aos registros sem correspondência.
- Aproximadamente 5,15% dos registros de origem não encontraram produto correspondente.

**Tratamento adotado:**
- Preservação de todos os registros de faturamento.
- Utilização de LEFT JOIN entre faturamento e cadastro de produtos.
- Criação do indicador `flg_produto_encontrado`.
- Exposição dos registros sem correspondência para investigação e acompanhamento.

**Ponto de atenção:**

A ausência de correspondência não significa necessariamente que o registro de faturamento esteja incorreto. Pode indicar um produto não cadastrado, uma divergência de identificador ou uma limitação da base de referência.

### 3.3. Faturamento sem correspondência de hierarquia comercial

**Diagnóstico:**
- 21 registros sem correspondência na hierarquia comercial.
- 1 identificador distinto de distribuidor associado aos registros sem correspondência.
- Foi identificada a presença de identificador em notação científica na base de faturamento.

**Tratamento adotado:**
- Normalização dos identificadores antes dos relacionamentos.
- Preservação dos registros sem correspondência.
- Utilização de LEFT JOIN com a hierarquia comercial.
- Criação do indicador `flg_hierarquia_encontrada`.

**Ponto de atenção:**

A presença de notação científica foi identificada durante a investigação, mas não é suficiente, isoladamente, para afirmar que ela explica a ausência de correspondência. A origem do identificador divergente precisa ser confirmada com a área responsável pela base.

Também não foi aplicada uma validação rígida de 14 dígitos, pois os identificadores observados na origem apresentam 15 dígitos e participam dos relacionamentos. A regra de formato deve ser confirmada com o responsável pelo dado.

### 3.4. Duplicidade na hierarquia comercial

**Diagnóstico:**
- 1 identificador duplicado após normalização.
- 2 linhas envolvidas.
- Os dois registros apresentam os mesmos atributos comerciais.

**Tratamento adotado:**
- Normalização do identificador.
- Deduplicação da dimensão quando os atributos dos registros são equivalentes.
- Monitoramento de possíveis conflitos de atributos em cargas futuras.

Caso sejam encontrados registros com o mesmo identificador e informações comerciais divergentes, a resolução deverá depender de uma regra de negócio definida com a área responsável.

### 3.5. Duplicidades no faturamento

**Diagnóstico:**
- 6 grupos de linhas integralmente duplicadas.
- 12 linhas envolvidas nas duplicidades.

**Tratamento adotado:**
- Preservação dos registros na camada RAW e no processamento analítico.
- Não exclusão automática das duplicidades.
- Necessidade de investigar a existência de identificador transacional e confirmar a regra de negócio.

**Justificativa:**

Sem uma chave transacional ou uma regra de negócio que permita distinguir duplicidade indevida de lançamentos legítimos, a exclusão automática poderia eliminar faturamento válido.

### 3.6. Valores negativos no faturamento

**Diagnóstico:**
- 101 registros com valores negativos.
- Valor total: -R$ 5.349,68.

**Tratamento adotado:**
- Preservação dos valores negativos.
- Não classificação automática como erro.
- Recomendação de análise dos códigos CFOP e validação com a área de negócio.

**Ponto de atenção:**

Os valores podem estar associados a devoluções, estornos ou ajustes. A interpretação depende da natureza da operação e das regras contábeis e comerciais aplicáveis.

## 4. Regras de modelagem e qualidade

As seguintes decisões orientam a construção da camada analítica:

1. Preservar os dados originais na camada RAW.
2. Realizar padronizações e normalizações na camada de transformação.
3. Deduplicar dimensões somente quando houver segurança de equivalência dos atributos.
4. Não descartar registros de faturamento por falhas de relacionamento.
5. Utilizar LEFT JOIN para preservar a cobertura da base de faturamento.
6. Expor indicadores de integridade referencial para produtos e hierarquia.
7. Não remover duplicidades de faturamento sem confirmação da regra de negócio.
8. Preservar valores negativos até a validação de sua natureza.
9. Documentar exceções e monitorar alterações na qualidade das bases.

## 5. Indicadores de monitoramento

| Indicador | Resultado identificado |
|---|---:|
| Registros de faturamento | 9.493 |
| Registros sem produto correspondente | 489 |
| EANs distintos sem cadastro | 161 |
| Faturamento sem produto correspondente | R$ 25.410,15 |
| Registros sem hierarquia correspondente | 21 |
| Identificadores duplicados na hierarquia | 1 |
| Grupos de duplicidade no faturamento | 6 |
| Linhas envolvidas em duplicidades no faturamento | 12 |
| Registros com valores negativos | 101 |
| Soma dos valores negativos | -R$ 5.349,68 |

## 6. Pontos pendentes de validação com o negócio

- Confirmar a origem dos EANs sem correspondência no cadastro.
- Validar o identificador de distribuidor sem correspondência na hierarquia.
- Confirmar o formato e a regra oficial dos identificadores de distribuidores.
- Investigar a existência de uma chave transacional para avaliar duplicidades no faturamento.
- Validar a interpretação dos valores negativos a partir dos códigos CFOP.
- Definir responsáveis e regras para atualização das bases de referência.

## 7. Conclusão

A estratégia adotada prioriza a preservação dos dados de origem, a transparência sobre limitações das bases e a rastreabilidade das transformações.

As inconsistências identificadas não são ocultadas por exclusões automáticas. Em vez disso, são expostas por indicadores de qualidade, permitindo que a camada analítica seja utilizada com maior transparência e que as pendências sejam direcionadas para validação com as áreas responsáveis.
