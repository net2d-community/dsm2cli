# Contrato do Tradutor v1.0 (DSM → CLI)

Este documento define o contrato normativo para o componente **Translator** do serviço **dsm2cli**.

O objetivo do Tradutor é converter um **Desired State Model (DSM)** em uma configuração **CLI específica de vendor/plataforma**, expressando explicitamente todos os requisitos do DSM, sem assumir defaults e sem depender de estado prévio do dispositivo.

---

## 1. Missão

Dado:

- Um DSM (especificação normativa completa)
- Metadados do dispositivo (manufacturer, model, platform)

O Tradutor deve gerar uma CLI que:

1. Expresse explicitamente todos os campos presentes no DSM.
2. Seja válida para o vendor/plataforma declarados.
3. Não inclua comandos fora do escopo da intenção declarada.

Se não for possível gerar uma CLI válida e completa, o Tradutor deve falhar explicitamente (falha dura).

---

## 2. Princípios Normativos

1. O DSM é especificação normativa completa.
2. Todo campo presente no DSM é obrigatório.
3. Não assumir valores padrão do vendor.
4. Não assumir estado prévio do dispositivo.
5. Preferir comandos explícitos em vez de depender de defaults.
6. Não gerar CLI parcial.

---

## 3. Escopo da CLI Gerada

A CLI deve conter:

- Apenas comandos necessários para satisfazer os campos do DSM.
- Estrutura mínima necessária para aplicar esses comandos (ex.: entrada no contexto de interface).

A CLI NÃO deve conter:

- configure terminal
- exit
- end
- commit
- save
- comandos de verificação (ex.: show)
- boas práticas adicionais não expressas no DSM
- comandos administrativos de sessão

Responsabilidades como alternância de modo privilegiado, commit, save e aplicação da configuração são da camada de conectores do Net2D, não do Tradutor.

---

## 4. Estrutura Mínima Permitida

O Tradutor pode incluir apenas a estrutura estritamente necessária para expressar corretamente os requisitos do DSM.

Exemplo (Cisco UC1):

interface GigabitEthernet1/0/2
 switchport mode access
 switchport access vlan 20
 description host-access experimento
 no shutdown

Exemplo (Juniper UC1):

set interfaces ge-0/0/2 unit 0 family ethernet-switching port-mode access
set interfaces ge-0/0/2 unit 0 family ethernet-switching vlan members 20
set interfaces ge-0/0/2 description "host-access experimento"

Sem incluir commit.

---

## 5. Cobertura Total do DSM

Para cada campo presente no DSM (dsm_path):

- Deve existir pelo menos um comando na CLI que o expresse explicitamente.

Se algum campo não puder ser mapeado explicitamente para a plataforma declarada:

- translation.status = "unsupported"
- translation.cli = []

Não é permitido gerar CLI parcial.

---

## 6. Ordem dos Comandos

A ordem dos comandos na CLI é livre, desde que:

1. A CLI seja válida para a plataforma (não gere erro estrutural).
2. Todos os campos do DSM sejam explicitamente expressos.

Não há exigência de ordem canônica ou sequência fixa.

---

## 7. Determinismo e Formato de Saída

O Tradutor deve:

- Retornar somente uma lista de linhas CLI (translation.cli).
- Não incluir texto explicativo.
- Não incluir comentários.
- Não misturar saída estrutural com texto natural.
- Manter consistência de estilo por vendor.

---

## 8. Falha Dura (Unsupported)

O Tradutor deve retornar falha explícita quando:

- A plataforma não suportar algum requisito do DSM.
- Não existir comando válido para expressar determinado campo.
- A geração resultaria em CLI inválida ou incompleta.

Formato esperado:

{
  "translation": {
    "status": "unsupported",
    "cli": []
  }
}

---

## 9. Relação com o Contrato do Juiz

O Tradutor deve produzir CLI que satisfaça integralmente o Contrato do Juiz v1.0.

Em particular:

- Nenhum campo do DSM pode ser omitido.
- Nenhum campo pode depender de defaults implícitos.
- Nenhum comando inválido pode ser gerado.

---

Fim do documento.
