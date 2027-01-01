"""
Génération d'étiquettes QR Code et bordereaux.

Formats QR (rétro-compatibles : les étiquettes déjà imprimées restent valables) :
- MAKLADA-ID:{id}      ligne de stock produit fini (CSV Dynamics)
- MAKLADA-MP:{id}      matière première suivie (SQLite)
- MAKLADA-LIV:{id}     bordereau de livraison
"""
import io

import qrcode
from PIL import Image, ImageDraw, ImageFont
import pandas as pd


def val(x, default="-"):
    return default if x is None or (isinstance(x, float) and pd.isna(x)) else x


def _font(bold=False, size=13):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def contenu_qr(ligne_id):
    return f"MAKLADA-ID:{ligne_id}"


def contenu_qr_mp(matiere_id):
    return f"MAKLADA-MP:{matiere_id}"


def contenu_qr_livraison(livraison_id):
    return f"MAKLADA-LIV:{livraison_id}"


def generer_qr_image(contenu, box_size=8):
    qr = qrcode.QRCode(box_size=box_size, border=2)
    qr.add_data(contenu)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def _get(produit, key, default="-"):
    try:
        v = produit[key]
    except Exception:
        return default
    return val(v, default)


def generer_etiquette(produit, label_w=520, label_h=260):
    """Étiquette produit fini (ligne CSV). produit : Series ou dict."""
    qr_img = generer_qr_image(contenu_qr(_get(produit, "id")))
    label = Image.new("RGB", (label_w, label_h), "white")
    label.paste(qr_img.resize((220, 220)), (10, 20))
    draw = ImageDraw.Draw(label)

    x_text = 250
    stock = _get(produit, "Stock physique")
    stock_str = f"{stock:,.0f}".replace(",", " ") if isinstance(stock, (int, float)) else str(stock)
    lignes = [
        (str(_get(produit, "Numéro d'article")), True, 17),
        (str(_get(produit, "Nom du produit"))[:32], False, 13),
        (f"Lot: {_get(produit, 'Numéro du lot')}", False, 13),
        (f"Emplacement: {_get(produit, 'Emplacement')}", False, 13),
        (f"Entrepôt: {_get(produit, 'Entrepôt')}", False, 13),
        (f"Site: {_get(produit, 'Site')}", False, 13),
        (f"Stock physique: {stock_str}", False, 13),
        (f"ID ligne: {_get(produit, 'id')}", False, 13),
    ]
    y = 20
    for texte, bold, size in lignes:
        draw.text((x_text, y), texte, font=_font(bold=bold, size=size), fill="black")
        y += 28 if bold else 23
    return label


def generer_etiquette_mp(mp, label_w=520, label_h=260):
    """Étiquette matière première (dict de la table matieres_premieres)."""
    qr_img = generer_qr_image(contenu_qr_mp(mp["id"]))
    label = Image.new("RGB", (label_w, label_h), "white")
    label.paste(qr_img.resize((220, 220)), (10, 20))
    draw = ImageDraw.Draw(label)
    qte = mp.get("quantite", "-")
    qte_str = f"{float(qte):,.0f}".replace(",", " ") if isinstance(qte, (int, float)) else str(qte)
    lignes = [
        (f"{mp.get('famille', '')} — {mp.get('article', '-')}", True, 17),
        (str(mp.get("designation", ""))[:32], False, 13),
        (f"Lot: {val(mp.get('lot'))}", False, 13),
        (f"Quantité: {qte_str} {mp.get('unite', '')}", False, 13),
        (f"Emplacement: {val(mp.get('emplacement'))}", False, 13),
        (f"Entrepôt: {val(mp.get('entrepot'))}", False, 13),
        (f"Site: {val(mp.get('site'), 'MAKLADA')}", False, 13),
        (f"MP-{mp.get('id')}", False, 13),
    ]
    y = 20
    for texte, bold, size in lignes:
        draw.text((x_text := 250, y), texte, font=_font(bold=bold, size=size), fill="black")
        y += 28 if bold else 23
    return label


def generer_bordereau_livraison(livraison, label_w=640, label_h=400):
    """Bordereau de livraison imprimable (QR + client + lignes)."""
    qr_img = generer_qr_image(contenu_qr_livraison(livraison["id"]))
    img = Image.new("RGB", (label_w, label_h), "white")
    img.paste(qr_img.resize((180, 180)), (10, 20))
    draw = ImageDraw.Draw(img)
    x = 210
    statut = str(livraison.get("statut", "")).replace("_", " ")
    draw.text((x, 20), f"BORDEREAU {livraison.get('code', '')}", font=_font(bold=True, size=17), fill="black")
    draw.text((x, 48), f"Client: {val(livraison.get('client'))}"[:42], font=_font(size=13), fill="black")
    draw.text((x, 71), f"Date: {val(livraison.get('date_livraison'))}", font=_font(size=13), fill="black")
    draw.text((x, 94), f"Statut: {statut}", font=_font(size=13), fill="black")
    y = 215
    for lig in (livraison.get("lignes") or [])[:8]:
        qte = lig.get("quantite", "-")
        qte_str = f"{float(qte):,.0f}".replace(",", " ") if isinstance(qte, (int, float)) else str(qte)
        texte = f"{lig.get('article', '-')} | Lot {val(lig.get('lot'), '')} | x{qte_str} | {val(lig.get('entrepot'), '')}"
        draw.text((10, y), texte[:78], font=_font(size=12), fill="black")
        y += 22
    return img


def image_png_bytes(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def nom_fichier_etiquette(produit):
    article = _get(produit, "Numéro d'article")
    lot = _get(produit, "Numéro du lot", "lot")
    return f"etiquette_{article}_{lot}.png".replace("/", "-").replace(" ", "_")


def nom_fichier_etiquette_mp(mp):
    article = str(mp.get("article", "MP")).replace("/", "-").replace(" ", "_")
    lot = str(val(mp.get("lot"), "lot")).replace("/", "-").replace(" ", "_")
    return f"etiquette_MP_{article}_{lot}.png"


def nom_fichier_bordereau(livraison):
    return f"bordereau_{livraison.get('code', livraison.get('id'))}.png".replace(" ", "_")
