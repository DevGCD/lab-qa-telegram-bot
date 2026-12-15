# Lab QA Telegram Bot

*[Versión en español](README.es.md)*

A Telegram bot that runs the quality-control workflow of a beverage lab: register a batch, read instrument photos with AI, validate results against specifications, and produce a signed Certificate of Analysis (CoA).

Built with n8n, Claude Vision, Microsoft Graph (OneDrive / Excel) and two small FastAPI services.

> All product names, specification ranges, identifiers, addresses and people in this repository are **fictitious placeholders**.

## The problem

Each reading had to be photographed, printed, copied by hand into an Excel certificate and signed. The bot does it from a phone and keeps a human in control of every value.

## Features

- Guided commands with Telegram buttons: new batch, record result, close, reopen, delete, regenerate certificate.
- Photo reading with AI. The AI only **suggests**; nothing is saved until the operator confirms.
- Out-of-range warnings for each parameter.
- PDF certificate generated from an Excel template.
- Tanker shipments: combine batches, re-analyze, record seals, update the scheduling workbook and e-mail the certificate.
- Access limited to authorized chat IDs, one error handler, nightly backup.

## Impact

- Registering a certificate of analysis went from ~[X] min to ~[Y] min ([estimated / measured by timing 5 manual runs]).
- 25 batches and 14 tankers tracked since August 2026.
- ~39 certificates of analysis generated automatically at close (estimated from closed-lot records; a lower bound).
- ~14 closing e-mails sent automatically, one per closed tanker (estimated; a lower bound).

Figures come from production use in a beverage plant and are conservative estimates.

## Architecture

```mermaid
flowchart LR
    U[Operator on Telegram] <--> N[n8n workflow]
    N <--> AI[Claude Vision API]
    N <--> OD[(OneDrive: Excel, photos, certificates)]
    N --> L[labservice: XLSX to PDF]
    N --> M[mailservice: e-mail via EWS]
    B[Nightly backup] --> OD
    N -. on failure .-> E[Error handler] -. alert .-> U
```

## Workflow

```mermaid
flowchart TD
    A[New batch] --> B[Send instrument photo or type the result]
    B --> C{AI reading?}
    C -->|yes| D[Operator confirms yes / no]
    C -->|typed| E[Validate against range]
    D --> E
    E --> F[Save to Excel]
    F --> G{All parameters recorded?}
    G -->|no| B
    G -->|yes| H[Close batch]
    H --> I[Generate CoA PDF]
    I --> J{Tanker?}
    J -->|no| K[Done]
    J -->|yes| L[Update schedule and send e-mail]
    L --> K
```

## n8n workflow

### Batch and result entry

![Batch and result entry](docs/batch-and-result.png)

### AI photo reading

![AI photo reading](docs/ai-photo-reading.png)

### Certificate and e-mail

![Certificate and e-mail](docs/certificate.png)

### Tanker shipment

![Tanker shipment](docs/tanker.png)

## Repository

| Path | Contents |
|---|---|
| `workflows/` | n8n exports: main bot, error handler, nightly backup |
| `labservice/` | FastAPI + LibreOffice service that fills the CoA template |
| `mailservice/` | FastAPI service that sends e-mail through Exchange Web Services |
| `docs/` | Screenshots |

## Commands

The bot speaks Spanish.

| Command | Action |
|---|---|
| `/nuevolote PRODUCT \| BATCH` | Open a batch |
| `/specs PARAMETER \| VALUE` | Record a result |
| `/estado` | Show the active batch and what is missing |
| `/cerrarlote` | Close the batch and generate the CoA |
| `/certificado BATCH` | Regenerate a CoA |
| `/reabrirlote`, `/eliminarlote`, `/ultimolote` | Reopen, delete, last batch |
| `/nuevotanker` | Open a tanker shipment |

## Setup

This is a reference implementation: you need to adapt it to your own data.

1. Run n8n with Docker on a network named `n8n_default`.
2. Start both services: `docker compose up -d --build` inside `labservice/` and `mailservice/` (set `EWS_SERVER` for the latter).
3. Import the JSON files from `workflows/` and create your own credentials (Telegram, Microsoft OneDrive, Anthropic, n8n API, HTTP basic auth for mail).
4. Create the Data Tables and replace every `REPLACE_*`, `YOUR_*`, `123456789` and `example.com` value.
5. Provide your own Excel workbook and CoA template (sheet `Formato`). Result cells are defined in `PARAM_ROW` in `labservice/app/main.py`.
6. Optional: add your signature as `labservice/app/firma.png`. It is ignored by Git.
7. Replace the sample ranges (`RANGES`) in the workflow with your specifications.

## License

[MIT](LICENSE)

## Author

Designed and built by [DevGCD](https://github.com/DevGCD).
