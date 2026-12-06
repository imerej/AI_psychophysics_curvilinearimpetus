import re,sys
W=sys.argv[1]
s=open("paper.tex").read(); aux=open(W+"/paper.aux").read()
lab={m.group(1):m.group(2) for m in re.finditer(r"\\newlabel\{([^}]*)\}\{\{([^}]*)\}",aux)}
num={m.group(1):m.group(2) for m in re.finditer(r"\\bibcite\{([^}]*)\}\{\{?([0-9]+)",aux)}
names={m.group(2):re.sub(r"\(.*","",m.group(1)).replace("et~al.","et al.") for m in re.finditer(r"\\bibitem\[([^\]]*)\]\{([^}]*)\}",s)}
# preamble cleanup
s=re.sub(r"\\usepackage\[table\]\{xcolor\}.*?\n(?=\\title)","",s,flags=re.S)
s=re.sub(r"\\graphicspath[^\n]*\n","",s).replace(r"\vspace{-1.2cm}","")
# caption numbering
def envnum(m):
    env=m.group(1); body=m.group(2)
    l=re.search(r"\\label\{([^}]*)\}",body)
    if l and l.group(1) in lab:
        body=body.replace(r"\caption{",r"\caption{%s %s. "%("Figure" if env.startswith("figure") else "Table",lab[l.group(1)]),1)
    return r"\begin{%s}%s\end{%s}"%(env,body,env)
s=re.sub(r"\\begin\{(figure|table)\}(.*?)\\end\{\1\}",envnum,s,flags=re.S)
def cp(keys):
    ns=sorted(int(num[k.strip()]) for k in keys.split(",")); out=[];i=0
    while i<len(ns):
        j=i
        while j+1<len(ns) and ns[j+1]==ns[j]+1: j+=1
        out.append(str(ns[i]) if j==i else (f"{ns[i]}, {ns[j]}" if j==i+1 else f"{ns[i]}–{ns[j]}")); i=j+1
    return "["+", ".join(out)+"]"
s=re.sub(r"\\citep\{([^}]*)\}",lambda m:cp(m.group(1)),s)
s=re.sub(r"\\citet\{([^}]*)\}",lambda m:names[m.group(1)]+" "+cp(m.group(1)),s)
s=re.sub(r"\\ref\{([^}]*)\}",lambda m:lab.get(m.group(1),"??"),s)
s=re.sub(r"\\label\{[^}]*\}","",s)
s=s.replace(r"\newcapbox{",r"\hl{").replace(r"\new{",r"\hl{")
s=re.sub(r"\\includegraphics\[[^\]]*\]\{([^}]*)\.pdf\}",lambda m:r"\includegraphics[width=6in]{figures/%s.png}"%m.group(1),s)
s=s.replace(r"\dg\ ","° ").replace(r"\dg","°").replace("\\newcommand{°}{\\textdegree}\n","")
# bibliography -> numbered paragraphs
def bib(m):
    items=re.findall(r"\\bibitem\[[^\]]*\]\{([^}]*)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})",m.group(0),flags=re.S)
    return "\\section*{References}\n"+"\n\n".join(f"[{num[k]}] {t.strip()}" for k,t in items)+"\n"
s=re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}",bib,s,flags=re.S)
s=s.replace(r"\renewcommand{\refname}{References}","")
# appendix: unnumbered sections with letters
parts=s.split(r"\appendix",1)
if len(parts)==2:
    a=parts[1]; L=iter("ABCDEFG")
    a=re.sub(r"\\section\{",lambda m:r"\section*{Appendix %s. "%next(L),a)
    a=a.replace("\\subsection{","\\subsection*{")
    s=parts[0]+a
open(W+"/paper_docx.tex","w").write(s)
