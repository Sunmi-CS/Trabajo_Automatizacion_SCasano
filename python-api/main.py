from fastapi import FastAPI, UploadFile, File
import easyocr
import numpy as np
import cv2
import re
from datetime import datetime
app = FastAPI()
# OCR (EasyOCR)
reader = easyocr.Reader(['es', 'en'])
# EXTRAER TEXTO CON OCR
def extraer_texto(image_bytes):
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    resultado = reader.readtext(img, detail=0)
    texto = " ".join(resultado)
    return texto
# PARSEO DE DATOS (YAPE / PLIN)
def extraer_datos(texto):
    monto = re.search(r'S/\.?\s*(\d+[\.,]?\d{0,2})', texto)
    oper = re.search(r'Operaci[oó]n[:\s]+(\d+)', texto)
    fecha = re.search(r'(\d{2}/\d{2}/\d{4})', texto)
    return {
        "monto": monto.group(1).replace(",", ".") if monto else None,
        "operacion": oper.group(1) if oper else None,
        "fecha": fecha.group(1) if fecha else datetime.now().strftime('%d/%m/%Y'),
        "tipo": "Yape" if "yape" in texto.lower()
                else "Plin" if "plin" in texto.lower()
                else "Desconocido",
        "texto_raw": texto
    }
# ENDPOINT PRINCIPAL
@app.post("/procesar-imagen")
async def procesar_imagen(file: UploadFile = File(...)):
    contenido = await file.read()
    texto = extraer_texto(contenido)
    datos = extraer_datos(texto)
    datos["valido"] = datos["monto"] is not None
    return datos