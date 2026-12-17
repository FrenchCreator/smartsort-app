import os
import re
import zipfile
import shutil
import hashlib
from datetime import datetime
from flask import Flask, render_template, request, send_file
from werkzeug.utils import secure_filename
from pypdf import PdfReader

app = Flask(__name__)

UPLOAD_FOLDER = "temp_uploads"
SORTED_FOLDER = "temp_sorted"

def calcul_hash(filepath):
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            h.update(chunk)
    return h.hexdigest()

@app.route("/")
def index():
    return render_template("mobile.html")

@app.route("/trier-mobile", methods=["POST"])
def trier_mobile():
    fichiers = request.files.getlist("fichiers")
    mode = request.form.get("mode", "photos")

    if not fichiers or fichiers[0].filename == "":
        return "Aucun fichier sélectionné", 400

    for folder in [UPLOAD_FOLDER, SORTED_FOLDER]:
        if os.path.exists(folder):
            shutil.rmtree(folder)
        os.makedirs(folder)

    empreintes = {}
    for fichier in fichiers:
        nom = secure_filename(fichier.filename)
        chemin_temp = os.path.join(UPLOAD_FOLDER, nom)
        fichier.save(chemin_temp)
        _, ext = os.path.splitext(nom)
        ext = ext.lower()

        # Option Doublons
        if mode == "doublons":
            h = calcul_hash(chemin_temp)
            if h in empreintes:
                dossier = "Doublons_A_Supprimer"
            else:
                empreintes[h] = nom
                dossier = "Fichiers_Uniques"
        # Option Photos & Captures
        elif mode == "photos":
            if "screenshot" in nom.lower() or "capture" in nom.lower():
                dossier = "Captures_Ecran"
            elif ext in [".jpg", ".jpeg", ".png", ".heic", ".webp"]:
                dossier = "Photos_Galerie"
            elif ext in [".mp4", ".mov"]:
                dossier = "Videos"
            else:
                dossier = "Autres_Documents"
        # Option PDF / Cours
        else:
            dossier = "PDF_Tries" if ext == ".pdf" else "Autres"

        dest = os.path.join(SORTED_FOLDER, dossier)
        os.makedirs(dest, exist_ok=True)
        shutil.move(chemin_temp, os.path.join(dest, nom))

    zip_path = "SmartSort_Mobile.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(SORTED_FOLDER):
            for file in files:
                complet = os.path.join(root, file)
                dans_zip = os.path.relpath(complet, SORTED_FOLDER)
                zipf.write(complet, dans_zip)

    return send_file(zip_path, as_attachment=True)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
