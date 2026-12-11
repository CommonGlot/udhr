"""UDHR OHCHR PDFs, OCR with dots.ocr (open model, vLLM, one GPU) (2026-12-06).
Usage: python ocr_dots.py PDF_DIR LIST.txt OUT_DIR
Renders each page at 200 dpi (pypdfium2) to OUT_DIR/img/<slug>/p-N.png and writes OUT_DIR/dots/<slug>.txt with
"=== page N" before each page's text. The prompt asks for plain text only (no layout JSON)."""
import os, sys
import pypdfium2 as pdfium
from vllm import LLM, SamplingParams

PDF, LIST, OUT = sys.argv[1:4]
slugs = [l.strip()[:-4] for l in open(LIST) if l.strip()]
os.makedirs(f"{OUT}/dots", exist_ok=True)
items = []
for s in slugs:
    d = f"{OUT}/img/{s}"; os.makedirs(d, exist_ok=True)
    pdf = pdfium.PdfDocument(f"{PDF}/{s}.pdf")
    for i in range(len(pdf)):
        p = f"{d}/p-{i + 1}.png"
        if not os.path.exists(p):
            pdf[i].render(scale=200 / 72).to_pil().convert("RGB").save(p)
        items.append((s, i + 1, p))
print("pages", len(items), flush=True)
llm = LLM(model="rednote-hilab/dots.ocr", trust_remote_code=True, max_model_len=16384, gpu_memory_utilization=0.9,
          limit_mm_per_prompt={"image": 1}, allowed_local_media_path=os.path.abspath(OUT))
prompt = ("Extract the text content from this image. Output only the text, exactly as printed, in reading order, "
          "one paragraph per line; keep the original script, spelling and punctuation; do not translate.")
msgs = [[{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "file://" + os.path.abspath(p)}},
                                       {"type": "text", "text": prompt}]}] for _, _, p in items]
outs = llm.chat(msgs, SamplingParams(temperature=0, max_tokens=8192, repetition_penalty=1.05),
                chat_template_kwargs=None)
res = {}
for (s, n, _), o in zip(items, outs):
    res.setdefault(s, []).append(f"=== page {n}\n{o.outputs[0].text.strip()}\n")
for s, pages in res.items():
    open(f"{OUT}/dots/{s}.txt", "w", encoding="utf-8").write("".join(pages))
print("DOTS_DONE", len(res), flush=True)
