---
name: comando-repl
description: >
  Passo a passo para adicionar um novo comando ao REPL interativo do Curler.
  Use quando o pedido for criar comando tipo headers, raw, pretty, post, save.
---

# Novo comando REPL

Siga exatamente esta ordem:

1. Implemente o handler em `curler/repl.py` (ex.: `_cmd_post`, `_cmd_save`) e registre em
   `_handle_command` (ou no dict `simple` se for comando sem argumentos).
2. Atualize `HELP_TEXT` com descrição curta.
3. Comandos que usam a página atual devem tratar ausência com mensagem em stderr (`PAGE_NOT_LOADED`).
4. Comandos que navegam/buscam devem usar `normalize_url` + `do_fetch`
   (`FetchFunc` / `Callable[..., FetchResult]`).
5. Comandos com path/args livres: prefira `shlex.split` (aspas para espaços).
6. Persistência de resposta: reutilize `build_save_text` em `renderer.py` (não reimplementar).
7. Escreva testes em `tests/test_repl.py` com `input_func` e `fetch_func` mockados
   (`fake_fetch(url, **kwargs)`); I/O de arquivo com `tempfile.TemporaryDirectory`.
8. Atualize `README.md` e `docs/pt-BR/README.md` na seção do REPL e `docs/pt-BR/curler-guide.md` (tabela de comandos).
9. Rode `python -m unittest discover -s tests` e `ruff check .`. Só então finalize.

Mantenha `fetch_func` e `input_func` injetáveis para testes sem rede.
