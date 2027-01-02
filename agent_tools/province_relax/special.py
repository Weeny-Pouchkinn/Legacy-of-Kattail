"""Provinces whose shape must never change: map models, crossings, canals, their endpoints and rails."""
from base import *
import re,glob,os
def special():
    R=M+"../"; why={}; rails=set(); add=lambda p,w: why.setdefault(int(p),set()).add(w)
    for d in("common","events","history"):
        for f in glob.glob(R+d+"/**/*.txt",recursive=True):
            raw=open(f,encoding="utf-8-sig",errors="replace").read()
            if "create_entity" not in raw and "build_railway" not in raw: continue
            t=re.sub(r"#.*","",raw)
            for b in re.findall(r"create_entity\s*=\s*\{([^{}]*)",t):
                for p in re.findall(r"\bprovince\s*=\s*(\d+)",b): add(p,"model")
            for b in re.findall(r"\bpath\s*=\s*\{([\d\s]+)\}",t):
                v=list(map(int,b.split())); rails|={tuple(sorted(z)) for z in zip(v,v[1:])}
                if "crossing" in f.lower(): [add(p,"crossing rail") for p in v]
    for r in csv.reader(open(M+"adjacencies.csv",encoding="latin-1"),delimiter=";"):
        if not r[0].isdigit() or r[2]=="impassable" or "MOON WRAP" in r[-1]: continue
        add(r[0],"crossing end"); add(r[1],"crossing end")
        if int(r[3])>0: add(r[3],"crossing")
    for r in csv.reader(open(M+"definition.csv",encoding="latin-1"),delimiter=";"):
        if r[0].isdigit() and int(r[0]) and r[7] in("13","14","15"): add(r[0],"moon or space")   # exact circles
    return why,rails
