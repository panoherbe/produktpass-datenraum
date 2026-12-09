"""Entfernt E-Mail-Adressen der Paketautoren aus einer CycloneDX-SBOM (Komponenten, Versionen, Lizenzen, purl bleiben).

Die Paket-Metadaten im Image nennen Autoren mit Adresse; die SBOM wird öffentlich (Release, Bescheinigung), fremde
Adressen sollen dort nicht stehen. Endet mit 1, wenn danach noch eine Adresse übrig ist.
    python3 bau/sbom-ohne-mail.py <sbom.cdx.json>
"""
import json
import re
import sys

MAIL = re.compile(r"<?[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}>?")
UNBERUEHRT = {"purl", "bom-ref", "cpe", "ref", "dependsOn", "url"}  # Kennungen und Adressen, keine Personen


def reinigen(wert, schluessel=None):
    if isinstance(wert, dict):
        return {k: reinigen(v, k) for k, v in wert.items() if k != "email"}
    if isinstance(wert, list):
        return [reinigen(v, schluessel) for v in wert]
    if isinstance(wert, str) and schluessel not in UNBERUEHRT:
        return re.sub(r"\s{2,}", " ", MAIL.sub("", wert)).strip(" ,;")
    return wert


def reste(wert, schluessel=None):
    if isinstance(wert, dict):
        return sum(reste(v, k) for k, v in wert.items())
    if isinstance(wert, list):
        return sum(reste(v, schluessel) for v in wert)
    return int(isinstance(wert, str) and schluessel not in UNBERUEHRT and bool(MAIL.search(wert)))


pfad = sys.argv[1]
with open(pfad, encoding="utf-8") as f:
    vorher = json.load(f)
nachher = reinigen(vorher)
with open(pfad, "w", encoding="utf-8") as f:
    json.dump(nachher, f, ensure_ascii=False)
print(f"SBOM: {reste(vorher)} Felder mit E-Mail-Adresse vorher, {reste(nachher)} nachher, "
      f"{len(nachher.get('components', []))} Komponenten")
sys.exit(1 if reste(nachher) else 0)
