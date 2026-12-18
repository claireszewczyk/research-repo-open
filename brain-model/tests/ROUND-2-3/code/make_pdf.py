"""Render docs/06_results.md (+ verdict, figures) to results PDF with headless Chromium."""
import sys, os, re, markdown
import subprocess
root = sys.argv[1]; out = sys.argv[2]
parts = [open(f"{root}/docs/{f}").read() for f in ["07_verdict.md", "06_results.md", "12_round3_verdict.md", "11_round3_results.md"]]
md = "\n\n".join(parts)
md = re.sub(r"\(\.\./figures/", f"(file://{root}/figures/", md)
html = markdown.markdown(md, extensions=["tables", "fenced_code"])
css = """body{font-family:Georgia,serif;max-width:760px;margin:24px auto;font-size:11pt;line-height:1.45;color:#111}
table{border-collapse:collapse;font-size:8.5pt;margin:8px 0}td,th{border:1px solid #bbb;padding:3px 5px;vertical-align:top}
th{background:#f0f0f0}img{max-width:100%}h1{font-size:18pt}h2{font-size:14pt;margin-top:20px}code{font-size:9pt}"""
page = f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{html}</body></html>"
tmp = f"{root}/results/_report.html"; open(tmp, "w").write(page)
js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
      f"await p.goto('file://{tmp}');await p.waitForTimeout(500);await p.pdf({{path:'{out}',format:'A4',"
      "margin:{top:'15mm',bottom:'15mm',left:'12mm',right:'12mm'}});await b.close();})();")
subprocess.run(["node", "-e", js], check=True, cwd="/tmp")
os.remove(tmp); print("pdf", out)
