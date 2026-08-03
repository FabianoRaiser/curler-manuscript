# Curler

[![CI](https://github.com/FabianoRaiser/curler-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/FabianoRaiser/curler-cli/actions/workflows/ci.yml)

**Idioma:** [English](../../README.md) | Português (Brasil)

Curler é um navegador de linha de comando baseado no `curl` do sistema. Ele busca uma URL, segue redirects, parseia o HTML e imprime uma página legível com título, texto e referências de links (`[1]`, `[2]`, …). No REPL, use `links` para ver as URLs completas.

Sem JavaScript. Sem navegador headless. Só o documento — interpretado o suficiente para ler e navegar.

## Requisitos

- Python 3.10+
- `curl` instalado e disponível no `PATH`

## Instalação

Use um ambiente virtual — no Debian/Ubuntu o Python do sistema é **externally managed** (PEP 668), então `pip install` sem venv falha com `externally-managed-environment`.

```bash
# clone e entre no repositório
git clone https://github.com/FabianoRaiser/curler-cli.git
cd curler-cli

# crie e ative um venv (uma vez por máquina / pasta)
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# instale o CLI em modo editável
pip install -e .
```

Do PyPI (quando publicado):

```bash
pip install curler-cli
```

Se `python3 -m venv .venv` falhar, instale o módulo venv primeiro:

```bash
sudo apt install python3-venv python3-full
```

**Confirme que o venv está ativo** antes de instalar ou rodar testes:

```bash
which python   # deve terminar com .venv/bin/python
which pip      # deve terminar com .venv/bin/pip
```

**Depois de renomear ou mover a pasta do projeto**, apague `.venv` e recrie — os caminhos dentro do venv são absolutos e quebram quando o diretório muda.

Para ferramentas de desenvolvimento (pre-commit, Ruff, build):

```bash
pip install -e ".[dev]"
```

## Uso

Buscar uma página e imprimir a visão parseada (padrão):

```bash
curler example.com
curler https://example.com
```

Imprimir o HTML bruto:

```bash
curler --raw example.com
```

Desligar cores ANSI na saída parseada:

```bash
curler --no-color example.com
```

Também respeita a variável de ambiente `NO_COLOR`.

Enviar headers de request customizados (repetível; estilo curl `-H`):

```bash
curler -H 'Accept: application/json' example.com
curler -H 'Accept: application/json' -H 'X-Debug: 1' example.com
```
`--header`/`-H` adiciona headers à request. Não confundir com `--headers`, que imprime os response headers.

Enviar ou salvar cookies (estilo curl `-b`/`-c`). Os cookies ficam só no arquivo que você passar — ainda não há jar padrão:

```bash
# gravar cookies recebidos na resposta
curler --cookie-jar ./jar.txt example.com

# enviar cookies de um arquivo (ou string NAME=VALUE)
curler --cookie ./jar.txt example.com
curler --cookie 'session=abc123' example.com

# ambos: reutilizar e atualizar o mesmo jar entre requests
curler --cookie ./jar.txt --cookie-jar ./jar.txt example.com
```
`-b`/`--cookie` envia cookies; `-c`/`--cookie-jar` grava. Use o mesmo arquivo nos dois quando quiser sessão entre fetches.

Atalho para ler e gravar no mesmo arquivo de cookies:

```bash
curler --jar ./jar.txt example.com
```
`--jar` equivale a `--cookie FILE --cookie-jar FILE`. Não combine com `-b`/`-c`.

Limitar o tempo da request (padrão: 30 segundos; `0` = sem limite):

```bash
curler --timeout 10 example.com
curler --timeout 0 example.com
```

Definir o User-Agent (padrão: `Curler-CLI/<versão>`):

```bash
curler -A 'MeuBot/1.0' example.com
curler --user-agent 'MeuBot/1.0' example.com
```

Enviar body na request (estilo curl `-X` / `--data`). O Content-Type padrão é o form-urlencoded do curl; para JSON, sobrescreva com `-H`:

```bash
curler -X POST --data 'a=1&b=2' https://httpbin.org/post
curler --method POST --data '{"a":1}' -H 'Content-Type: application/json' https://httpbin.org/post
curler --data-file ./payload.txt https://httpbin.org/post
```
`--data` e `--data-file` não podem ser usados juntos. É obrigatório passar uma URL ao enviar body. `-X GET` com body é permitido, mas imprime um aviso.

Gravar a resposta em arquivo (**sobrescreve** se já existir) e continuar imprimindo no terminal. HTML é salvo na vista parseada; não-HTML mantém o body cru. Com `--include-headers`, os response headers entram antes do conteúdo:

```bash
curler -o ./page.txt example.com
curler --output ./page.txt --include-headers example.com
```

Imprimir só os response headers:

```bash
curler --headers example.com
```

Imprimir response headers seguidos do body:

```bash
curler --include-headers example.com
```

Imprimir o body com indentação HTML legível:

```bash
curler --pretty example.com
```

Iniciar o shell interativo:

```bash
curler
```

Dentro do REPL:

```text
curler> example.com
curler> links
curler> post example.com/api <data>
curler> go 1
curler> save ./page.txt
curler> save --headers ./page.txt
curler> back
curler> forward
curler> headers
curler> raw
curler> pretty
curler> cookies
curler> clear-cookies
curler> help
curler> quit
```
`save` sobrescreve o arquivo de destino. Paths com espaços precisam de aspas: `save "/tmp/minha pagina.txt"`.

### Saída parseada

- Headings aparecem como `#`, `##`, etc.
- Links aparecem inline como `texto [1]`; use `links` no REPL para URLs completas
- O rodapé mostra a contagem: `(N links)` ou `(N links — use links)` no REPL
- Cores ANSI em terminais interativos; use `--no-color` ou pipe para desligar

## Testes

Rode a suíte com a biblioteca padrão:

```bash
python3 -m unittest discover -s tests
```

## Checagem manual

Depois de instalar localmente:

```bash
curler example.com
curler --raw example.com
curler -H 'Accept: application/json' example.com
curler --headers example.com
curler --pretty example.com
curler --cookie-jar ./jar.txt example.com
curler --cookie ./jar.txt example.com
curler --timeout 10 example.com
curler -A 'MeuBot/1.0' example.com
curler -X POST --data 'a=1' https://httpbin.org/post
curler -o ./page.txt example.com
curler
```

No REPL, entre uma URL como `example.com` e rode `links`, `go 1`, `save ./page.txt`, `post …`, `back`, `headers`, `raw` e `quit`.

## Desenvolvimento

Com o venv ativo e extras de dev instalados (`pip install -e ".[dev]"`):

```bash
pre-commit install
pre-commit run --all-files
python3 -m unittest discover -s tests
```

### Changelog

Seguimos [Keep a Changelog](https://keepachangelog.com/). A seção `[0.1.0]` foi escrita manualmente; a partir de `v0.2.0`, as seções de release são geradas com [git-cliff](https://git-cliff.org) a partir de Conventional Commits.

Pré-visualizar mudanças não lançadas (desde a última tag):

```bash
git cliff --unreleased
```

Gerar uma seção de release localmente (não sobrescreve `[0.1.0]` — use `--prepend`):

```bash
git cliff --latest --tag v0.3.0 --prepend CHANGELOG.md
```

Faça commit do `CHANGELOG.md` atualizado antes da tag. No push da tag, o [workflow de release](../../.github/workflows/release.yml) roda git-cliff só para as notas do GitHub Release (sem commit no repo — checkout da tag é detached HEAD).

## Roadmap

Veja o [`curler-guide.md`](./curler-guide.md) para o roadmap de edições (Manuscript → Paperback → Hardbound).

## Limitações

O Curler não executa JavaScript. SPAs renderizadas no cliente costumam devolver um shell vazio — o Curler detecta isso e avisa; esse caso fica fora de escopo (o curl mostra o documento HTTP, não um runtime JS). Gravar em arquivo (`-o` / `--output`, REPL `save`) sobrescreve o path de destino. Headers de request (`-H` / `--header`), cookies (`-b`/`--cookie`, `-c`/`--cookie-jar`), timeout (`--timeout`), User-Agent (`-A` / `--user-agent`) e POST/body (`-X` / `--data`, REPL `post`) são suportados.
