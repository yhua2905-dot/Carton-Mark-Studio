from xml.sax.saxutils import escape

def make_svg(page: dict, elements: list[dict] | None = None) -> str:
    width = float(page.get("width", 595))
    height = float(page.get("height", 842))
    items = elements if elements is not None else page.get("elements", [])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}pt" height="{height}pt" viewBox="0 0 {width} {height}">']
    out.append('<title>CartonMark Studio editable vector output</title>')
    for e in items:
        typ=e.get("type")
        if typ=="text":
            content=escape(str(e.get("content","")))
            x=float(e.get("x",0)); y=float(e.get("y",0))
            size=float(e.get("font_size",12))
            family=escape(str(e.get("font_family") or "Arial").split(",")[0])
            weight="bold" if e.get("bold") else "normal"
            style="italic" if e.get("italic") else "normal"
            anchor={"left":"start","center":"middle","right":"end"}.get(e.get("alignment"),"start")
            transform=""
            rotation=float(e.get("rotation",0) or 0)
            if rotation: transform=f' transform="rotate({rotation} {x} {y})"'
            out.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" font-style="{style}" text-anchor="{anchor}" fill="#000000"{transform}>{content}</text>')
        elif typ=="line":
            out.append(f'<line x1="{e.get("x1",0)}" y1="{e.get("y1",0)}" x2="{e.get("x2",0)}" y2="{e.get("y2",0)}" stroke="{e.get("stroke","#000")}" stroke-width="{e.get("stroke_width",0.7)}"/>')
        elif typ=="rect":
            out.append(f'<rect x="{e.get("x",0)}" y="{e.get("y",0)}" width="{e.get("width",0)}" height="{e.get("height",0)}" fill="{e.get("fill","none")}" stroke="{e.get("stroke","#000")}" stroke-width="{e.get("stroke_width",0.7)}"/>')
    out.append("</svg>")
    return "\n".join(out)
