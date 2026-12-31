from pathlib import Path
import sys
from uuid import uuid4
import json, re
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .parsers import parse_file, SUPPORTED
from .svg_export import make_svg

if getattr(sys, "frozen", False):
    BASE=Path(sys._MEIPASS)
    RUNTIME=Path(sys.executable).resolve().parent
else:
    BASE=Path(__file__).resolve().parent.parent
    RUNTIME=BASE
UPLOADS=RUNTIME/"work"; UPLOADS.mkdir(exist_ok=True)
app=FastAPI(title="CartonMark Studio V1.0", version="1.0.0")
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")

@app.get("/",response_class=HTMLResponse)
def home():
    return (BASE/"static"/"index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status":"ok","product":"CartonMark Studio","version":"1.0.0"}

@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...)):
    results=[]
    for f in files:
        name=Path(f.filename or "upload").name
        ext=Path(name).suffix.lower()
        if ext not in SUPPORTED:
            results.append({"filename":name,"pages":[],"warnings":[f"不支持的文件格式：{ext}"]})
            continue
        data=await f.read()
        if len(data)>50*1024*1024:
            results.append({"filename":name,"pages":[],"warnings":["单个文件超过 50MB，已跳过。"]})
            continue
        safe=f"{uuid4().hex}_{name}"
        path=UPLOADS/safe
        path.write_bytes(data)
        try:
            result=parse_file(path)
            result["document_id"]=uuid4().hex
            results.append(result)
        except Exception as e:
            results.append({"filename":name,"pages":[],"warnings":[f"解析失败：{type(e).__name__}: {e}"]})
        finally:
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass
    return {"documents":results}

class ExportRequest(BaseModel):
    page: dict
    elements: list[dict]

@app.post("/api/export-svg")
def export_svg(req: ExportRequest):
    try:
        svg=make_svg(req.page,req.elements)
        return Response(content=svg,media_type="image/svg+xml",
                        headers={"Content-Disposition":'attachment; filename="cartonmark.svg"'})
    except Exception as e:
        raise HTTPException(400,str(e))
