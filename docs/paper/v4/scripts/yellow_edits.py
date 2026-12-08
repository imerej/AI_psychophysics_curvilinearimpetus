# v4: replay the LaTeX edits (paperv3/log.json) on the v3 clean Word copy, new text highlighted yellow, old text removed.
import json, re, copy
exec(open("rev.py").read())
PV = "../paperv3"

def set_blue(run, strike=False):          # yellow highlight instead of blue shading
    r = rpr(run)
    for s in r.findall(q(W, "shd")): r.remove(s)
    h = etree.Element(q(W, "highlight")); h.set(q(W, "val"), "yellow"); ins_ordered(r, h, RORDER)

def strike_runs(ts):                      # deletions are removed, not struck
    for t in ts:
        t.text = ""

tree = etree.parse("document.urev2clean.xml"); root = tree.getroot(); body = root.find(q(W, "body"))
def PS(): return list(body.iter(q(W, "p")))

def conv(s):
    def m(x):
        y = x.group(1)
        for a, b in [(r"\rho", "ρ"), (r"\kappa", "κ"), (r"\textless", "<"), (r"\frac", "")]: y = y.replace(a, b)
        y = re.sub(r"10\^\{-12\}", "10⁻¹²", y)
        y = y.replace("{", "").replace("}", "").replace(" ", "").replace("-", "−")
        return y
    s = re.sub(r"\\\((.*?)\\\)", m, s)
    for a, b in [(r"\%", "%"), ("{[}", "["), ("{]}", "]"), ("``", "“"), ("''", "”"), ("---", "—"), ("--", "–"),
                 (r"\textless", "<"), (r"\_", "_"), ("$-$", "−"), ("$>$", ">"), (r"\textquotesingle", "’"), ("~", "\xa0")]:
        s = s.replace(a, b)
    s = re.sub(r"\\texttt\{([^}]*)\}", r"\1", s)
    s = re.sub(r"(Section|Table|Figure|Appendix)\xa0?\\ref\{tab:(\d+)\}", r"\1 \2", s)
    s = re.sub(r"Table\xa0\\ref\{tab:(\d+)\}", r"Table \1", s)
    s = re.sub(r"Figure\xa0\\ref\{fig:(\d+)\}", r"Figure \1", s)
    s = s.replace("Table~", "Table ").replace("'", "’")
    s = s.replace("“", "“").replace("”", "”")
    assert "\\" not in s, s
    return s

def rx(s):
    out = ""
    for ch in s:
        if ch in " \xa0": out += "[ \xa0]?"
        elif ch in "−-": out += "[−-]"
        elif ch in "’'": out += "[’']"
        elif ch in "“”\"": out += "[“”\"]"
        else: out += re.escape(ch)
    return out

def locate(old):
    o = conv(old); r = re.compile(rx(o))
    hits = [(p, mm.group()) for p in PS() for mm in [r.search(ltext(p))] if mm]
    assert len(hits) == 1, ("locate", len(hits), o[:100])
    return hits[0]

def flatten(p, o, n):
    for om in list(p.iter(q(M, "oMath"))):
        mt = "".join(x.text or "" for x in om.iter(q(M, "t")))
        if mt and mt.replace("\xa0", " ") in o.replace("\xa0", " ") and mt not in n:
            r = etree.Element(q(W, "r")); etree.SubElement(r, q(W, "rPr"))
            t = etree.SubElement(r, q(W, "t")); t.text = mt; t.set(XS, "preserve")
            om.addprevious(r); om.getparent().remove(om)
_edit = edit
def edit(p, old, new, *a, **k):
    flatten(p, old, new); return _edit(p, old, new, *a, **k)

def E(old, new):
    p, o = locate(old)
    edit(p, o, conv(new))

def cells(tr): return tr.findall(q(W, "tc"))
NS = lambda x: re.sub(r"[ \xa0]", "", x).replace("-", "−")
def ROW(o, n):
    sp = lambda x: [c.strip() for c in re.sub(r"\s*\\\\\s*$", "", x).split("&")]
    oc, nc = [conv(c) for c in sp(o)], [conv(c) for c in sp(n)]
    if oc and oc[-1] == "": oc, nc = oc[:-1], nc[:-1]
    hits = []
    for tbl in body.iter(q(W, "tbl")):
        for tr in tbl.findall(q(W, "tr")):
            ct = [ltext(c) for c in cells(tr)]
            if len(ct) >= len(oc) and all(NS(a) == NS(b) for a, b in zip(ct[:len(oc)-1], oc)) and NS(oc[-1]) in NS(ct[len(oc)-1]): hits.append(tr)
    assert len(hits) == 1, ("row", len(hits), oc)
    tr = hits[0]
    for tc, a, b in zip(cells(tr), oc, nc):
        if a != b:
            p = [p for p in tc.iter(q(W, "p")) if ltext(p).strip()][0]
            mm = re.search(rx(a), ltext(p)); edit(p, mm.group(), b)

def new_para_after(p, text, style=None):
    np_ = para_like(p, text)
    if style:
        ppr = np_.find(q(W, "pPr")); st = ppr.find(q(W, "pStyle")) if ppr is not None else None
        if st is None:
            if ppr is None: ppr = etree.Element(q(W, "pPr")); np_.insert(0, ppr)
            st = etree.SubElement(ppr, q(W, "pStyle")); ppr.insert(0, st)
        st.set(q(W, "val"), style)
    for b in np_.iter(q(W, "pBdr")): b.getparent().remove(b)
    p.addnext(np_); return np_

LOG = json.load(open(f"{PV}/log.json"))
for kind, a, b in LOG:
    if kind == "E": E(a, b)
    elif kind == "ROW": ROW(a, b)
    elif kind == "INS":
        if "usepackage" in a: continue
        txt = b.strip()
        assert txt.startswith(r"\hl{") and txt.endswith("}")
        p, _ = locate(a)
        new_para_after(p, conv(txt[4:-1]), "BodyText")

# stopped paragraph -> replaced
p, _ = locate("The stopped label covers more than stalls")
edit(p, ltext(p), conv(r"An earlier version of this analysis used a single ``stopped'' label for balls with less than 48~px of forward travel, applied before the other filters. Because a ball that loops or veers sideways travels little forward, that label also excluded direction-bearing outputs. It is replaced here by the stop and reverse flags (Section 3.2), so that loops and veers are scored by their direction and only balls that halt, turn back or turn sharply are excluded; every flag is recorded, so an attempt that also changed the scene or degraded is counted under each of its flags."))

# Table 8: rebuild with flag columns
p, _ = locate("Outcome of every attempt, in mutually exclusive categories.")
edit(p, ltext(p).split(". ", 1)[1] if False else ltext(p)[ltext(p).index("Outcome"):],
     "Outcome of every attempt. Att.: attempts; valid outputs toward the bend (tow.), tangent-aligned (tan.) or opposite (opp.); inv.: invalid outputs, then their flags. Every flag that triggered is counted, so an invalid attempt can appear under several flags (>1: attempts with two or more). Scene: tube changed or second ball; stop: speed near zero; rev.: reverse, turn-around or sharp turn (Section 3.2); deg. (degraded) and lost: tracking or quality failures.")
T8 = [t for t in body.iter(q(W, "tbl")) if any(ltext(c) == "stopped" for c in t.iter(q(W, "tc")))]
assert len(T8) == 1; T8 = T8[0]
def set_text(tc, text, hl):
    p = tc.find(q(W, "p")); rs = p.findall(q(W, "r"))
    tmpl = rs[0] if rs else None
    for r in rs: p.remove(r)
    r = etree.SubElement(p, q(W, "r"))
    r.append(copy.deepcopy(tmpl.find(q(W, "rPr"))) if tmpl is not None and tmpl.find(q(W, "rPr")) is not None else etree.Element(q(W, "rPr")))
    t = etree.SubElement(r, q(W, "t")); t.text = text; t.set(XS, "preserve")
    if hl: set_blue(r)
grid = T8.find(q(W, "tblGrid"))
for g in list(grid): grid.remove(g)
for w in [1000, 860, 720, 640, 640, 640, 680, 680, 640, 640, 680, 580, 540]:
    e = etree.SubElement(grid, q(W, "gridCol")); e.set(q(W, "w"), str(w))
rows = T8.findall(q(W, "tr"))
hdr0 = cells(rows[0]); inv = hdr0[-1]
inv.find(q(W, "tcPr") + "/" + q(W, "gridSpan")).set(q(W, "val"), "6")
# insert an empty spanning-1 cell for the new 'invalid' column between Valid and Invalid groups
e = copy.deepcopy(hdr0[0]); set_text(e, "", False); inv.addprevious(e); set_text(inv, "Invalid, by flag", True)
data = [("Model", "Tubes", "Att.", "tow.", "tan.", "opp.", "inv.", "scene", "stop", "rev.", "deg.", "lost", ">1"),
        ("LTX 2B", "curved", 144, 75, 23, 14, 32, 13, 9, 8, 4, 1, 3), ("", "straight", 36, 0, 20, 0, 16, 7, 6, 1, 4, 0, 2),
        ("LTX 13B", "curved", 72, 56, 3, 4, 9, 2, 3, 3, 1, 0, 0), ("", "straight", 18, 3, 3, 2, 10, 1, 4, 6, 1, 0, 2),
        ("Wan 2.2", "curved", 24, 1, 3, 0, 20, 9, 1, 19, 0, 0, 8), ("", "straight", 6, 0, 2, 0, 4, 0, 0, 4, 0, 4, 4),
        ("Cosmos 2B", "curved", 24, 0, 0, 0, 24, 13, 13, 23, 6, 0, 20), ("", "straight", 6, 0, 0, 0, 6, 3, 3, 6, 0, 0, 4)]
for tr, vals in zip(rows[1:], data):
    cs = cells(tr)
    while len(cells(tr)) < 13: cs[-1].addnext(copy.deepcopy(cs[-1])); cs = cells(tr)
    for k, (tc, v) in enumerate(zip(cells(tr), vals)):
        old = ltext(tc).strip()
        v = str(v)
        set_text(tc, v, k >= 3 or (tr is rows[1] and k == 2))

# Appendix E with Figure 12
last = [p for p in PS() if ltext(p).startswith("Appendix D. Records available for audit")][0]
tail = body.findall(q(W, "p"))[-1]  # last paragraph before sectPr
blocks = list(body)
anchor = [x for x in blocks if x.tag in (q(W, "p"), q(W, "tbl"))][-1]
h = new_para_after(anchor, "Appendix E. Invalid outputs, speed and colour", "Heading1")
tex = open(f"{PV}/tex/paper.tex").read()
k = tex.index(r"\section{Invalid outputs, speed and colour}")
paras = re.findall(r"\\hl\{(.*?)\}\n", tex[k:tex.index(r"\begin{figure}", k)])
cur = h
for t in paras:
    cur = new_para_after(cur, conv(t), "BodyText")
fig = [p for p in PS() if p.find(".//" + q(W, "drawing")) is not None][-1]
nf = copy.deepcopy(fig)
for d in nf.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
    d.set("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed", "rId24")
cx = 5334000; cy = int(cx * 540 / 1440)
for e in nf.iter():
    if etree.QName(e).localname in ("extent", "ext") and e.get("cx"): e.set("cx", str(cx)); e.set("cy", str(cy))
    if etree.QName(e).localname in ("docPr", "cNvPr"): e.set("id", "12"); e.set("name", "Image12")
cur.addnext(nf)
cap_t = [p for p in PS() if ltext(p).startswith("Figure 11.")][0]
cap = copy.deepcopy(cap_t)
for r in list(cap):
    if r.tag != q(W, "pPr"): cap.remove(r)
k2 = tex.index(r"\caption{", tex.index("image12.png"))
captxt = re.match(r"\\caption\{\\hl\{(.*?)\}\}", tex[k2:], re.S).group(1)
r = etree.SubElement(cap, q(W, "r")); b = etree.SubElement(etree.SubElement(r, q(W, "rPr")), q(W, "b"))
t = etree.SubElement(r, q(W, "t")); t.text = "Figure 12. "; t.set(XS, "preserve"); set_blue(r)
r = etree.SubElement(cap, q(W, "r")); etree.SubElement(r, q(W, "rPr"))
t = etree.SubElement(r, q(W, "t")); t.text = conv(captxt); t.set(XS, "preserve"); set_blue(r)
nf.addnext(cap)

tree.write("document.v4review.xml", xml_declaration=True, encoding="UTF-8", standalone=True)
# clean copy: drop yellow highlights and empty runs
for hl in list(root.iter(q(W, "highlight"))):
    if hl.get(q(W, "val")) == "yellow": hl.getparent().remove(hl)
tree.write("document.v4clean.xml", xml_declaration=True, encoding="UTF-8", standalone=True)
print("ok")
