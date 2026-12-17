# Extract paragraphs and tables from a .docx as plain text (standard library only). Usage: python -B .claude\agent\tools\docx_text.py <in.docx> [out.txt]
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def para_text(p):
    parts = []
    for node in p.iter():
        if node.tag == W + "t" and node.text:
            parts.append(node.text)
        elif node.tag == W + "tab":
            parts.append("\t")
        elif node.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts)


def style_of(p):
    ppr = p.find(W + "pPr")
    if ppr is not None:
        st = ppr.find(W + "pStyle")
        if st is not None:
            return st.get(W + "val", "")
    return ""


def walk(body, out):
    for el in body:
        if el.tag == W + "p":
            t = para_text(el).strip()
            if t:
                st = style_of(el)
                prefix = "# " if st.lower().startswith("heading") or st.lower() == "title" else ""
                out.append(prefix + t)
        elif el.tag == W + "tbl":
            out.append("[TABLE]")
            for row in el.iter(W + "tr"):
                cells = []
                for tc in row.findall(W + "tc"):
                    cells.append(" ".join(para_text(p).strip() for p in tc.iter(W + "p")).strip())
                out.append("| " + " | ".join(cells) + " |")
            out.append("[/TABLE]")
        elif el.tag == W + "sdt":
            content = el.find(W + "sdtContent")
            if content is not None:
                walk(content, out)


def main():
    src = sys.argv[1]
    with zipfile.ZipFile(src) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        media = [n for n in z.namelist() if n.startswith("word/media/")]
    out = []
    walk(root.find(W + "body"), out)
    if media:
        out.append(f"[{len(media)} embedded images: {', '.join(m.split('/')[-1] for m in media)}]")
    text = "\n".join(out)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(text)
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
