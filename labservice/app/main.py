import json
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils.units import pixels_to_EMU
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image as PILImage

app = FastAPI(title="Lab QA Lab Service")

SIGNATURE_PATH = Path(__file__).parent / "firma.png"
SIGNATURE_WIDTH_PX = 110

PARAM_ROW = {
    "ABV (Alcohol % v/v)": 20,
    "BRIX": 21,
    "COLOR": 22,
    "CHILL STABILITY": 23,
    "TURBIDITY": 24,
    "pH": 25,
    "ACIDITY": 26,
    "SG (Specific Gravity)": 27,
    "DENSITY": 28,
}


@app.get("/health")
def health():
    libreoffice_ok = shutil.which("soffice") is not None
    return {"status": "ok", "libreoffice": libreoffice_ok}


@app.get("/health/libreoffice")
def health_libreoffice():
    result = subprocess.run(["soffice", "--version"], capture_output=True, text=True, timeout=15)
    return {"stdout": result.stdout.strip(), "returncode": result.returncode}


@app.post("/generar-certificado")
async def generar_certificado(
    file: UploadFile = File(...),
    data: str = Form(...),
):
    try:
        meta = json.loads(data)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"campo 'data' no es JSON valido: {e}")

    producto = meta.get("producto", "")
    lote = meta.get("lote", "")
    fecha_analisis = meta.get("fecha_analisis", "")
    operador = meta.get("operador", "")
    place = meta.get("place", "QA LAB")
    resultados = meta.get("resultados", [])
    tipo = meta.get("tipo", "Batch")
    tanker_numero = meta.get("tanker_numero", "")
    seals = meta.get("seals", "")

    if not producto or not lote:
        raise HTTPException(status_code=400, detail="producto y lote son obligatorios")

    workdir = Path(tempfile.mkdtemp(prefix="coa_"))
    xlsx_path = workdir / "plantilla.xlsx"
    pdf_path = workdir / "plantilla.pdf"

    try:
        contents = await file.read()
        xlsx_path.write_bytes(contents)

        wb = openpyxl.load_workbook(xlsx_path)
        if "Formato" not in wb.sheetnames:
            raise HTTPException(status_code=422, detail="la plantilla no tiene una hoja 'Formato'")
        ws = wb["Formato"]

        # Drop any other sheets (historical Tanker examples, etc.) so the PDF
        # only ever contains the filled-in certificate page.
        for name in list(wb.sheetnames):
            if name != "Formato":
                del wb[name]

        fecha_firma = datetime.now().strftime("%m/%d/%Y")

        ws["B10"] = f"Product:  {producto}"
        ws["B11"] = f"Batch No.:  {lote}"
        ws["B12"] = f"Date of Analysis:  {fecha_analisis}"
        ws["B13"] = f"Place of Analysis: {place}"

        if tipo == "Tanker" and (tanker_numero or seals):
            ws["B14"] = f"Tanker #: {tanker_numero}"
            ws["B15"] = f"Seals: {seals}"

        ws["B31"] = f"OPERATOR:  {operador}" + " " * 60 + "Signature:"
        ws["B33"] = f"Date: {fecha_firma}"

        if SIGNATURE_PATH.exists():
            with PILImage.open(SIGNATURE_PATH) as sig:
                sig_w, sig_h = sig.size
            scaled_h = int(SIGNATURE_WIDTH_PX * sig_h / sig_w)
            xl_img = XLImage(str(SIGNATURE_PATH))
            xl_img.width = SIGNATURE_WIDTH_PX
            xl_img.height = scaled_h
            # placed to sit right after the "Signature:" label on row 31, nudged up slightly
            xl_img.anchor = "D30"
            ws.add_image(xl_img)

        no_reconocidos = []
        for r in resultados:
            parametro = r.get("parametro", "")
            valor = r.get("valor", "")
            row = PARAM_ROW.get(parametro)
            if row is None:
                no_reconocidos.append(parametro)
                continue
            ws[f"C{row}"] = valor

        wb.save(xlsx_path)

        result = subprocess.run(
            ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(workdir), str(xlsx_path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0 or not pdf_path.exists():
            raise HTTPException(
                status_code=500,
                detail=f"fallo la conversion a PDF (returncode={result.returncode}): {result.stdout} {result.stderr}",
            )

        pdf_bytes = pdf_path.read_bytes()

        headers = {"Content-Disposition": f'attachment; filename="CoA_{producto}_{lote}.pdf"'}
        if no_reconocidos:
            headers["X-Parametros-No-Reconocidos"] = ",".join(no_reconocidos)

        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
