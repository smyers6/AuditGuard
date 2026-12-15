"""Build offline app from repository root after npm install pyodide@0.27.7."""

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
html = (
    (p / "index.html")
    .read_text()
    .replace("/*CSS*/", (p / "style.css").read_text())
    .replace("/*JS*/", (p / "app.js").read_text())
    .replace("WORKER_DATA", b64(worker.encode()))
)
Path("AuditGuard.html").write_text(html)
