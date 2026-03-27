# dsm2cli

Ferramenta modular para traduzir intenções estruturadas de rede em CLI específica de fabricante com apoio de LLMs, validação semântica estrita por juízes independentes, rastreabilidade e telemetria.

## Visão geral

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

O projeto pode ser utilizado por diferentes interfaces preservando o mesmo contrato lógico de entrada e saída:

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

## Repositório, documentação e licença

- **Repositório oficial:** `https://github.com/net2d-community/dsm2cli`
- **Documentação complementar do experimento do artigo:** `experiments/sbrc2026_sf/README.md`
- **Licença:** Apache License 2.0

> Este README concentra a instalação e o uso da ferramenta. A reprodução experimental do artigo está documentada separadamente em `experiments/sbrc2026_sf/README.md`.

## Requisitos

Para executar a ferramenta, você precisará de:

- Python **3.12** ou superior
- Docker e Docker Compose
- acesso à internet para comunicação com provedores LLM
- ao menos uma chave de API válida para um provider suportado

### Ambiente testado

As validações realizadas até o momento utilizaram o seguinte ambiente:

- **Sistema operacional:** Ubuntu 24.04.4 LTS
- **Kernel / arquitetura:** Linux 6.17.0-19-generic x86_64
- **Python:** 3.12.3
- **pip:** 24.0
- **Docker Engine:** 29.3.0
- **Docker Compose:** v5.1.0
- **CPU:** AMD Ryzen 3 PRO 5350GE with Radeon Graphics
- **Memória total da máquina:** 15 GiB

### Configuração recomendada para demonstração e reprodução básica

Como os modelos são consumidos remotamente, o consumo local concentra-se na API, interface Web, validação e logs. Para demonstração e uso inicial, recomenda-se:

- **2 vCPUs**
- **4 GB de RAM**
- **1 GB de espaço livre em disco**
- conexão estável com a internet

Nas medições realizadas no ambiente testado, o container da API utilizou aproximadamente **38.42 MiB** em standby e **43.18 MiB** em operação. A interface web utilizou aproximadamente **7.33 MiB**. Em execução local via Python, um exemplo com LLM atingiu pico de **43056 kB** de memória residente.

## Configuração do ambiente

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

> Este repositório não fornece chaves de API. Para executar traduções reais com LLM, é necessário configurar chaves válidas no arquivo `.env`.

## Início rápido com Docker Compose

Esta é a forma recomendada de executar o `dsm2cli`, pois sobe a **Web API** e a **Interface Web** com o menor esforço possível.

### 1. Clonar o repositório

```bash
git clone https://github.com/net2d-community/dsm2cli.git
cd dsm2cli
```

### 2. Criar o arquivo `.env`

Use o modelo descrito na seção anterior e preencha ao menos um provider com chave válida.

### 3. Subir os serviços

```bash
docker compose up --build
```

Após a inicialização:

- **UI:** `http://127.0.0.1:8080`
- **API:** `http://127.0.0.1:8000`
- **Swagger / OpenAPI:** `http://127.0.0.1:8000/docs`
- **Healthcheck:** `http://127.0.0.1:8000/healthz`

## Primeiro teste via Web API

Com os serviços em execução, você pode testar a ferramenta enviando um `Execution Request` completo para a API.

Exemplo com `curl`:

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/cisco_uc1_baseline.json | jq
```

Esse comando utiliza um exemplo de entrada já disponível no repositório e executa uma tradução real com os modelos configurados no request.

### Outros exemplos de requests

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/huawei_uc2_baseline.json | jq
```

```bash
curl -sS -X POST "http://127.0.0.1:8000/v1/translate" \
  -H "Content-Type: application/json" \
  --data @examples/requests/juniper_uc3_baseline.json | jq
```

### O que esperar como resposta

Uma resposta típica contém, entre outros campos:

- `translation.status`
- `translation.cli`
- `votes`
- `summary`
- `timing_ms`
- `tokens_usage`
- `errors`

Assim, a ferramenta não apenas gera CLI, mas também retorna elementos úteis para inspeção, auditoria e comparação entre execuções.

## Uso pela interface web

A interface web oferece uma forma mais guiada de montar e executar pipelines de tradução e avaliação.

**[Inserir aqui um screenshot da tela principal da UI]**

Fluxo básico de uso:

1. **selecionar ou carregar um request** de entrada;
2. **montar o pipeline** com tradutor e juízes;
3. **executar e inspecionar o resultado** retornado pela ferramenta.

A UI é especialmente útil para demonstração da ferramenta, exploração interativa dos cenários e inspeção dos artefatos produzidos.

> Caso desejado, um guia visual mais detalhado pode ser disponibilizado em documentação complementar, para manter este README objetivo.

## Execução local via Python

Além da execução containerizada, o projeto também pode ser executado localmente em ambiente Python.

### Instalação local

```bash
python3 -m venv env_dsm2cli
source env_dsm2cli/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

### Validando a instalação

```bash
pytest -q
```

### Exemplo de execução real com LLM

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json
```

Outros exemplos:

```bash
python -m scripts.run_llm_example examples/requests/huawei_uc2_baseline.json
python -m scripts.run_llm_example examples/requests/juniper_uc3_baseline.json
```

Essa forma de execução é útil para desenvolvimento, depuração e integração com rotinas locais.

## Exemplo offline para inspeção do contrato

O repositório também inclui um modo stub, útil para inspeção do fluxo sem chamadas reais a provedores LLM.

```bash
python -m scripts.run_stub_example examples/requests/cisco_uc1_baseline.json
```

Esse modo pode ser útil para:

- depuração local;
- inspeção do formato de entrada e saída;
- validação rápida do contrato da ferramenta;
- demonstrações sem dependência de serviços externos.

> O modo stub não substitui a tradução real com LLM e, por isso, não é apresentado neste README como caminho principal de execução.

## Logs e artefatos

Por padrão, logs ficam habilitados.

Estrutura típica:

```text
logs/
  runs/
    <RUN_ID>/
      meta.json
      request.json
      response.json
      summary.json
      timing.json
  batches/
    <BATCH_ID>/
      batch_summary.json
      batch_summary.csv
      manifest.json
```

### Desativar logs

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json --no-logs
```

### Alterar diretório de logs

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json \
  --log-dir my_custom_logs
```

## Reprodução do experimento do artigo

Este repositório inclui documentação complementar dedicada à reprodução experimental utilizada no artigo submetido ao Salão de Ferramentas do SBRC 2026:

- `experiments/sbrc2026_sf/README.md`

Esse material reúne:

- os cenários experimentais;
- os casos de uso avaliados;
- os passos para reproduzir as execuções;
- os artefatos associados à análise apresentada no artigo.

Recomenda-se usar o **README principal** para instalação e uso da ferramenta, e o README em `experiments/sbrc2026_sf/` para a reprodução do experimento científico.

## Segurança e observações operacionais

Este projeto utiliza chaves de API e pode enviar prompts e respostas a provedores externos de LLM. Portanto:

- não versione seu arquivo `.env`;
- utilize apenas chaves de API válidas e controladas;
- revise o conteúdo dos logs antes de compartilhá-los publicamente;
- considere custos, limites e políticas de uso do provider escolhido.

A ferramenta foi desenhada para apoiar tradução, verificação e análise observável de saídas, não para substituir validação operacional em ambiente de produção.

## Limitações atuais

Na forma atual do repositório:

- os exemplos públicos concentram-se em cenários representativos e controlados;
- o comportamento depende dos providers e modelos configurados;
- latência, custo e qualidade podem variar de acordo com o serviço remoto utilizado;
- a reprodução do artigo depende de configuração adequada do ambiente e das credenciais.

## Licença

Este projeto está licenciado sob a **Apache License 2.0**. Consulte o arquivo `LICENSE` para mais detalhes.