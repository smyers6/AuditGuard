"""Build offline app from repository root after npm ci."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
from base64 import b64encode
import openpyxl, et_xmlfile, json, subprocess

p = Path(__file__).resolve().parent
runtime = Path(
    subprocess.check_output(
        ["node", "-p", 'require.resolve("pyodide")'], text=True
    ).strip()
).parent
buf = BytesIO()
with ZipFile(buf, "w", ZIP_DEFLATED) as z:
    for folder in [
        "financial",
        "auditguard",
        "config",
        "data/financial/companies",
        Path(openpyxl.__file__).parent,
        Path(et_xmlfile.__file__).parent,
    ]:
        for f in Path(folder).rglob("*"):
            if f.suffix in (".py", ".json"):
                z.write(
                    f,
                    (
                        str(f)
                        if not f.is_absolute()
                        else str(
                            f.relative_to(
                                f.parents[len(f.parts) - len(Path(folder).parts)]
                            )
                        )
                    ),
                )
    z.write("data/synthetic.json")
    z.write(p / "bridge.py", "bridge.py")
    for f in p.glob("*.json"):
        z.write(f, f.name)
b64 = lambda b: b64encode(b).decode()
files = {
    k: b64((runtime / k).read_bytes())
    for k in ["pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
}
worker = (
    "const files="
    + json.dumps(files)
    + ";\n"
    + (runtime / "pyodide.asm.js").read_text()
    + "\n"
    + (runtime / "pyodide.js").read_text()
    + "\n"
    + (p / "worker.js").read_text().replace("ARCHIVE", b64(buf.getvalue()))
)
modules = Path("node_modules")
pdf_assets = {
    k: b64((modules / path).read_bytes())
    for k, path in {
        "lib": "pdfjs-dist/build/pdf.min.mjs",
        "worker": "pdfjs-dist/build/pdf.worker.min.mjs",
        "core": "tesseract.js-core/tesseract-core-lstm.wasm.js",
        "ocr": "tesseract.js/dist/worker.min.js",
        "eng": "@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz",
    }.items()
}
scripts = [
    modules / "tesseract.js/dist/tesseract.min.js",
    Path("node_modules/gsap/dist/gsap.min.js"),
    Path("node_modules/gsap/dist/ScrollTrigger.min.js"),
    p / "builder.js",
    p / "source.js",
    p / "report.js",
    p / "review.js",
    p / "story.js",
    p / "app.js",
]
html = (
    (p / "index.html")
    .read_text()
    .replace(
        "/*CSS*/",
        (p / "style.css").read_text()
        + (p / "editorial.css").read_text()
        + "/*"
        + Path("node_modules/@fontsource-variable/manrope/LICENSE").read_text()
        + "*/"
        + (p / "studio.css")
        .read_text()
        .replace(
            "FONTBASE64",
            b64(
                Path(
                    "node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2"
                ).read_bytes()
            ),
        ),
    )
    .replace(
        "/*JS*/",
        "const pdfFiles="
        + json.dumps(pdf_assets)
        + ";\n"
        + "\n;\n".join(f.read_text() for f in scripts),
    )
    .replace(
        "</head>",
        "<!-- Third-party notices: PDF.js, Tesseract.js, Tesseract.js Core and English trained data (Apache 2.0).\n"
        + (modules / "pdfjs-dist/LICENSE").read_text().replace("--", "- -")
        + "--></head>",
    )
    .replace("WORKER_DATA", b64(worker.encode()))
)
Path("AuditGuard.html").write_text(html)
