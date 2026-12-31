from __future__ import annotations
from pathlib import Path
from typing import Any
import shutil, subprocess, tempfile, re

SUPPORTED = {".doc", ".docx", ".xls", ".xlsx", ".pdf", ".jpg", ".jpeg", ".png"}

def _font_size(span: dict) -> float:
    try:
        return max(6.0, min(float(span.get("size", 12)), 200.0))
    except Exception:
        return 12.0

def _pdf_elements(pdf_path: Path, source_name: str) -> dict[str, Any]:
    import fitz
    doc = fitz.open(pdf_path)
    pages = []
    for page_no, page in enumerate(doc, 1):
        data = page.get_text("dict")
        elements = []
        for block in data.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    content = span.get("text", "")
                    if not content.strip():
                        continue
                    x0, y0, x1, y1 = span.get("bbox", (0, 0, 0, 0))
                    elements.append({
                        "id": f"p{page_no}-e{len(elements)+1}",
                        "type": "text", "content": content,
                        "x": round(x0, 2), "y": round(y1, 2),
                        "font_size": round(_font_size(span), 2),
                        "font_family": span.get("font", "Arial"),
                        "bold": bool(int(span.get("flags", 0)) & 16),
                        "italic": bool(int(span.get("flags", 0)) & 2),
                        "rotation": 0, "page": page_no,
                        "source": source_name, "confidence": 1.0,
                        "bbox": [round(x0,2), round(y0,2), round(x1,2), round(y1,2)],
                        "origin": "native"
                    })
        # Retain basic vector lines/rectangles; raster images are deliberately not embedded.
        drawings = page.get_drawings()
        for d in drawings:
            for item in d.get("items", []):
                kind = item[0]
                if kind == "l":
                    p1, p2 = item[1], item[2]
                    elements.append({"id":f"p{page_no}-g{len(elements)+1}","type":"line",
                        "x1":round(p1.x,2),"y1":round(p1.y,2),"x2":round(p2.x,2),"y2":round(p2.y,2),
                        "stroke":"#000000","stroke_width":0.7,"page":page_no,"source":source_name})
                elif kind == "re":
                    r = item[1]
                    elements.append({"id":f"p{page_no}-g{len(elements)+1}","type":"rect",
                        "x":round(r.x0,2),"y":round(r.y0,2),"width":round(r.width,2),"height":round(r.height,2),
                        "stroke":"#000000","stroke_width":0.7,"fill":"none","page":page_no,"source":source_name})
        pages.append({"page":page_no,"width":round(page.rect.width,2),"height":round(page.rect.height,2),"elements":elements})
    return {"pages": pages, "warnings": []}

def _libreoffice_pdf(path: Path, workdir: Path) -> Path | None:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return None
    outdir = workdir / "converted"
    outdir.mkdir(exist_ok=True)
    try:
        subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(path)],
                       check=True, capture_output=True, timeout=90)
        candidate = outdir / (path.stem + ".pdf")
        return candidate if candidate.exists() else None
    except Exception:
        return None

def _docx_fallback(path: Path) -> dict:
    from docx import Document
    doc = Document(path)
    lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if t: lines.append(t)
    for table in doc.tables:
        for row in table.rows:
            lines.append(" | ".join(c.text.replace("\n", " / ").strip() for c in row.cells))
    elements = []
    y = 24
    for i, line in enumerate(lines):
        elements.append({"id":f"e{i+1}","type":"text","content":line,"x":24,"y":y,
                         "font_size":12,"font_family":"Arial","page":1,"source":path.name,
                         "confidence":1.0,"origin":"native-approx"})
        y += 20
    return {"pages":[{"page":1,"width":595,"height":max(842,y+24),"elements":elements}],
            "warnings":["LibreOffice 未安装，DOCX 使用顺序布局近似恢复；建议安装 LibreOffice 以获得更准确的页面坐标。"]}

def _xlsx_fallback(path: Path) -> dict:
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    pages, page_no = [], 0
    for ws in wb.worksheets:
        page_no += 1
        elements = []
        for row in ws.iter_rows():
            vals = [(c.coordinate, c.value) for c in row if c.value is not None]
            for coord, value in vals:
                c = ws[coord]
                elements.append({"id":f"{ws.title}-{coord}","type":"text","content":str(value),
                    "x":max(12,(c.column-1)*90+12),"y":max(18,(c.row-1)*24+18),
                    "font_size":11,"font_family":"Arial","page":page_no,"source":path.name,
                    "confidence":1.0,"origin":"cell-approx","cell":coord})
        pages.append({"page":page_no,"width":max(595, ws.max_column*90+24),
                      "height":max(842, ws.max_row*24+24),"elements":elements})
    return {"pages":pages,"warnings":["LibreOffice 未安装，XLSX 按单元格位置近似恢复；打印缩放、分页和页面布局可能与原文件不同。"]}

def _ocr_image(image_path: Path, source_name: str) -> dict:
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(image_path).convert("RGB")
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, config="--psm 11")
        elements = []
        for i, text in enumerate(data["text"]):
            text = (text or "").strip()
            try: conf = float(data["conf"][i]) / 100
            except Exception: conf = 0
            if not text or conf < 0: continue
            x, y, w, h = (int(data[k][i]) for k in ("left","top","width","height"))
            elements.append({"id":f"ocr-{i+1}","type":"text","content":text,
                "x":x,"y":y+h,"font_size":max(8, round(h*0.8,1)),"font_family":"Arial",
                "page":1,"source":source_name,"confidence":round(conf,3),
                "bbox":[x,y,x+w,y+h],"origin":"ocr"})
        return {"pages":[{"page":1,"width":img.width,"height":img.height,"elements":elements}],
                "warnings":[] if elements else ["OCR 未识别到文字。"]}
    except Exception as e:
        return {"pages":[],"warnings":[
            "图片 OCR 尚未就绪。请安装 Tesseract OCR，并将其加入 Windows PATH。",
            f"技术信息：{type(e).__name__}: {e}"
        ]}

def parse_file(path: Path) -> dict[str, Any]:
    ext = path.suffix.lower()
    if ext not in SUPPORTED:
        return {"filename":path.name,"pages":[],"warnings":[f"暂不支持 {ext} 格式。"]}
    with tempfile.TemporaryDirectory(prefix="cartonmark_") as td:
        workdir = Path(td)
        if ext == ".pdf":
            result = _pdf_elements(path, path.name)
            if not any(e["type"]=="text" for p in result["pages"] for e in p["elements"]):
                import fitz
                doc = fitz.open(path)
                all_pages=[]
                for n, page in enumerate(doc,1):
                    pix=page.get_pixmap(matrix=fitz.Matrix(2,2), alpha=False)
                    img_path=workdir/f"page_{n}.png"; pix.save(img_path)
                    ocr=_ocr_image(img_path,path.name)
                    if ocr["pages"]:
                        pg=ocr["pages"][0]
                        pg["page"]=n; pg["width"]=page.rect.width; pg["height"]=page.rect.height
                        scale=2
                        for e in pg["elements"]:
                            e["x"]/=scale; e["y"]/=scale; e["font_size"]/=scale
                            if "bbox" in e: e["bbox"]=[v/scale for v in e["bbox"]]
                        all_pages.append(pg)
                result["pages"]=all_pages
                result["warnings"].extend(["PDF 无可提取文本层，已尝试 OCR。"])
            return {"filename":path.name,**result}
        if ext in {".doc",".docx",".xls",".xlsx"}:
            pdf = _libreoffice_pdf(path, workdir)
            if pdf:
                result = _pdf_elements(pdf, path.name)
                result["warnings"].append("页面坐标由 LibreOffice 转换结果恢复；复杂字体或分页可能存在差异。")
                return {"filename":path.name,**result}
            if ext in {".docx"}: result = _docx_fallback(path)
            elif ext in {".xlsx"}: result = _xlsx_fallback(path)
            else:
                result={"pages":[],"warnings":["旧版 DOC/XLS 文件需要安装 LibreOffice 才能进行版面转换。"]}
            return {"filename":path.name,**result}
        result = _ocr_image(path,path.name)
        return {"filename":path.name,**result}
