"""Décodage QR partagé (scan page, création de livraison).

Formats reconnus :
- MAKLADA-ID:{id}   -> (« STOCK », id)
- MAKLADA-MP:{id}   -> (« MP », id)
- MAKLADA-LIV:{id}  -> (« LIVRAISON », id)
"""
import cv2
import numpy as np
from PIL import Image


def decoder_qr(image_pil):
    """Image PIL -> contenu QR décodé (str) ou None."""
    if image_pil is None:
        return None
    img = np.array(image_pil.convert("RGB"))
    img_cv = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    data, _points, _ = cv2.QRCodeDetector().detectAndDecode(img_cv)
    return data or None


def classifier_qr(contenu):
    """Retourne (type, id_int|None). Type inconnu -> (« INCONNU », None)."""
    if not contenu:
        return ("INCONNU", None)
    for prefixe, type_ in (("MAKLADA-MP:", "MP"), ("MAKLADA-LIV:", "LIVRAISON"), ("MAKLADA-ID:", "STOCK")):
        if contenu.startswith(prefixe):
            reste = contenu[len(prefixe):].strip()
            try:
                return (type_, int(reste))
            except ValueError:
                return (type_, None)
    return ("INCONNU", None)
