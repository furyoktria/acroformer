#!/usr/bin/env python3
"""End-to-end check of `acroformer --fill`.

Runs the command line the way a user does, on the sample form, in a temporary
folder. Reads the results back with PyMuPDF and, when it is installed, with
pypdf (a second, independent PDF reader). Writes tests/e2e-report.md,
tests/e2e-report.json and tests/e2e-filled-page1.png.

Usage: python3 tests/e2e.py
"""
import json, os, shutil, subprocess, sys, tempfile, time

try:
    import pymupdf as fitz
except ImportError:
    import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(ROOT, "acroformer.py")]
FLAT = os.path.join(ROOT, "examples", "sample-form.pdf")
results, failures = [], []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)})
    if not ok:
        failures.append(name)
    print(("PASS " if ok else "FAIL ") + name + (f" - {detail}" if detail else ""), flush=True)


def run(*args):
    return subprocess.run(CLI + list(args), capture_output=True, text=True)


def read_fields(path):
    doc = fitz.open(path)
    out = {w.field_name: w.field_value for page in doc for w in page.widgets()}
    doc.close()
    return out


def ink(path, rect):
    """Count the dark pixels inside `rect` on page 1, as a viewer draws it."""
    doc = fitz.open(path)
    pix = doc[0].get_pixmap(clip=fitz.Rect(rect), dpi=150, colorspace=fitz.csGRAY)
    n = sum(1 for b in pix.samples if b < 160)
    doc.close()
    return n


work = tempfile.mkdtemp(prefix="acroformer-e2e-")
flat = shutil.copy(FLAT, os.path.join(work, "form.pdf"))
vals = os.path.join(work, "values.json")
rects = {f["name"]: f["rect"] for f in
         json.load(open(os.path.join(ROOT, "examples", "sample-form-fields.json")))}

# ---- 1. Flat form to filled form in one command: text, non-ASCII text, comb
#         date cells, numbers given as JSON numbers, and checkboxes on and off.
VALUES = {
    "p01_nama_lengkap": "Siti Nur'aini Wulandari",
    "p01_tempat_tanggal_lahir_dd": "07",
    "p01_tempat_tanggal_lahir_mm": "11",
    "p01_tempat_tanggal_lahir_yyyy": 1991,
    "p01_kode_pos": 12730,
    "p01_pekerjaan": "Apoteker",
    "p01_alamat": "Jl. Kebon Jeruk Raya No. 27, RT 004/RW 011",
    "p01_alamat_2": "Jakarta Barat",
    "p01_reguler": True,
    "p01_keluarga": False,
    "p01_lainnya": True,
    "p01_lainnya_2": "Yayasan",
}
json.dump(VALUES, open(vals, "w"))
filled = os.path.join(work, "form_filled.pdf")
r = run(flat, "--fill", vals)
check("flat form + values: exit code 0", r.returncode == 0, r.stderr.strip()[:200])
check("default output name is <input>_filled.pdf", os.path.exists(filled))
check("the flat source file is not changed",
      open(flat, "rb").read() == open(FLAT, "rb").read())

got = read_fields(filled) if os.path.exists(filled) else {}
check("all 20 fields of the sample form are present", len(got) == 20, len(got))
for name, want in VALUES.items():
    if isinstance(want, bool):
        ok = (got.get(name) not in (None, "", "Off", False)) == want
    else:
        ok = got.get(name) == str(want)
    check(f"read back {name}", ok, repr(got.get(name)))
untouched = [n for n in got if n not in VALUES]
check("fields with no value stay empty",
      all(got[n] in ("", None, "Off", False) for n in untouched),
      {n: got[n] for n in untouched if got[n] not in ("", None, "Off", False)})

# A viewer must show the values, so the field areas must have ink in them.
empty = os.path.join(work, "empty.pdf")
run(flat, "-o", empty)
for name in ("p01_nama_lengkap", "p01_kode_pos", "p01_reguler"):
    before, after = ink(empty, rects[name]), ink(filled, rects[name])
    check(f"{name} is drawn on the page", after > before + 20, f"dark pixels {before} -> {after}")
before, after = ink(empty, rects["p01_keluarga"]), ink(filled, rects["p01_keluarga"])
check("a checkbox set to false stays blank on the page", abs(after - before) <= 5,
      f"dark pixels {before} -> {after}")

try:
    from pypdf import PdfReader
    pf = PdfReader(filled).get_fields()
    check("pypdf reads the same text value", pf["p01_nama_lengkap"]["/V"] == VALUES["p01_nama_lengkap"],
          pf["p01_nama_lengkap"].get("/V"))
    check("pypdf reads the checked box as on", pf["p01_reguler"].get("/V") not in (None, "/Off"),
          pf["p01_reguler"].get("/V"))
except ImportError:
    print("SKIP pypdf checks (pypdf is not installed)")

# ---- 2. A second run on the already fillable file changes only what it names.
json.dump({"p01_reguler": False, "p01_pekerjaan": "Dosen"}, open(vals, "w"))
r = run(filled, "--fill", vals, "-o", filled)
check("fillable input, output on top of the input: exit code 0", r.returncode == 0,
      r.stderr.strip()[:200])
got2 = read_fields(filled)
check("the box is now off", got2["p01_reguler"] in ("Off", False, ""), got2["p01_reguler"])
check("the text is replaced", got2["p01_pekerjaan"] == "Dosen", got2["p01_pekerjaan"])
check("values from the first run are kept",
      got2["p01_nama_lengkap"] == VALUES["p01_nama_lengkap"] and got2["p01_kode_pos"] == "12730")
check("no temporary file is left", not os.path.exists(filled + ".tmp"))

# ---- 3. Bad values: every problem is reported, and no file is written.
bad = os.path.join(work, "bad_filled.pdf")
json.dump({
    "p01_nama_lengkp": "typo in the name",
    "p01_kode_pos": "127301",
    "p01_reguler": "yes",
    "p01_pekerjaan": True,
    "p01_alamat": "this one is fine",
}, open(vals, "w"))
r = run(flat, "--fill", vals, "-o", bad)
check("bad values: exit code 2", r.returncode == 2, r.returncode)
check("bad values: no output file", not os.path.exists(bad))
check("typo gets a suggestion", "did you mean p01_nama_lengkap?" in r.stderr, r.stderr.splitlines()[0])
check("too-long comb value is reported", "the field holds 5" in r.stderr)
check("string in a checkbox is reported", "p01_reguler: checkbox needs true or false" in r.stderr)
check("boolean in a text field is reported", "p01_pekerjaan: text field needs" in r.stderr)
check("all 4 problems are in one run", "4 problem(s)" in r.stderr, r.stderr.strip().splitlines()[-1:])

before = open(filled, "rb").read()
r = run(filled, "--fill", vals, "-o", filled)
check("bad values on a fillable input leave that file as it was",
      r.returncode == 2 and open(filled, "rb").read() == before)

json.dump(["not", "an", "object"], open(vals, "w"))
r = run(flat, "--fill", vals, "-o", bad)
check("values file that is not an object: exit code 2, no file",
      r.returncode == 2 and not os.path.exists(bad), r.stderr.strip().split(": ", 1)[-1][:80])
open(vals, "w").write("{broken")
r = run(flat, "--fill", vals, "-o", bad)
check("values file with broken JSON: exit code 2, no traceback",
      r.returncode == 2 and "Traceback" not in r.stderr, r.stderr.strip().split(": ", 1)[-1][:80])

# ---- 4. The command without --fill works as before.
r = run(flat)
check("without --fill: writes <input>_acroform.pdf with 20 empty fields",
      r.returncode == 0 and len(read_fields(os.path.join(work, "form_acroform.pdf"))) == 20)

# ---- report
json.dump(VALUES, open(vals, "w"))
run(flat, "--fill", vals, "-o", filled)
doc = fitz.open(filled)
doc[0].get_pixmap(dpi=110).save(os.path.join(HERE, "e2e-filled-page1.png"))
doc.close()
shutil.rmtree(work)

stamp = time.strftime("%Y-%m-%d %H:%M:%S %Z")
verdict = "PASS" if not failures else "FAIL"
json.dump({"when": stamp, "pymupdf": fitz.VersionBind, "result": verdict, "checks": results},
          open(os.path.join(HERE, "e2e-report.json"), "w"), indent=1)
with open(os.path.join(HERE, "e2e-report.md"), "w") as fh:
    fh.write(f"# E2E report\n\n- When: {stamp}\n- PyMuPDF: {fitz.VersionBind}\n"
             f"- Result: {verdict} ({len(results) - len(failures)}/{len(results)} checks)\n"
             f"- Page as a viewer draws it: [e2e-filled-page1.png](e2e-filled-page1.png)\n\n"
             "| check | result | detail |\n|---|---|---|\n")
    for c in results:
        detail = c["detail"].replace("|", "\\|").replace("\n", " ")
        fh.write(f"| {c['check']} | {'pass' if c['ok'] else 'FAIL'} | {detail} |\n")
print(f"\n{verdict}: {len(results) - len(failures)}/{len(results)} checks")
sys.exit(1 if failures else 0)
