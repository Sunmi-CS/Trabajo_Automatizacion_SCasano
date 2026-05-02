from fastapi import FastAPI, UploadFile, File
import easyocr
import numpy as np
import cv2
import re
from datetime import datetime
app = FastAPI()
pagos = []
reader = easyocr.Reader(['es', 'en'])
# EXTRAER TEXTO
def extraer_texto(image_bytes):
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    resultado = reader.readtext(img, detail=0)
    texto = " ".join(resultado)
    return texto
# PARSEO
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
# POST /procesar-imagen
@app.post("/procesar-imagen")
async def procesar_imagen(file: UploadFile = File(...)):
    contenido = await file.read()
    texto = extraer_texto(contenido)
    datos = extraer_datos(texto)
    datos["valido"] = datos["monto"] is not None
    datos["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # GUARDAR SOLO SI ES VÁLIDO
    if datos["valido"]:
        pagos.append(datos)
    return datos
# GET /pagos
@app.get("/pagos")
def obtener_pagos():
    hoy = datetime.now().date()
    pagos_hoy = [
        p for p in pagos
        if datetime.strptime(p["timestamp"], "%Y-%m-%d %H:%M:%S").date() == hoy
    ]
    return pagos_hoy
# GET /reporte
@app.get("/reporte")
def reporte():
    hoy = datetime.now().date()
    total = 0
    for p in pagos:
        fecha_pago = datetime.strptime(p["timestamp"], "%Y-%m-%d %H:%M:%S").date()
        if fecha_pago == hoy and p["monto"]:
            total += float(p["monto"])
    return {
        "fecha": str(hoy),
        "total_recaudado": total,
        "cantidad_pagos": len(pagos)
    }