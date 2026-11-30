#!/usr/bin/env python3
"""Build document_metadata.csv for a folder of German pharma product PDFs (DAM export).

One row per PDF, keyed by FilePath exactly as Data 360 stores it on Product_Documents__dlm
(`WebsiteFAQ/<file name>`). Values come from the file name (document type, language, export
date) and from the text of pages 1-2 (`pdftotext -layout`), which must already be extracted to
`<txt-dir>/<file name>.txt`.

A decisive heading on page 1 (Fachinformation, Gebrauchsinformation, ...) overrides the
document type in the file name: asset IDs are reused, so a `bvstudy` file can hold an SmPC.

The CSV is related 1:1 to the documents DMO on FilePath and its short text fields are
prepended to every chunk and used as search prefilters, so values are kept short and plain
(no ®/™), and an empty value is preferred over a guess.

--brand-marker (or BRAND_MARKER) is the brand token printed in product names ("<Substance> <BRAND>
100 mg") and used in typed DAM file names (`<brand>_<type>_<id>`). Empty disables both heuristics.
"""

import argparse
import csv
import os
import re

TYPED = {
    "patleaflet": ("Patient leaflet", "Gebrauchsinformation"),
    "patleafleteng": ("Patient leaflet", "Gebrauchsinformation"),
    "smpc": ("SmPC", "Fachinformation"),
    "probeinfo": ("Feeding tube administration", "Arzneimittelgabe über Ernährungssonde"),
    "bvstudy": ("Bioavailability study", "Bioverfügbarkeitsstudie"),
    "batchlist": ("Batch list", "Chargenauflistung"),
    "patientcard": ("Patient card", "Patientenpass"),
    "dosingcard": ("Dosing card", "Dosierungskarte"),
    "patinfosheet": ("Patient information sheet", "Patienteninformation"),
    "hcpinfosheet": ("HCP information sheet", "Fachkreisinformation"),
    "infoletter": ("Information letter", "Informationsschreiben"),
    "foldingbox": ("Packaging", "Faltschachtel"),
    "riskdisclose": ("Educational material", "Schulungsmaterial"),
    "patientdiary": ("Educational material", "Patiententagebuch"),
    "orderformtrainmat": ("Educational material", "Bestellformular Schulungsmaterial"),
    "repformpregnancy": ("Reporting form", "Meldeformular"),
    "adveventsrepform": ("Reporting form", "Meldeformular"),
    "dataprotectdecl": ("Other", "Datenschutzerklärung"),
    "prodinfoacclmiv": ("Product information", "Produktinformation"),
}
TYPED_PREFIX = {
    "checklist": ("Checklist", "Checkliste"),
    "guide": ("Educational material", "Schulungsmaterial"),
}
TEXT_RULES = [
    (r"Infopanel|die-cut|LAETUS|Artwork creator|^\s*FRONT\b", ("Packaging artwork", "Packmittel")),
    (r"Gebrauchsinformation", ("Patient leaflet", "Gebrauchsinformation")),
    (r"Fachinformation|BEZEICHNUNG DES ARZNEIMITTELS|Zusammenfassung der Merkmale", ("SmPC", "Fachinformation")),
    (r"Bioverfügbarkeit|BIOVERFÜGBARKEIT", ("Bioavailability study", "Bioverfügbarkeitsstudie")),
    (r"Ernährungssonde|Sondenapplikation", ("Feeding tube administration", "Arzneimittelgabe über Ernährungssonde")),
    (r"Chargenauflistung", ("Batch list", "Chargenauflistung")),
    (r"Leitfaden|Schulungsmaterial|Patientenpass", ("Educational material", "Schulungsmaterial")),
]
NAME = re.compile(r"\$Asset-(?P<date>\d{4}-\d{2}-\d{2})_[\d.]+__(?P<doc>.+?)\.pdf$")
_NUM = r"\d+(?:[.,]\d+)?"
_UNIT = r"(?:mg|µg|μg|Mikrogramm|g|ml|I\.E\.|IE|%|Mio\.)"
STRENGTH = re.compile(rf"{_NUM}\s?{_UNIT}(?:\s?/\s?(?:{_NUM}\s?)?{_UNIT})*(?![\w])")
HEADER_RULES = [
    (r"^\s*Fachinformation\b|BEZEICHNUNG DES ARZNEIMITTELS", ("SmPC", "Fachinformation")),
    (r"Gebrauchsinformation", ("Patient leaflet", "Gebrauchsinformation")),
    (r"Bioverfügbarkeit", ("Bioavailability study", "Bioverfügbarkeitsstudie")),
    (r"Ernährungssonde", ("Feeding tube administration", "Arzneimittelgabe über Ernährungssonde")),
    (r"Chargenauflistung", ("Batch list", "Chargenauflistung")),
]
ALL_CAPS = re.compile(r"^[A-ZÄÖÜ\s]{6,}$")
NOT_A_SUBSTANCE = re.compile(
    r"\d|®|Lesen Sie|Packungsbeilage|\b(?:Zur|Für|für|zur|bei|Anwendung|Erwachsene|Kinder|"
    r"Konzentrat|Pulver|Lösung|Tabletten|Kapseln|Herstellung|Insgesamt|Infusion|Injektion|Suspension|"
    r"Granulat|Creme|Salbe|Gel|Spray|Tropfen|Zäpfchen|Pflaster|Information|Patient)\b"
    r"|tabletten|kapseln|Arzneimittel|Präparat|information|lösung|Fachpersonal|Angaben|^[A-Z]\)",
    re.I,
)
BRAND = os.environ.get("BRAND_MARKER", "")
DATE_DE = re.compile(r"(?:Stand(?: der Information)?:|überarbeitet im)\s*([A-ZÄÖÜa-zäöü]+ \d{4}|\d{2}/\d{4}|\d{1,2}\.\d{1,2}\.\d{4})")


def clean(text):
    text = re.sub(r"[®™]", "", text)
    text = re.sub(r"\s+", " ", text).strip(" ,;:-–")
    return text[:90]


def columns(line):
    return [c.strip() for c in re.split(r"\s{2,}", line.strip()) if c.strip()]


def product_name(lines):
    return " ".join(_product_name(lines).split()[:8])


def plausible(name):
    return bool(name) and not re.match(
        r"[a-zäöü•\-–(]|\d+\.\s|(?:Die|Der|Das|Diese[rs]?|Ein|Eine|Wenn|Bitte|Lesen|Anwendung|Fragen|Ihr|Sie|Bei|Nach|Vor)\b",
        name,
    )


def _product_name(lines):
    batch = re.search(r"Ausnahmegenehmigung.*?für\s+(.+?)\s*\(PZN", " ".join(lines[:30]))
    if batch:
        return clean(batch.group(1))
    for line in lines[:15]:
        match = re.search(r"Productname:\s+(.+)", line)
        if match:
            return clean(columns(match.group(1))[0])
    for i, line in enumerate(lines[:6]):
        if re.match(r"\s*Gebrauchsinformation", line, re.I) and i + 1 < len(lines):
            following = [clean(columns(l)[0]) for l in lines[i + 1:i + 4] if columns(l)]
            marked = [c for c, l in zip(following, lines[i + 1:i + 4]) if "®" in l and plausible(c)]
            if marked:
                return marked[0]
            if following and plausible(following[0]) and len(following[0].split()) <= 8:
                return following[0]
    for i, line in enumerate(lines[:12]):
        if re.search(r"Bioverfügbarkeit von", line) and i + 1 < len(lines):
            candidate = clean(columns(lines[i + 1])[0])
            if plausible(candidate):
                return candidate
    for line in lines[:25]:
        for col in columns(line):
            marked = BRAND and re.search(rf"[a-z]{re.escape(BRAND)}|\b{re.escape(BRAND)}\b(?! AG)", col)
            if ("®" in col or marked) and plausible(clean(col)):
                return clean(col)
    return ""


def brand(product):
    tokens = product.split()
    for i, token in enumerate(tokens):
        if BRAND and BRAND in token:
            return " ".join(tokens[:i + 1])
    head = []
    for token in tokens:
        if re.search(r"\d", token):
            break
        head.append(token)
    return " ".join(head[:3])


def not_a_substance(value):
    return bool(ALL_CAPS.match(value) or NOT_A_SUBSTANCE.search(value) or not plausible(value))


def active_substance(lines, product):
    text = "\n".join(lines[:40])
    match = re.search(r"Wirkstoffe?:\s*([^\n]+)", text)
    if match:
        value = clean(columns(match.group(1))[0])
        return "" if not_a_substance(value) else value
    for i, line in enumerate(lines[:12]):
        if product and clean(columns(line)[0]) == product:
            for nxt in lines[i + 1:i + 3]:
                first = clean(columns(nxt)[0]) if columns(nxt) else ""
                if first and not not_a_substance(first) and len(first.split()) <= 6:
                    return first
    return ""


def document_type(doc, text):
    header = "\n".join([l for l in text.splitlines() if l.strip()][:8])
    for pattern, value in HEADER_RULES:
        if re.search(pattern, header, re.M | re.I):
            return value
    match = BRAND and re.match(rf"{re.escape(BRAND.lower())}_([a-z]+)_\d", doc)
    if match:
        key = match.group(1)
        if key in TYPED:
            return TYPED[key]
        for prefix, value in TYPED_PREFIX.items():
            if key.startswith(prefix):
                return value
    head = "\n".join(text.splitlines()[:60])
    for pattern, value in TEXT_RULES:
        if re.search(pattern, head, re.M):
            return value
    if not text.strip():
        return ("Unknown (no text layer)", "Unbekannt")
    return ("Other", "Sonstiges")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf-dir", required=True)
    parser.add_argument("--txt-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--folder", default="WebsiteFAQ")
    parser.add_argument("--brand-marker", default=None, help="brand token in product and file names (default: $BRAND_MARKER)")
    args = parser.parse_args()
    global BRAND
    if args.brand_marker is not None:
        BRAND = args.brand_marker

    rows = []
    for name in sorted(os.listdir(args.pdf_dir)):
        if not name.endswith(".pdf"):
            continue
        txt = os.path.join(args.txt_dir, name + ".txt")
        text = open(txt, encoding="utf-8", errors="ignore").read() if os.path.exists(txt) else ""
        lines = [l for l in text.splitlines() if l.strip()]
        match = NAME.search(name)
        doc = match.group("doc") if match else name[:-4]
        doc_type, doc_type_de = document_type(doc, text)
        product = product_name(lines)
        revision = DATE_DE.search(text)
        language = "en" if doc.endswith("eng") or "_doc_en" in doc else "de-DE"
        rows.append({
            "FilePath": f"{args.folder}/{name}",
            "ProductName": product,
            "Brand": brand(product),
            "Strength": clean(STRENGTH.search(product).group(0)) if STRENGTH.search(product) else "",
            "ActiveSubstance": active_substance(lines, product),
            "DocumentType": doc_type,
            "DocumentTypeDE": doc_type_de,
            "Language": language,
            "ExportDate": match.group("date") if match else "",
            "RevisionDate": clean(revision.group(1)) if revision else "",
            "AssetId": (re.search(r"(\d{6,})", doc) or [None, ""])[1] if match else "",
            "ChunkContext": clean(f"{product} - {doc_type_de}" if product else doc_type_de),
        })

    with open(args.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows -> {args.out}")


if __name__ == "__main__":
    raise SystemExit(main())
