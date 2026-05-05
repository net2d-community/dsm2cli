# dsm2cli

**Artefato associado ao artigo:**  
**dsm2cli: Tradução de Intenções Estruturadas (DSM) para CLI Multivendor com Validação Semântica Estrita e Telemetria**

Este artefato disponibiliza a ferramenta `dsm2cli`, projetada para traduzir intenções estruturadas de rede em CLI específica de fabricante com apoio de LLMs, realizar validação semântica estrita por juízes independentes e produzir artefatos observáveis de rastreabilidade e telemetria. O repositório inclui a Web API, a interface web, exemplos de requisições, scripts auxiliares e um diretório complementar para reprodução dos experimentos reportados no artigo.

### Resumo do artigo:

A configuração de redes em ambientes multivendor continua sendo desafiadora devido a inconsistências semânticas e à ausência de uma tradução verificável entre intenção e CLI. As abordagens existentes baseadas em LLM tratam a geração como uma caixa-preta, sem oferecer validação, observabilidade e reprodutibilidade.
Apresentamos o dsm2cli, um pipeline modular e verificável que separa a tradução da verificação semântica, produzindo artefatos rastreáveis e telemetria sob um contrato unificado.
Em seis cenários multivendor, quatro configurações de pipeline e 72 execuções, os resultados mostram que o dsm2cli permite comparação controlada, expõe falhas semânticas ocultas e revela trade-offs entre robustez, custo e latência.


# Estrutura do README.md

Este README está organizado da seguinte forma:

- **Selos Considerados:** informa quais selos estão sendo pleiteados.
- **Informações básicas:** apresenta o repositório, a organização do artefato e o ambiente de execução.
- **Dependências:** descreve software, versões, credenciais e recursos externos necessários.
- **Preocupações com segurança:** apresenta cuidados de segurança e o uso de credenciais temporárias.
- **Instalação:** explica como obter e preparar o artefato.
- **Teste mínimo:** apresenta um passo a passo curto para observar funcionalidades reais da ferramenta.
- **Experimentos:** descreve como reproduzir as principais reivindicações do artigo.
- **LICENSE:** informa a licença do artefato.

# Selos Considerados

Os selos considerados para avaliação deste artefato são:

- **Disponível**
- **Funcional**
- **Sustentável**
- **Reprodutível**

# Informações básicas

## Repositório oficial

- **Repositório oficial:** `https://github.com/net2d-community/dsm2cli`
- **README complementar dos experimentos:** `experiments/sbrc2026_sf/README.md`

## Objetivo do artefato

O `dsm2cli` recebe uma requisição estruturada contendo:

- o dispositivo-alvo;
- a intenção estruturada de rede (DSM);
- um modelo tradutor;
- um ou mais modelos juízes.

A partir disso, a ferramenta produz:

- a CLI gerada;
- os votos individuais dos juízes;
- um veredito agregado;
- evidências de rastreabilidade entre DSM e CLI;
- telemetria de execução, como latência e uso de tokens.

A ferramenta pode ser utilizada por diferentes interfaces preservando o mesmo contrato lógico de entrada e saída:

- **Web API**
- **Interface Web**
- **Execução local via Python**
- **Modo offline/stub para inspeção do contrato**

## Estrutura principal do repositório

```text
.
├── apps/
│   ├── api/                    # Web API (FastAPI)
│   └── ui/                     # Interface web
├── docs/                       # Documentação complementar
├── dsm2cli/                    # Núcleo da ferramenta
├── examples/
│   ├── dsms/                   # DSMs de exemplo
│   ├── payloads/               # Exemplos auxiliares de payload
│   ├── requests/               # Execution Requests completos
│   └── vendors/                # Perfis de dispositivos/fabricantes
├── experiments/
│   └── sbrc2026_sf/            # Reprodução do experimento do artigo
├── scripts/                    # Scripts auxiliares e exemplos
├── tests/                      # Testes automatizados
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── LICENSE
└── README.md
```

## Ambiente de execução

As validações realizadas até o momento utilizaram o seguinte ambiente:

- **Sistema operacional:** Ubuntu 24.04.4 LTS
- **Kernel / arquitetura:** Linux 6.17.0-19-generic x86_64
- **Python:** 3.12.3
- **pip:** 24.0
- **Docker Engine:** 29.3.0
- **Docker Compose:** v5.1.0
- **CPU:** AMD Ryzen 3 PRO 5350GE with Radeon Graphics
- **Memória total da máquina:** 15 GiB

## Requisitos de hardware recomendados

Como os modelos são consumidos remotamente, o consumo local concentra-se na API, interface Web, validação e logs. Para demonstração e reprodução básica, recomenda-se:

- **2 vCPUs**
- **4 GB de RAM**
- **1 GB de espaço livre em disco**
- conexão estável com a internet

Nas medições realizadas no ambiente testado, o container da API utilizou aproximadamente **38.42 MiB** em standby e **43.18 MiB** em operação. A interface web utilizou aproximadamente **7.33 MiB**. Em execução local via Python, um exemplo com LLM atingiu pico de **43056 kB** de memória residente.

# Dependências

## Dependências de software

Para executar a ferramenta, você precisará de:

- Python **3.12** ou superior
- Docker e Docker Compose
- acesso à internet para comunicação com provedores LLM
- ao menos uma chave de API válida para um provider suportado

## Providers suportados no fluxo atual

O artefato foi preparado para uso com provedores compatíveis com o fluxo implementado no repositório, incluindo:

- OpenAI
- DeepSeek
- Gemini
- xAI

## Configuração de ambiente

Crie um arquivo `.env` na raiz do projeto com as credenciais dos providers desejados.

Exemplo:

```bash
# OpenAI
OPENAI_API_KEY=**************
OPENAI_BASE_URL=https://api.openai.com/v1

# DeepSeek
DEEPSEEK_API_KEY=**************
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# Gemini (OpenAI-compatible)
GEMINI_API_KEY=**************
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/

# xAI / Grok (OpenAI-compatible)
XAI_API_KEY=**************
XAI_BASE_URL=https://api.x.ai/v1
```

Parâmetros opcionais:

```bash
DSM2CLI_LLM_TIMEOUT_S=120
DSM2CLI_DEBUG=1
DSM2CLI_DISABLE_LOGS=0
DSM2CLI_LOG_DIR=logs
DSM2CLI_CORS_ORIGINS=http://127.0.0.1:8080,http://localhost:8080
```

## Recursos externos e credenciais para revisão

A execução real da ferramenta depende de provedores externos de LLM. Para a avaliação do CTA, os autores poderão disponibilizar **credenciais temporárias** para os revisores. O procedimento de acesso, validade, limites de uso e eventuais restrições serão descritos no **apêndice submetido ao CTA**.

# Preocupações com segurança

Este artefato utiliza chaves de API e pode enviar prompts e respostas a provedores externos de LLM. Portanto:

- **não versione** o arquivo `.env`;
- utilize apenas credenciais válidas e controladas;
- revise o conteúdo dos logs antes de compartilhá-los publicamente;
- considere custos, limites e políticas de uso do provider escolhido.

A ferramenta foi desenhada para apoiar tradução, verificação e análise observável de saídas, não para substituir validação operacional em ambiente de produção.

## Riscos para os revisores

Os riscos de execução são baixos e concentram-se em:

- uso de credenciais temporárias de acesso a APIs externas;
- consumo de cota e custo associado ao provider utilizado;
- exposição indevida de logs, caso o avaliador inclua dados sensíveis em requisições próprias.

Para mitigar esses riscos:

- os revisores devem utilizar apenas os requests de exemplo fornecidos no repositório;
- credenciais temporárias devem ser mantidas apenas localmente;
- o processo de acesso às credenciais temporárias será descrito no apêndice;
- recomenda-se revisar o conteúdo do diretório de logs antes de qualquer compartilhamento.

# Instalação

## 1. Clonar o repositório

```bash
git clone https://github.com/net2d-community/dsm2cli.git
cd dsm2cli
```

## 2. Criar o arquivo `.env`

Crie o arquivo `.env` na raiz do projeto e preencha ao menos um provider com chave válida, conforme o exemplo apresentado na seção **Dependências**.

## 3. Subir a aplicação com Docker Compose

Esta é a forma recomendada de instalar e executar o artefato, pois sobe a **Web API** e a **Interface Web** com o menor esforço possível.

```bash
docker compose up --build
```

Após a inicialização, os seguintes serviços devem estar disponíveis:

- **UI:** `http://127.0.0.1:8080`
- **API:** `http://127.0.0.1:8000`
- **Swagger / OpenAPI:** `http://127.0.0.1:8000/docs`
- **Healthcheck:** `http://127.0.0.1:8000/healthz`

## 4. Instalação local opcional via Python

Além da execução containerizada, o projeto também pode ser executado localmente em ambiente Python:

```bash
python3 -m venv env_dsm2cli
source env_dsm2cli/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

Para validar a instalação local:

```bash
pytest -q
```

Ao final desta seção, a aplicação já deve estar pronta para execução.

# Teste mínimo

Esta seção apresenta um teste mínimo de execução real da ferramenta, utilizando a Web API e um `Execution Request` já incluído no repositório.

## Passo 1. Verificar se a API está no ar

```bash
curl -sS http://127.0.0.1:8000/healthz
```

Resultado esperado:

- uma resposta simples indicando que a API está operacional.

## Passo 2. Executar uma tradução real via API

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/cisco_uc1_baseline.json | jq
```

> `jq` é opcional e é usado apenas para formatar a saída JSON.

## Resultado esperado

Uma resposta típica contém, entre outros campos:

- `translation.status`
- `translation.cli`
- `votes`
- `summary`
- `timing_ms`
- `tokens_usage`
- `errors`

Esse teste mínimo permite ao revisor observar, em uma execução real:

- recepção de um request estruturado;
- tradução para CLI;
- votação por juízes independentes;
- produção de telemetria e artefatos de resposta.

## Teste offline opcional

O repositório também inclui um modo stub, útil para inspeção local do contrato sem chamadas reais a provedores LLM:

```bash
python -m scripts.run_stub_example examples/requests/cisco_uc1_baseline.json
```

Esse modo é opcional e serve como apoio à depuração e à inspeção do formato de entrada e saída.

# Experimentos

Esta seção descreve como reproduzir as principais reivindicações do artigo por meio do artefato.

## Reivindicação #1 — A ferramenta executa traduções reais com validação semântica estrita via Web API

### Objetivo

Demonstrar que o `dsm2cli` consegue:

- receber uma intenção estruturada em formato JSON;
- produzir CLI específica de fabricante com apoio de LLM;
- submeter a saída a juízes independentes;
- retornar veredito agregado, rastreabilidade e telemetria.

### Arquivos utilizados

- `examples/requests/cisco_uc1_baseline.json`
- `examples/requests/huawei_uc2_baseline.json`
- `examples/requests/juniper_uc3_baseline.json`

### Comandos

Exemplo 1:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/cisco_uc1_baseline.json | jq
```

Exemplo 2:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/huawei_uc2_baseline.json | jq
```

Exemplo 3:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/juniper_uc3_baseline.json | jq
```

### Tempo esperado

O tempo pode variar conforme provider, modelo, latência de rede e eventuais limites de uso. Em geral, espera-se uma execução de **dezenas de segundos a poucos minutos** por request.

### Recursos esperados

- conexão estável com a internet;
- acesso a pelo menos um provider configurado;
- consumo local baixo de CPU e RAM, pois os modelos são remotos.

### Resultado esperado

O revisor deve observar:

- uma resposta JSON válida;
- um bloco de CLI gerada;
- votos individuais dos juízes;
- um resumo agregado;
- métricas de execução.

## Reivindicação #2 — O artefato permite reproduzir a matriz experimental principal do artigo

### Objetivo

Demonstrar que o repositório permite reproduzir a rodada experimental principal descrita no artigo, usando a API como caminho de execução.

### Diretório complementar dos experimentos

- `experiments/sbrc2026_sf/README.md`

### Estrutura resumida da matriz padrão

A configuração padrão utiliza:

- **4 perfis de pipeline**
- **6 cenários**
- **3 repetições por combinação**

Total:

- **72 execuções**

Como cada execução usa:

- **1 tradutor**
- **3 juízes**

a rodada padrão aciona:

- **288 chamadas de modelo**

### Passo 1. Subir a API

Na raiz do projeto:

```bash
docker compose up --build
```

### Passo 2. Verificar a API

```bash
curl -sS http://127.0.0.1:8000/healthz
```

### Passo 3. Executar a matriz

```bash
python3 experiments/sbrc2026_sf/scripts/run_matrix_api.py \
  --manifest experiments/sbrc2026_sf/manifests/matrix.json \
  --sleep-between 5 \
  --max-attempts 3 \
  --retry-backoff 15
```

### Passo 4. Consolidar os resultados

```bash
python3 experiments/sbrc2026_sf/scripts/summarize_dsm2cli_experiment.py \
  --raw-dir experiments/sbrc2026_sf/outputs/raw \
  --out-dir experiments/sbrc2026_sf/outputs/aggregated
```

### Arquivos de saída esperados

Após a consolidação, são gerados arquivos como:

- `run_summary.csv`
- `functional_results.csv`
- `functional_results.tex`
- `telemetry_results.csv`
- `telemetry_results.tex`
- `summarize_info.txt`

por padrão em:

- `experiments/sbrc2026_sf/outputs/aggregated/`

### Tempo esperado

A rodada padrão pode demandar **tempo significativamente maior** que o teste mínimo, pois envolve múltiplas execuções, múltiplos providers e possíveis limites de uso. Para avaliação rápida, os revisores podem reduzir o número de repetições no manifesto antes de rodar a matriz completa.

### Recursos esperados

- acesso à internet;
- credenciais válidas para os providers usados nos perfis;
- espaço em disco para armazenamento de logs e resultados;
- disponibilidade de cota suficiente para múltiplas chamadas de modelo.

### Resultado esperado

O revisor deve conseguir:

- executar a matriz experimental;
- gerar artefatos brutos em `outputs/raw/`;
- consolidar os resultados em `outputs/aggregated/`;
- reproduzir tabelas e resumos alinhados às reivindicações experimentais do artigo.

## Encerramento dos serviços

Ao final das execuções, os containers podem ser encerrados com:

```bash
docker compose down
```

# Documentação interna para desenvolvedores e revisores

Além das instruções de execução do artefato, o repositório inclui documentação
interna para facilitar manutenção, inspeção e reutilização por outros
pesquisadores:

- `scripts/README.md`: descreve os scripts auxiliares, suas entradas, saídas e
  exemplos típicos de uso.
- `tests/README.md`: descreve a suíte de testes automatizados, seu escopo e o
  comando de execução.
- Os módulos principais em `dsm2cli/` incluem docstrings que documentam as
  responsabilidades centrais do pipeline, incluindo tradução, avaliação semântica
  independente, agregação, contabilização de tokens, telemetria e integração com
  providers OpenAI-compatible.

O artefato é projetado como um pipeline observável de tradução e avaliação
semântica. A etapa de avaliação semântica apoia inspeção estruturada e comparação
entre execuções, mas não constitui verificação formal nem validação de produção.

# LICENSE

Este projeto está licenciado sob a **Apache License 2.0**. Consulte o arquivo `LICENSE` para mais detalhes.
