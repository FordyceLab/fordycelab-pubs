"""Minimal xlsx reader (stdlib only). sheets(path) -> {name: [[cell,...],...]}"""
import re, sys, zipfile
import xml.etree.ElementTree as ET
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main", "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
def col(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0): n = n * 26 + ord(ch) - 64
    return n - 1
def sheets(path):
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sh in wb.find("m:sheets", NS):
        t = rels[sh.get("{%s}id" % NS["r"])]
        t = t.lstrip("/") if t.startswith("/") else "xl/" + t
        rows = []
        for row in ET.fromstring(z.read(t)).iter("{%s}row" % NS["m"]):
            cells = []
            for c in row.findall("m:c", NS):
                i = col(c.get("r")); v = c.find("m:v", NS); ty = c.get("t")
                if ty == "s" and v is not None: val = ss[int(v.text)]
                elif ty == "inlineStr": val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                else: val = v.text if v is not None else ""
                while len(cells) <= i: cells.append("")
                cells[i] = val
            rows.append(cells)
        out[sh.get("name")] = rows
    return out
if __name__ == "__main__":
    for p in sys.argv[1:]:
        for name, rows in sheets(p).items():
            print("=== %s | sheet %r | %d rows" % (p.split("/")[-1], name, len(rows)))
            for r in rows[:4]: print("   ", [str(x)[:28] for x in r[:16]])
