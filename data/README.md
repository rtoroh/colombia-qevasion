# Datos

Este directorio está organizado por etapa. **Solo `data/examples/` se versiona**;
el resto se excluye por `.gitignore` para no redistribuir textos de terceros.

```
data/
├── raw/          # HTML, PDF, audio y video descargados (no versionado)
├── interim/      # inventario, transcripciones, pares sin anotar
├── processed/    # dataset final, splits, métricas
└── examples/     # semillas y ejemplos sintéticos versionados
```

## Convención de identificadores

```
{PRESIDENTE}-{NNNN}          # fuente: URIBE-0001, PETRO-0123
{SOURCE_ID}-Q{NNN}           # par QA: PETRO-0123-Q004
```

Presidentes: `URIBE`, `SANTOS`, `DUQUE`, `PETRO`, `ESPRIELLA`.

## Estados de una fuente (`status`)

| Estado | Significado |
|---|---|
| `pending` | Registrada pero no descargada |
| `downloaded` | Descargada y con texto suficiente |
| `texto_insuficiente` | Descargada pero sin texto útil (posible video) |
| `dry_run` | Verificada sin descargar |
| `error` | Falló la descarga |
| `sin_url` | No tiene URL todavía |

## Reglas

1. **No versionar** `data/raw/`, `data/interim/` ni `data/processed/`.
2. Guardar siempre URL, fecha, título y tipo de fuente.
3. Para video, conservar timestamps de inicio y fin del par QA.
4. Los textos de `data/examples/qa_seed.csv` son **sintéticos** y están marcados
   como tales; no son citas reales.
5. Antes de publicar un release, revisar [`docs/07_legal_etica.md`](../docs/07_legal_etica.md).
