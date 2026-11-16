Salidas reales de gh 2.103.3 (repo privado de juguete, PR #1, 2026-11-16). Cada llamada: `<n>.stdout`, `<n>.stderr`, `<n>.code`.

- `checks-new`: recién creado el PR, sin checks: stderr `no checks reported on the 'block/B01' branch`, sale 1.
- `checks-running` / `checks-green`: sale 0 también con checks pendientes (el plan suponía 8; el código no se usa).
  Además del workflow `verify` aparecen checks de apps (`vortex-v2`, `CodeRabbit`) con `workflow: ""`; pasan a `pass` al terminar.
  Un job omitido (`if: false`) sale con `bucket: skipping` y el `workflow` del archivo.
- `merge`: `gh pr merge --squash --delete-branch` cambia a `main`, hace fast-forward al commit de merge y borra la rama local; imprime la salida de git en stdout.
- `view-merged` / `view-merged-n`: `{"mergeCommit":{"oid":…},"state":"MERGED"}`, igual con `block/B01` o con el número.
