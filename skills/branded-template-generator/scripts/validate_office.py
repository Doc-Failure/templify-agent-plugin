"""Validate the final local Office file before delivery or a Templify upload."""
import argparse
import hashlib
import json
import posixpath
import re
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

MAIN_PARTS = {
    ".docx": "word/document.xml",
    ".pptx": "ppt/presentation.xml",
    ".xlsx": "xl/workbook.xml",
}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
TOKEN = re.compile(r"\{\{([a-z][a-z0-9_-]{0,63})\}\}")


def validate(filename, require_cover, expected_images, manifest=None, required_digests=()):
    main = MAIN_PARTS[filename.suffix.lower()]
    tokens = set()
    image_refs = []
    relationships = {}
    seen_cover = False
    with ZipFile(filename) as archive:
        entries = archive.infolist()
        names = {entry.filename for entry in entries}
        if len(entries) != len(names) or len(names) > 12000 or sum(item.file_size for item in entries) > 160 * 1024**2:
            raise ValueError("Invalid or oversized Office package")
        if not {main, "[Content_Types].xml", "_rels/.rels"} <= names or archive.testzip():
            raise ValueError("Office package is incomplete or corrupt")
        for part in sorted(names):
            if not part.endswith((".xml", ".rels")):
                continue
            root = ET.fromstring(archive.read(part))
            if part.endswith(".rels"):
                owner = "" if part == "_rels/.rels" else part.replace("/_rels/", "/")[:-5]
                for rel in root:
                    if rel.get("TargetMode") != "External":
                        target = unquote(rel.get("Target", ""))
                        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(owner), target)).lstrip("/")
                        relationships[owner, rel.get("Id")] = resolved
                continue
            for el in root.iter():
                if el.tag.endswith(("}blip", "}imagedata")):
                    ref = el.get(R + "embed") or el.get(R + "id")
                    if ref:
                        image_refs.append((part, ref))
                if manifest:
                    # Run fragments are forbidden by the personalization contract.
                    for value in [el.text or "", *el.attrib.values()]:
                        if "{{" in TOKEN.sub("", value) or "}}" in TOKEN.sub("", value):
                            raise ValueError("Malformed or split template placeholder")
                        tokens.update(TOKEN.findall(value))
            if part == main and require_cover:
                before = after = False
                boundary = False
                for el in root.iter():
                    if el.tag == W + "t" and (el.text or "").strip():
                        if boundary:
                            after = True
                        else:
                            before = True
                    elif before and (
                        (el.tag == W + "br" and el.get(W + "type") == "page")
                        or (el.tag == W + "pageBreakBefore" and el.get(W + "val") not in ("0", "false", "off"))
                    ):
                        boundary = True
                    elif before and el.tag == W + "sectPr":
                        kind = el.find(W + "type")
                        if kind is None or kind.get(W + "val") in ("nextPage", "evenPage", "oddPage"):
                            boundary = True
                seen_cover = before and after
        if main not in [value for (owner, _), value in relationships.items() if not owner]:
            raise ValueError("Missing Office document relationship")
        image_parts = {relationships.get(ref) for ref in image_refs}
        if not image_parts <= names:
            raise ValueError("An embedded image is missing")
        if required_digests:
            present = {hashlib.sha256(archive.read(part)).hexdigest() for part in image_parts}
            if not set(required_digests) <= present:
                raise ValueError("A selected brand asset is absent or differs from its source digest")
    if len(image_refs) < expected_images:
        raise ValueError("Fewer embedded image placements than the brief requires")
    if require_cover and not seen_cover:
        raise ValueError("Missing cover text, explicit page boundary, or body text")
    if manifest:
        fields = [field["placeholder"] for field in json.loads(manifest.read_text())["fields"]]
        if len(fields) != len(set(fields)) or tokens != set(fields):
            raise ValueError("Placeholder and manifest fields differ")
    return {"sha256": hashlib.sha256(filename.read_bytes()).hexdigest(),
            "imagePlacements": len(image_refs), "coverBreakChecked": require_cover,
            "visualLayout": "requires separate render inspection"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--no-cover", action="store_true", help="The user explicitly waived the DOCX cover")
    parser.add_argument("--expected-images", type=int, default=0)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--asset-sha256", action="append", default=[], help="Digest of a selected PNG to verify inside the document")
    args = parser.parse_args()
    print(json.dumps(validate(args.file, args.file.suffix.lower() == ".docx" and not args.no_cover,
                              args.expected_images, args.manifest, args.asset_sha256)))
