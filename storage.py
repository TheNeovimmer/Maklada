"""Stockage objet Neon (S3-compatible) pour les fichiers générés (planches PDF).

Variables lues : AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_ENDPOINT_URL_S3,
AWS_REGION (écrites dans .env.local par `neon deploy`, ou dans les secrets
Streamlit Cloud). Bucket : NEON_STORAGE_BUCKET (défaut « uploads »).
Sans ces variables, le stockage est simplement désactivé.
"""
import os
from datetime import datetime, timezone

BUCKET_DEFAUT = "uploads"
VARIABLES = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_ENDPOINT_URL_S3", "AWS_REGION")


def _valeur(nom):
    val = os.environ.get(nom)
    if val:
        return val
    try:
        import streamlit as st

        val = st.secrets.get(nom)  # type: ignore[attr-defined]
        if val:
            return str(val)
    except Exception:
        pass
    return None


def bucket():
    return _valeur("NEON_STORAGE_BUCKET") or BUCKET_DEFAUT


def configure():
    """(bucket, client S3) si les variables Neon sont présentes, sinon None."""
    if not all(_valeur(n) for n in VARIABLES):
        return None
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        return None
    client = boto3.client(
        "s3",
        endpoint_url=_valeur("AWS_ENDPOINT_URL_S3"),
        region_name=_valeur("AWS_REGION"),
        aws_access_key_id=_valeur("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=_valeur("AWS_SECRET_ACCESS_KEY"),
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )
    return bucket(), client


def deposer(contenu, nom_fichier, content_type):
    """Dépose un fichier sous exports/<horodatage>-<nom>. Retourne (bucket, clé) ou None."""
    conf = configure()
    if conf is None:
        return None
    bucket_name, client = conf
    horodatage = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cle = f"exports/{horodatage}-{nom_fichier}"
    client.put_object(Bucket=bucket_name, Key=cle, Body=contenu, ContentType=content_type)
    return bucket_name, cle


def lien_telechargement(bucket_name, cle, expiration=3600):
    """URL présignée (1 h par défaut) pour télécharger un objet du bucket privé."""
    _, client = configure()
    return client.generate_presigned_url(
        "get_object", Params={"Bucket": bucket_name, "Key": cle}, ExpiresIn=expiration
    )
