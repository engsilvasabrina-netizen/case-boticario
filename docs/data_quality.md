
# Diagnóstico de Qualidade dos Dados

## 1. Objetivo

Documentar os problemas identificados nas bases de faturamento,
cadastro de produtos e hierarquia comercial, definindo estratégias
de tratamento para o pipeline analítico.

## 2. Problemas identificados

### 2.1. Cadastro de produtos

- Base original: 973 registros.
- 1 registro sem preenchimento.
- 11 grupos de EAN duplicados.
- Nenhuma divergência nos atributos dos EANs duplicados.

**Tratamento proposto:**
- Isolar o registro sem EAN.
- Deduplicar a dimensão por EAN após normalização.
- Preservar evidências da quantidade de registros descartados.

### 2.2. Faturamento sem correspondência de produto

- 489 registros sem correspondência.
- 161 EANs distintos sem cadastro.
- Valor associado: R$ 25.410,15.

**Tratamento proposto:**
- Preservar os registros de faturamento.
- Realizar LEFT JOIN com o cadastro de produtos.
- Criar indicador de produto cadastrado.
- Identificar os registros sem correspondência para investigação.

### 2.3. Faturamento sem correspondência de hierarquia

- 21 registros sem correspondência de CNPJ.
- Os registros identificados apresentam CNPJ em notação científica.

**Tratamento proposto:**
- Normalizar identificadores antes dos relacionamentos.
- Preservar os registros sem correspondência.
- Criar indicador de hierarquia encontrada.
- Investigar a origem dos identificadores não correspondentes.

### 2.4. Duplicidade na hierarquia comercial

- 1 CNPJ duplicado após normalização.
- Os dois registros apresentam os mesmos atributos comerciais.

**Tratamento proposto:**
- Normalizar o CNPJ.
- Deduplicar a dimensão quando os atributos forem equivalentes.
- Monitorar conflitos de atributos em futuras cargas.

### 2.5. Duplicidades no faturamento

- 6 linhas integralmente duplicadas.

**Tratamento proposto:**
- Não excluir automaticamente.
- Investigar a existência de identificador transacional.
- Preservar os registros até confirmação da regra de negócio.

## 3. Princípios de tratamento

1. Preservar os dados originais na camada RAW.
2. Executar padronizações na camada de transformação.
3. Não descartar registros de faturamento por falhas de relacionamento.
4. Monitorar qualidade e integridade referencial.
5. Documentar regras e exceções.
