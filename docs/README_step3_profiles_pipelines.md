## Presets de LLM (profiles) e pipelines

Para facilitar experimentos sem editar múltiplos arquivos em `examples/requests/`, o `run_llm_example.py` suporta:

- **Profiles**: presets de modelo/temperatura em `examples/llm_profiles/`
- **Pipelines**: presets que combinam translator+judge+quantidade de juízes em `examples/pipelines/`

### 1) Rodar com pipeline preset

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --pipeline baseline_1judge
```

Exemplo com 3 juízes:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --pipeline robust_3judges
```

### 2) Rodar com profile (sem pipeline)

Trocar apenas o translator por profile:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --translator-profile openai_gpt5
```

Trocar apenas o judge por profile:

```bash
python -m scripts.run_llm_example examples/requests/cisco_uc1_baseline.json   --judge-profile deepseek_chat --judges 3
```

### Precedência (do mais forte para o mais fraco)

1) flags explícitas (`--translator-provider`, `--judge-model`, etc.)
2) presets (`--pipeline`, `--translator-profile`, `--judge-profile`)
3) valores já presentes no JSON do request (`examples/requests/*.json`)
4) defaults do script
