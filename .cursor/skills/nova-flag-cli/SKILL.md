---
name: nova-flag-cli
description: >
  Passo a passo para adicionar uma nova flag ao CLI do Curler
  (ex.: --timeout, -A/--user-agent, -X/--method, --data, -o/--output). Use quando
  o pedido for criar ou alterar flags de linha de comando.
---

# Nova flag CLI

Siga exatamente esta ordem:

1. Adicione o argumento em `curler/cli.py` (`build_parser`).
2. Valide combinações incompatíveis em `main()` (ou helper dedicado) **antes** do fetch.
   Exemplos: `--data` + `--data-file`; `--jar` + `-b`/`-c`; body/`-o` sem URL → `parser.error`.
   Warnings em stderr (ex.: `-X GET` com body) não devem abortar.
3. Se a flag altera o comando curl, atualize **só** `build_curl_command()` / `fetch()` em
   `curler/fetcher.py`. Flags só de pós-processamento (ex.: `-o` / `--output`) usam Python
   depois do `fetch` — reutilize `build_save_text` quando for gravar resposta em arquivo.
4. Escreva testes em `tests/test_cli.py`: caminho feliz + pelo menos uma combinação inválida
   (patch `sys.stderr` se `parser.error` imprimir usage).
5. Se `fetcher` mudou, adicione testes em `tests/test_fetcher.py` com mock de subprocess
   (assert nos args do curl: `-X`, `--data`, `--data @file`, etc.).
6. Atualize `README.md` e `docs/pt-BR/README.md` (exemplo de uso + Manual Check) e `docs/pt-BR/curler-guide.md` (tabela de flags).
7. Se for user-facing, acrescente bullet em `CHANGELOG.md` → `[Unreleased]` → `Added`.
8. Rode `python -m unittest discover -s tests` e `ruff check .`. Só então finalize.

Não adicione dependências externas nem saia do curl-nativo (ADR 0002).
