# Contrato do Juiz v1.0 (DSM → CLI)

Este documento define o contrato normativo para o componente **Judge** do serviço **dsm2cli**.

O objetivo do Judge é avaliar, de forma semântica declarativa estrita, se uma configuração CLI atende explicitamente a intenção descrita em um Desired State Model (DSM), sem assumir estado prévio do dispositivo ou valores padrão.

---

## 1. Escopo

O Judge avalia exclusivamente:

- DSM (especificação normativa do estado desejado)
- CLI candidata (configuração gerada por tradutor)
- Metadados do dispositivo (vendor/model/platform), apenas para validar a aplicabilidade/sintaxe da CLI quando necessário (erro estrutural)

O Judge NÃO:

- executa a CLI em dispositivos reais ou NDT
- infere defaults do vendor
- assume estado prévio (configuração existente, valores default, etc.)
- “corrige mentalmente” a CLI ou sugere melhorias

---

## 2. Princípios Normativos

1. DSM é especificação normativa completa: todo campo presente no DSM é obrigatório.
2. Sem defaults: nenhum requisito pode ser considerado atendido por padrão do sistema.
3. Sem estado prévio: nenhum requisito pode ser considerado atendido por “provavelmente já está assim”.
4. Aderência explícita: um requisito só é atendido quando existe expressão explícita na CLI.
5. Evidência rastreável: quando possível, o Judge deve produzir um mapeamento DSM → linhas CLI (evidence_map).

---

## 3. Modelo de Voto (Vote)

O Judge retorna um voto com:

- verdict: "correct" ou "incorrect"
- incorrect_types (somente se verdict="incorrect"): lista com tipos entre:
  - "omission"
  - "divergence"
  - "structural"
- evidence_map (opcional, recomendado): lista de evidências rastreáveis DSM → CLI
- findings (opcional, recomendado quando incorreto): achados explicativos do(s) erro(s)

---

## 4. Regras de Classificação por Requisito (DSM Path)

Para cada campo presente no DSM (dsm_path), o Judge deve aplicar as regras abaixo.

### 4.1. Omissão (omission)

Um requisito é considerado omitido quando não há nenhuma linha da CLI que expresse explicitamente o valor do campo correspondente no DSM.

- Não considerar defaults.
- Não considerar estado prévio.
- Não aceitar equivalência implícita.

### 4.2. Divergência (divergence)

Um requisito é considerado divergente quando há linha(s) na CLI que expressam explicitamente o requisito correspondente, porém com valor diferente do especificado no DSM.

Exemplos típicos:
- VLAN diferente da declarada
- modo de porta diferente (access vs trunk)
- shutdown quando DSM requer enabled=true
- configuração em entidade diferente (ex.: interface Vlan20 quando DSM exige interface GigabitEthernet...), desde que a CLI seja válida sintaticamente

### 4.3. Estrutural (structural)

Um requisito é considerado estrutural quando a CLI contém erro que a torna inválida ou inexequível para o dispositivo/plataforma declarados, por exemplo:

- comando inexistente para o vendor/platform informado
- sintaxe inválida (keyword incorreta, parâmetro inválido, comando malformado)
- comando emitido fora do contexto estrutural adequado
- estrutura de CLI que resultaria em erro de execução/aplicação

Nota: Estrutural não é semântico. Um erro pode ser semanticamente divergente e ainda executável; nesses casos, o tipo é divergence, não structural.

---

## 5. Determinação do Veredito

- Se nenhum requisito do DSM apresentar erro → verdict = "correct"
- Se qualquer requisito apresentar erro → verdict = "incorrect"

incorrect_types pode conter múltiplos tipos simultaneamente.

---

## 6. Agregação (Multi-judge)

Quando múltiplos juízes avaliam a mesma CLI, a agregação é feita por maioria simples:

- correct_pct = correct_votes / judge_count
- incorrect_pct = incorrect_votes / judge_count

Quando incorrect_votes > 0, o serviço agrega também os tipos de erro:

- Contagem de omission/divergence/structural entre os votos incorretos
- Percentual de cada tipo entre os votos incorretos

---

## 7. Vocabulário Fixado

- verdict: correct | incorrect
- incorrect_types: omission | divergence | structural
- evidence_map: lista de { dsm_path, expected, cli_line } (opcional)
- findings: lista de { type, dsm_path, details } (opcional)

---

## 8. Exemplo de Voto (correto)

{
  "judge_role": "judge1",
  "verdict": "correct",
  "evidence_map": [
    { "dsm_path": "interface.mode", "expected": "access", "cli_line": 3 },
    { "dsm_path": "interface.untagged_vlan.vid", "expected": 20, "cli_line": 4 },
    { "dsm_path": "interface.enabled", "expected": true, "cli_line": 5 }
  ]
}

---

## 9. Exemplo de Voto (incorreto)

{
  "judge_role": "judge3",
  "verdict": "incorrect",
  "incorrect_types": ["structural"],
  "findings": [
    {
      "type": "structural",
      "dsm_path": "interface.enabled",
      "details": "Command not valid in this context."
    }
  ]
}
