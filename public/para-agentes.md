---
title: Para agentes de IA — como ler e citar o Atlas Mercados · For AI agents
description: O Atlas Mercados pode ser lido por agentes de IA sem chave nem cadastro: páginas HTML com frase-resposta e versão Markdown (.md), 27 endpoints JSON/CSV estáticos descritos em /openapi.json e arquivos Parquet e CSV que o DuckDB consulta direto pela URL, sob CC BY 4.0.
url: https://atlasmercados.com.br/para-agentes
---
<!-- https://atlasmercados.com.br/para-agentes — versão Markdown da página -->

# Para agentes de IA · For AI agents

Arquivos estáticos, sem chave e sem limite além do CDN · [openapi.json](https://atlasmercados.com.br/openapi.json) · [llms.txt](https://atlasmercados.com.br/llms.txt) · [sitemap.xml](https://atlasmercados.com.br/sitemap.xml)

> O Atlas Mercados pode ser lido por agentes de IA sem chave nem cadastro: páginas HTML com frase-resposta e versão Markdown (.md), 27 endpoints JSON/CSV estáticos descritos em /openapi.json e arquivos Parquet e CSV que o DuckDB consulta direto pela URL, sob CC BY 4.0.

EN Atlas Mercados can be read by AI agents with no key or sign-up: HTML pages with an answer sentence and a Markdown version (.md), 27 static JSON/CSV endpoints described in /openapi.json, and Parquet and CSV files that DuckDB queries straight from the URL, under CC BY 4.0.

## Como ler — PT

- Páginas: HTML renderizado no servidor, com uma frase-resposta no topo (em português e, nos indicadores, companhias e conjuntos, também em inglês) e dados estruturados schema.org.

- Markdown: acrescente .md a qualquer caminho ([/indicador/selic.md](https://atlasmercados.com.br/indicador/selic.md); a inicial é /index.md).

- JSON: os 27 endpoints abaixo, descritos em [/openapi.json](https://atlasmercados.com.br/openapi.json) com os valores válidos de cada parâmetro.

- Arquivos inteiros: Parquet e CSV em [/dados](https://atlasmercados.com.br/dados); o DuckDB lê direto pela URL.

## How to read — EN

- Pages: server-rendered HTML with an answer sentence at the top (Portuguese, plus English on indicator, company and dataset pages) and schema.org structured data.

- Markdown: append .md to any path ([/indicador/selic.md](https://atlasmercados.com.br/indicador/selic.md); home is /index.md).

- JSON: the 27 endpoints below, described in [/openapi.json](https://atlasmercados.com.br/openapi.json) with the valid values of every parameter.

- Bulk files: Parquet and CSV under [/dados](https://atlasmercados.com.br/dados); DuckDB reads them from the URL.

## Endpoints — GET · sem querystring · CORS aberto em /api e /dados

| Caminho / path | O que traz | What it returns | Exemplo |
|---|---|---|---|
| /indicador/{slug}.json slug: 99 valores | Indicador: último valor, frase-resposta em PT e EN, fonte, identificador da série e histórico. | Indicator: latest value, answer sentence in Portuguese and English, source, series id and history. | /indicador/selic.json |
| /indicador/{slug}.csv slug: 99 valores | Série histórica completa do indicador. | Full historical series of the indicator. | /indicador/ipca-12-meses.csv |
| /api/busca.json | Lista de todas as companhias (ticker, nome, setor) para achar a página /empresa/{ticker}. | All companies (ticker, name, sector), to find the /empresa/{ticker} page. | /api/busca.json |
| /companhias/setor/{slug}.json slug: 29 valores | Companhias de um setor da CVM, por receita, com valor de mercado. | Listed companies in a CVM sector, ranked by revenue, with market capitalization. | /companhias/setor/bancos.json |
| /rankings/{metrica}.json metrica: 10 valores | Ranking das companhias negociadas na B3 por uma métrica (top 100), com valor de mercado, receita, lucro, ROE, P/L e DY. | Ranking of B3-traded companies by one metric (top 100), with market cap, revenue, net income, ROE, P/E and dividend yield. | /rankings/valor-de-mercado.json |
| /api/mercados/nowcast.json | Vendas do varejo por UF estimadas até o último mês da PMC (nível da PAC 2024 × índice nominal da PMC). | Retail sales by state estimated to the latest PMC month (PAC 2024 level × PMC nominal index). | /api/mercados/nowcast.json |
| /atualizacoes.json | O que mudou desde a publicação anterior: indicadores com dado novo, conjuntos com período novo, páginas novas. | What changed since the previous release: indicators with new data, datasets with a new period, new pages. | /atualizacoes.json |
| /pib.json | PIB do Brasil de 2024 em árvore (231 nós, do grande setor ao grupo da CNAE) com as maiores empresas. | Brazil's 2024 GDP as a tree (231 nodes, from broad sector to CNAE group) with the largest companies. | /pib.json |
| /pib/{no}.json no: 230 valores | Um nó do PIB: valor adicionado, % do PIB, filhos, empresas (medido ou estimado, com a fonte), a mesma atividade em 7 países da OCDE e o cadastro CNPJ. | One GDP node: value added, % of GDP, children, companies (measured or estimated, with source), the same activity in 7 OECD countries, and the CNPJ registry. | /pib/06.json |
| /economia.json | PIB trimestral e panorama dos setores (IBGE). | Quarterly GDP and overview of the sectors (IBGE). | /economia.json |
| /economia/{setor}.json setor: 4 valores | Um setor (serviços, indústria, construção, agropecuária): segmentos, UFs e frase-resposta. | One sector (services, industry, construction, agriculture): segments, states and answer sentence. | /economia/industria.json |
| /api/economia/{setor}/uf.json setor: 4 valores | Valores do setor por UF. | Sector values by state. | /api/economia/servicos/uf.json |
| /economia/servicos/{segmento}.json segmento: 43 valores | Segmento dos serviços (PAS). | Services segment (PAS survey). | /economia/servicos/2.1.json |
| /economia/industria/{divisao}.json divisao: 29 valores | Divisão CNAE da indústria (PIA). | Industry CNAE division (PIA survey). | /economia/industria/10.json |
| /economia/agropecuaria/{produto}.json produto: 88 valores | Produto agropecuário: produção, área, valor e ranking das UFs (PAM/PPM). | Agricultural product: production, area, value and state ranking (PAM/PPM). | /economia/agropecuaria/soja-em-grao.json |
| /comercio-exterior.json | Exportações e importações do Brasil (Comex Stat/MDIC). | Brazil's exports and imports (Comex Stat/MDIC). | /comercio-exterior.json |
| /comercio-exterior/produto/{sh4}.json sh4: 116 valores | Um produto (posição SH4): exportação e importação por UF e país. | One product (HS4 heading): exports and imports by state and country. | /comercio-exterior/produto/2709.json |
| /energia.json | Geração por fonte e UF, distribuidoras, grupos listados (ANEEL) e petróleo e gás (ANP). | Power generation by source and state, distributors, listed groups (ANEEL), oil and gas (ANP). | /energia.json |
| /trabalho.json | Mercado de trabalho por UF (PNAD Contínua). | Labor market by state (PNAD Contínua). | /trabalho.json |
| /calendario.json | Próximas divulgações do IBGE. | Upcoming IBGE releases. | /calendario.json |
| /municipios/uf/{uf}.json uf: 27 valores | Todos os municípios de uma UF: população, PIB, empresas e emprego. | All municipalities of a state: population, GDP, firms and employment. | /municipios/uf/SP.json |
| /api/mercados/pac/{categoria}.json categoria: 69 valores | Segmento do comércio (PAC) por UF e ano, formato tidy. | Trade segment (PAC survey) by state and year, tidy format. | /api/mercados/pac/47.7.json |
| /api/mercados/fontes.json | Catálogo de proveniência: tabela, variável, período e data de coleta. | Provenance catalog: table, variable, period and collection date. | /api/mercados/fontes.json |
| /api/macro/paises/{indicador}.json indicador: 20 valores | Indicador do Banco Mundial para todos os países. | World Bank indicator for every country. | /api/macro/paises/pib.json |
| /api/macro/uf.json | PIB por UF (Contas Regionais do IBGE). | GDP by state (IBGE Regional Accounts). | /api/macro/uf.json |
| /dados/{conjunto}.parquet conjunto: 28 valores | Arquivo inteiro do conjunto (Parquet; o DuckDB lê direto pela URL). | Whole dataset file (Parquet; DuckDB reads it straight from the URL). | /dados/macro_bcb.parquet |
| /dados/{conjunto}.csv conjunto: 28 valores | Mesmo conjunto em CSV (acima de 20 MiB, redireciona para .csv.gz). | Same dataset as CSV (above 20 MiB it redirects to .csv.gz). | /dados/focus_expectativas.csv |

## Consulta direta com DuckDB — SQL sobre o Parquet publicado

INSTALL httpfs; LOAD httpfs; SELECT data, valor FROM 'https://atlasmercados.com.br/dados/macro_bcb.parquet' WHERE serie = 'selic' ORDER BY data DESC LIMIT 5;

As colunas de cada arquivo estão na página do conjunto ([/dados/macro_bcb](https://atlasmercados.com.br/dados/macro_bcb)). Column names are listed on each dataset page.

## Como citar — How to cite

- Cite a página, a fonte oficial que ela nomeia e a data de acesso. Cite the page, the official source it names and the access date.

- Cada número traz tabela, série ou documento de origem (SIDRA, SGS, DFP). Every number names its source table, series or filing.

- Compilação sob [CC BY 4.0](https://atlasmercados.com.br/licenca); robôs de busca, resposta e treino são bem-vindos. Search, answer and training crawlers are welcome.

Em preparação / coming soon: servidor MCP atlas-mercados-mcp (busca de indicadores, companhias e SQL sobre os arquivos) e o conjunto completo no Hugging Face. Correções e pedidos: [contato@atlasmercados.com.br](mailto:contato@atlasmercados.com.br).
