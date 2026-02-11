# dsm2cli — Overview

## 1. Visão Geral

O projeto **dsm2cli** implementa um serviço Web API responsável por:

1. Traduzir um **Desired State Model (DSM)** em uma configuração CLI específica de vendor/plataforma.
2. Avaliar semanticamente a CLI gerada com base em um protocolo declarativo estrito.
3. Agregar os votos de múltiplos avaliadores (LLMs) e produzir métricas derivadas diretamente dos votos.

O sistema não executa configurações em dispositivos reais ou em ambientes de emulação.  
Seu foco é exclusivamente **validação semântica declarativa**.

---

## 2. Objetivo Arquitetural

O dsm2cli é um núcleo independente, projetado para:

- Integrar-se futuramente à camada de tradução do Net2D.
- Servir como coletor contínuo de dataset validado por consenso.
- Permitir comparação entre modelos tradutores.
- Separar claramente tradução, validação semântica e execução operacional.

---

## 3. Princípios Fundamentais

1. O DSM é a especificação normativa completa.
2. Todo campo presente no DSM é obrigatório.
3. Nenhuma suposição sobre defaults ou estado prévio é permitida.
4. A ordem dos comandos na CLI não é parte da semântica.
5. A execução da CLI não faz parte do escopo deste serviço.

---

## 4. Arquitetura Conceitual

O sistema é composto por três componentes principais:

### 4.1 Translator

Responsável por:

- Converter DSM → CLI específica de vendor.
- Expressar explicitamente todos os campos do DSM.
- Gerar somente estrutura mínima necessária.
- Falhar explicitamente se não puder produzir CLI válida e completa.

Contrato formal: `contract-translator-v1.md`

---

### 4.2 Judge

Responsável por:

- Avaliar semanticamente a CLI em relação ao DSM.
- Classificar requisitos como:
  - omission
  - divergence
  - structural
- Determinar verdict: correct | incorrect

Contrato formal: `contract-judge-v1.md`

---

### 4.3 Aggregator

Responsável por:

- Coletar votos de múltiplos juízes.
- Calcular:
  - número de votos corretos
  - número de votos incorretos
  - percentual de cada tipo de erro entre votos incorretos
- Produzir resumo objetivo derivado exclusivamente dos votos.

O Aggregator não introduz métricas externas (ex.: entropia, heurísticas).

---

## 5. Fluxo de Execução

1. Cliente envia:
   - DSM
   - Metadados do dispositivo
   - Modelo tradutor
   - Modelos juízes

2. Translator gera CLI.
   - Se falhar → retorna unsupported.

3. Cada Judge avalia CLI independentemente.

4. Aggregator consolida votos.

5. API retorna:
   - CLI gerada
   - votos individuais
   - resumo agregado

---

## 6. Separação de Responsabilidades

| Componente | Responsabilidade |
|------------|------------------|
| Translator | Expressar intenção declarativa |
| Judge | Validar aderência semântica |
| Aggregator | Consolidar votos |
| Net2D Connectors | Executar CLI no dispositivo |

dsm2cli não:

- Abre sessão SSH
- Executa comandos
- Aplica configuração
- Salva configuração

Essas responsabilidades pertencem à camada de conectores do Net2D.

---

## 7. Escopo Atual (v1)

- UC1: Porta L2 access
- UC2: Porta L2 trunk
- UC3: Interface L3 (SVI)

Suporte multivendor:
- Cisco
- Huawei
- Juniper

---

## 8. Evolução Futura

Possíveis extensões:

- Integração com pipeline Net2D
- Registro persistente de dataset
- Métricas comparativas entre modelos
- Suporte a novos casos de uso
- Suporte a novos vendors

---

## 9. Filosofia do Projeto

O dsm2cli implementa uma abordagem de:

- Tradução baseada em modelo declarativo
- Avaliação semântica independente de execução
- Consenso como mecanismo de validação

Ele materializa o método descrito no artigo:

"Uma Metodologia Baseada em Consenso para Avaliação Semântica de Traduções de Intenções de Rede em Configurações CLI"

---

Fim do documento.
