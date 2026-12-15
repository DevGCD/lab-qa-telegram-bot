# Bot de Telegram para QA de laboratorio

*[English version](README.md)*

Un bot de Telegram que lleva el control de calidad de un laboratorio de bebidas: registra lotes, lee fotos de instrumentos con IA, valida resultados contra especificaciones y genera un Certificado de Análisis (CoA) firmado.

Hecho con n8n, Claude Vision, Microsoft Graph (OneDrive / Excel) y dos servicios pequeños en FastAPI.

> Todos los nombres de productos, rangos, identificadores, direcciones y personas de este repositorio son **ficticios**.

## El problema

Cada lectura había que fotografiarla, imprimirla, copiarla a mano en un certificado de Excel y firmarlo. El bot lo hace desde el teléfono y deja que una persona controle cada valor.

## Funciones

- Comandos guiados con botones: nuevo lote, registrar resultado, cerrar, reabrir, eliminar, regenerar certificado.
- Lectura de fotos con IA. La IA solo **sugiere**; nada se guarda sin la confirmación del operador.
- Aviso de valores fuera de rango.
- Certificado en PDF a partir de una plantilla de Excel.
- Envíos en tanker: combina lotes, se re-analiza, registra sellos, actualiza el archivo de programación y envía el certificado por correo.
- Acceso solo para chat IDs autorizados, manejo de errores y respaldo nocturno.

## Impacto

- Registrar un certificado de análisis pasó de ~[X] min a ~[Y] min ([estimado / medido cronometrando 5 ejecuciones manuales]).
- 25 lotes y 14 tankers registrados desde agosto de 2026.
- ~39 certificados de análisis generados automáticamente al cierre (estimado a partir de los registros de lotes cerrados; es un mínimo).
- ~14 correos de cierre enviados automáticamente, uno por tanker cerrado (estimado; es un mínimo).

Las cifras provienen del uso en producción en una planta de bebidas y son estimaciones conservadoras.

## Arquitectura

```mermaid
flowchart LR
    U[Operador en Telegram] <--> N[Workflow n8n]
    N <--> AI[API de Claude Vision]
    N <--> OD[(OneDrive: Excel, fotos, certificados)]
    N --> L[labservice: XLSX a PDF]
    N --> M[mailservice: correo por EWS]
    B[Respaldo nocturno] --> OD
    N -. si falla .-> E[Manejo de errores] -. alerta .-> U
```

## Flujo de trabajo

```mermaid
flowchart TD
    A[Nuevo lote] --> B[Enviar foto o escribir el resultado]
    B --> C{¿Lectura con IA?}
    C -->|sí| D[El operador confirma sí / no]
    C -->|escrito| E[Validar contra el rango]
    D --> E
    E --> F[Guardar en Excel]
    F --> G{¿Parámetros completos?}
    G -->|no| B
    G -->|sí| H[Cerrar lote]
    H --> I[Generar CoA en PDF]
    I --> J{¿Es tanker?}
    J -->|no| K[Fin]
    J -->|sí| L[Actualizar programación y enviar correo]
    L --> K
```

## Workflow en n8n

### Lote y registro de resultados

![Lote y registro de resultados](docs/batch-and-result.png)

### Lectura de fotos con IA

![Lectura de fotos con IA](docs/ai-photo-reading.png)

### Certificado y correo

![Certificado y correo](docs/certificate.png)

### Envío en tanker

![Envío en tanker](docs/tanker.png)

## Contenido

| Ruta | Qué es |
|---|---|
| `workflows/` | Exportaciones de n8n: bot principal, errores, respaldo nocturno |
| `labservice/` | Servicio FastAPI + LibreOffice que llena la plantilla del CoA |
| `mailservice/` | Servicio FastAPI que envía correo por Exchange Web Services |
| `docs/` | Capturas |

## Comandos

El bot habla español.

| Comando | Acción |
|---|---|
| `/nuevolote PRODUCTO \| LOTE` | Abrir un lote |
| `/specs PARÁMETRO \| VALOR` | Registrar un resultado |
| `/estado` | Ver el lote activo y lo que falta |
| `/cerrarlote` | Cerrar el lote y generar el CoA |
| `/certificado LOTE` | Regenerar un CoA |
| `/reabrirlote`, `/eliminarlote`, `/ultimolote` | Reabrir, eliminar, último lote |
| `/nuevotanker` | Abrir un envío en tanker |

## Puesta en marcha

Es una implementación de referencia: hay que adaptarla a tus datos.

1. Levanta n8n con Docker en una red llamada `n8n_default`.
2. Inicia los servicios con `docker compose up -d --build` en `labservice/` y `mailservice/` (define `EWS_SERVER` para este último).
3. Importa los JSON de `workflows/` y crea tus credenciales (Telegram, Microsoft OneDrive, Anthropic, API de n8n, autenticación básica para el correo).
4. Crea las Data Tables y reemplaza los valores `REPLACE_*`, `YOUR_*`, `123456789` y `example.com`.
5. Usa tu propio libro de Excel y tu plantilla de CoA (hoja `Formato`). Las celdas de resultados están en `PARAM_ROW`, en `labservice/app/main.py`.
6. Opcional: agrega tu firma como `labservice/app/firma.png`. Git la ignora.
7. Reemplaza los rangos de ejemplo (`RANGES`) del workflow por tus especificaciones.

## Licencia

[MIT](LICENSE)

## Autor

Diseñado y desarrollado por [DevGCD](https://github.com/DevGCD).
