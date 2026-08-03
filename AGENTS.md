# Curler

CLI que busca URLs via `curl`, parseia HTML com BeautifulSoup e imprime páginas legíveis no terminal. Filosofia: **100% curl-nativo** — sem Playwright/Selenium ([ADR 0002](docs/decisoes/0002-sem-headless.md)). Edições no roadmap: Manuscript → Paperback → Hardbound.

## Stack

- Python 3.10+
- `curl` no `PATH`
- `beautifulsoup4`, `lxml`
- `unittest` + `ruff` (dev)

## Comandos

- Instalar: `pip install -e .` (pacote PyPI: `curler-cli`)
- Dev: `pip install -e ".[dev]"`
- Testes: `python -m unittest discover -s tests`
- Lint: `ruff check .`
- Pre-commit: `pre-commit run --all-files`

## Estrutura

| Módulo | Responsabilidade |
|--------|------------------|
| `curler/url.py` | Normalização e validação de URL (`UrlError`) |
| `curler/fetcher.py` | Subprocess `curl`, charset, split headers/body (`FetchError`) |
| `curler/parser.py` | HTML → título, texto, links `{n, text, href}` |
| `curler/renderer.py` | Saída parseada no terminal |
| `curler/style.py` | Cores ANSI (`NO_COLOR`, TTY, `--no-color`) |
| `curler/history.py` | Pilhas back/forward |
| `curler/formatter.py` | Indentação HTML (`--pretty` / REPL `pretty`) |
| `curler/cli.py` | Flags CLI, modo direto |
| `curler/repl.py` | Shell interativo |

## Convenções

- I/O `curl` só em `fetcher.py`; parse em `parser.py`; render em `renderer.py`
- `FetchResult` / `ParsedPage` são frozen dataclasses
- Testes unitários com mock; integração local em `tests/test_integration.py` (curl real)
- Commits: `feat|fix|docs(escopo): descrição` em português, imperativo
- Strings do CLI/REPL (prints, HELP, erros): sempre em **inglês**

## Documentação (i18n)

- Locale padrão do repositório: **en** — [`README.md`](README.md)
- Traduções: `docs/<locale>/` (hoje: [`docs/pt-BR/`](docs/pt-BR/))
- Guia longo (pt-BR): [`docs/pt-BR/curler-guide.md`](docs/pt-BR/curler-guide.md)
- Decisões (ADRs): [`docs/decisoes/`](docs/decisoes/)
- Pacote PyPI: `curler-cli` (entry point CLI: `curler`)

## Antes de dizer "pronto"

- `python -m unittest discover -s tests` verde
- `ruff check .` verde
