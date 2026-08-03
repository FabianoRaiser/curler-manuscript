# Changelog

## [Unreleased]

## [0.3.0] - 2026-08-03

### Added

- Salvar resposta: `-o` / `--output` (CLI) e `save [--headers] <path>` (REPL); HTML → vista parseada; sobrescreve o arquivo
- POST/body via curl: `-X` / `--method`, `--data`, `--data-file` (CLI) e comando `post` no REPL
- Timeout (`--timeout`, default 30s) e User-Agent (`-A` / `--user-agent`, default `Curler-CLI/<versão>`)
- Cookies: `-b` / `--cookie`, `-c` / `--cookie-jar`, atalho `--jar`; REPL com jar de sessão, `cookies` e `clear-cookies`
- Headers de request: `-H` / `--header` (repetível)

### Changed

- Pacote PyPI renomeado de `curler-paperback` para `curler-cli`
- Documentação: README canônico em inglês; tradução em `docs/pt-BR/`
- Branding unificado como Curler (sem sufixo Paperback na UI)
- Aviso de SPA: deixa de sugerir Stagecraft/Blockbuster; CSR puro fica fora de escopo (curl-nativo)
- Roadmap: edição Hardbound (sessão curl) concluída; headless rejeitado (ADR 0002)

## [0.2.2] - 2026-07-06

### Fixed

- Workflow de release: remove commit/push do CHANGELOG em detached HEAD; git-cliff gera só as release notes

## [0.2.1] - 2026-07-06

### Fixed

- Workflow de release: git-cliff exige `--latest` ou `--unreleased` para definir o intervalo de commits

## [0.2.0] - 2026-07-06

### Added

- Paperback edition: parsed page output by default, `--raw` for HTML source
- Parser HTML (BeautifulSoup + lxml), renderer e histórico back/forward
- REPL navigation: `links`, `go <n>`, `back`, `forward`
- Links inline `[n]` no texto; lista completa via comando `links`
- Headings h1–h6 com marcadores `#`/`##`/…; listas com `-` e numeração `1.`
- Saída parseada com cores ANSI; `--no-color` e `NO_COLOR`

### Fixed

- Decodificação correta de páginas em ISO-8859-1 e outros charsets declarados
- Comentários HTML (ex.: marcadores SSR do Framer) não aparecem mais como `$` na saída

## [0.1.0] - 2026-07-03

### Added

- Manuscript CLI browser (fetch, REPL, `--pretty`)
- CI, pre-commit, release workflow
