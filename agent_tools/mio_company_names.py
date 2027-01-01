"""Propose one MIO company per type per country, named after its best non-capital state.

Run from the mod root: python agent_tools/mio_company_names.py
Writes agent_configuration/memory/plans/mio-company-names.md and
agent_tools/output/mio_names/companies.csv. Picks are seeded per tag.
--install also writes the country lists into the templates' allowed blocks and the
names into LOK_mio_l_english.yml. It overwrites that loc file, so do not run it again
once names there have been edited by hand.
"""
import csv,random,re,sys
from pathlib import Path
from collections import Counter,defaultdict
def rd(p): return p.read_text("utf-8-sig",errors="replace")
loc={}
fs=sorted(Path("localisation/english").rglob("*.yml"),key=lambda p:("replace" in p.parts,str(p)))
for f in fs:
    for m in re.finditer(r'^\s*([\w.\-]+):\d*\s*"(.*)"',rd(f),re.M): loc[m[1]]=m[2]
S={}
for p in Path("history/states").glob("*.txt"):
    t=re.sub("#.*","",rd(p)); i=int(re.search(r"\bid\s*=\s*(\d+)",t)[1])
    h=t[t.find("history"):]
    g=lambda k:sum(int(x) for x in re.findall(rf"\b{k}\s*=\s*(\d+)",h))
    o=re.search(r"\bowner\s*=\s*(\w+)",h); n=re.search(r'name\s*=\s*"?([^"\n]+)',t)[1].strip()
    S[i]=dict(id=i,owner=o and o[1],key=n,name=loc.get(n,n),mil=g("arms_factory"),dock=g("dockyard"),civ=g("industrial_complex"),air=g("air_base"),
      prov=len(re.search(r"provinces\s*=\s*\{([^}]*)",t)[1].split()),sp=(re.search(r"species\s*=\s*(\d+)",h) or [0,0])[1],mp=float((re.search(r"manpower\s*=\s*([\d.]+)",t) or [0,0])[1]),
      vp=re.findall(r"victory_points\s*=\s*\{\s*(\d+)\s+(\d+)",h),cult=re.findall(r"add_to_array\s*=\s*\{\s*state_cultures\s*=\s*(\d+)",h),cores=re.findall(r"add_core_of\s*=\s*(\w+)",h))
C={}
for p in Path("history/countries").glob("*.txt"):
    t=re.sub("#.*","",rd(p)); tag=p.name[:3]; c=re.search(r"^\s*capital\s*=\s*(\d+)",t,re.M)
    C[tag]=dict(cap=int(c[1]) if c else 0,sp=re.findall(r"var_species_(\d+)",t),file=p.name,cos=re.findall(r"set_cosmetic_tag\s*=\s*(\w+)",t),name=loc.get(tag) or loc.get(tag+"_neutrality") or p.name[6:-4],pp=re.findall(r"ruling_party\s*=\s*(\w+)",t))
cl=lambda s:re.sub("§.","",s or "")
# id: (EN, DE, FR, NL); DE/NL are the whole works word
T={"tank":{
 "generic_tank":("Tank","Panzerwerke","chars","Tankfabriek"),
 "generic_infantry_tank":("Infantry Support Armor","Infanteriepanzerwerke","blindés d'appui","Infanterietankfabriek"),
 "generic_mobile_tank":("Mobile Armor","Schnellpanzerwerke","chars rapides","Snelle-tankfabriek"),
 "generic_medium_tank":("MBT","Kampfpanzerwerke","chars de combat","Gevechtstankfabriek"),
 "generic_heavy_tank":("Siegebreaker","Sturmpanzerwerke","chars de rupture","Stormtankfabriek")},
"navy":{
 "generic_escort_ship":("Escort Ship","Geleitschiffwerft","escorteurs","Escorteschipwerf"),
 "generic_task_force_ship":("Task Force Ship","Flottenwerft","navires d'escadre","Vlootwerf"),
 "generic_submarine":("Submarine","U-Boot-Werft","sous-marins","Onderzeebootwerf"),
 "generic_battle_line_ship":("Battleship","Schlachtschiffwerft","cuirassés","Slagschipwerf")},
"air":{
 "generic_general_aircraft":("Aircraft","Flugzeugwerke","avions","Vliegtuigfabriek"),
 "generic_light_aircraft":("Light Aircraft","Leichtflugzeugwerke","avions légers","Lichte-vliegtuigfabriek"),
 "generic_medium_aircraft":("Medium Aircraft","Mittelflugzeugwerke","avions moyens","Middelzware-vliegtuigfabriek"),
 "generic_cas_aircraft":("Light Bomber","Leichtbomberwerke","bombardiers légers","Lichte-bommenwerperfabriek"),
 "generic_high_agility_fighter_aircraft":("Light Fighter","Leichtjägerwerke","chasseurs légers","Lichte-jagerfabriek"),
 "generic_multi_role_aircraft":("Multirole Aircraft","Mehrzweckflugzeugwerke","avions polyvalents","Multirole-vliegtuigfabriek"),
 "generic_naval_aircraft":("Naval Aircraft","Marineflugzeugwerke","avions navals","Marinevliegtuigfabriek"),
 "generic_heavy_aircraft":("Heavy Aircraft","Großflugzeugwerke","avions lourds","Zware-vliegtuigfabriek")},
"materiel":{
 "generic_infantry_equipment":("Infantry Equipment","Waffenwerke","armes d'infanterie","Wapenfabriek"),
 "generic_artillery":("Artillery","Geschützwerke","canons","Geschutfabriek"),
 "generic_support_equipment":("Support Equipment","Feldgerätewerke","matériel de soutien","Veldmaterieelfabriek"),
 "generic_motorized_mechanized":("Motorized Equipment","Kraftfahrzeugwerke","véhicules militaires","Legervoertuigenfabriek"),
 "generic_armored_car":("Armored Car","Panzerwagenwerke","automitrailleuses","Pantserwagenfabriek")}}
BIG={"generic_heavy_tank":("mil",10),"generic_battle_line_ship":("dock",8),"generic_heavy_aircraft":("air",10)}
SEA={"generic_naval_aircraft"}
OFF={"generic_armored_car"}  # never given out; kept in T so the other picks stay the same
KEY={"tank":"mil","navy":"dock","air":"air","materiel":"civ"}
FR="ROQ LMB PER ALK TAK DEM REC OBS BOC GLI BRU UCE VEL POI RQA RST CRE RSA KEP NGE".split()
DEF={"KTZ":"DE","AKZ":"DE","BKM":"NL","KTN":"NL"}
HERZ={1,2,3,4,20,21,24,25,26,27,38,39,40,41,42,43,44,45,102,60,75,107}
NOT=("ZZZ","WWW")
for p in Path("history/states").glob("*.txt"):
    t=re.sub("#.*","",rd(p)); S[int(re.search(r"\bid\s*=\s*(\d+)",t)[1])]["cu"]=[int(x) for x in re.findall(r"array\s*=\s*state_cultures\s+value\s*=\s*(\d+)",t)]
def lang(tag,L):
    if tag in DEF: return DEF[tag],"set by hand"
    if tag in FR: return "FR","roqualian"
    if C[tag]["sp"]:
        if C[tag]["sp"][0]=="1": return "DE","declared Katzen"
        return "EN",""
    L=L or [S[C[tag]["cap"]]] if C[tag]["cap"] in S else L
    if not L: return "EN",""
    if Counter(str(s["sp"]) for s in L).most_common(1)[0][0]=="1": return "DE","mostly Katzen"
    if sum(bool(s["cu"] and s["cu"][0] in HERZ) for s in L)*2>len(L): return "DE","Herzlander culture"
    return "EN",""
def good(s,cap):
    n=s["name"]
    if "$" in n or re.search(r"\d$|^(Near|Far) |^STATE",n) or n==cap: return False
    return not re.match(r"(North|South|East|West)(ern)? (North|South|East|West)",n)
def name(l,w,st,ty):
    en,de,fr,nl=w
    if st:
        if l=="EN": return f"{st} {en} Manufacturer"
        if l=="DE": return f"{de} {st}"
        if l=="NL": return f"{nl} {st}"
        d=("des "+st[4:] if st.startswith("Les ") else "d'"+st if st[0] in "AEÉIÎOUY" else "de "+st)
        return f"Manufacture de {fr} {d}".replace("de a","d'a").replace("de e","d'e")
    return {"EN":f"National {en} Manufacturer","DE":f"Nationale {de}","NL":f"Nationale {nl}","FR":f"Manufacture nationale de {fr}".replace("de a","d'a").replace("de e","d'e")}[l]
INTRO="""Status: installed. Made by `python agent_tools/mio_company_names.py --install`.
The names live in localisation/english/global/LOK_mio_l_english.yml, the country lists in 00_generic_organization.txt.

- One company per type, template picked at random (fixed seed, so reruns match).
- State = highest level outside the capital: arms factories for tanks, dockyards for navy, airbases for air, civilian factories for materiel. On ties, a state the country has not used yet.
- State names are exactly as on the map. Only the company wording is translated: German for Katzen nations, French for Roqualian ones, Dutch for KTN and BKM.
- Not used as a name: Near/Far states, numbered states, double compass names ("South Northern Ezicania").
- Siegebreakers need 10 arms factories, battleships 8 dockyards, heavy aircraft 10 airbase levels. Naval aircraft need a dockyard.
- No armored car companies.
- After each name: source state id (level there). `-` is a National fallback.
"""
rows=[]
own=defaultdict(list)
for s in S.values(): own[s["owner"]].append(s)
for tag in sorted(C):
    if tag in NOT: continue
    L=own.get(tag,[]); land=bool(L)
    if not L: L=[s for s in S.values() if tag in s["cores"]]
    l,why=lang(tag,L); cap=C[tag]["cap"]; capn=S.get(cap,{}).get("name"); used=set(); r=dict(tag=tag,country=cl(C[tag]["name"]),lang=l,why=why,land=land,basis="owned" if land else "cores" if L else "none")
    for ty in T:
        k=KEY[ty]; cs=[s for s in L if s["id"]!=cap and s[k]>0]
        g=[s for s in cs if good(s,capn)]
        g.sort(key=lambda s:(-s[k],s["id"] in used,-(s["mil"]+s["civ"]+s["dock"]),-s["mp"],s["id"]))
        st=g[0] if g else None
        if st: used.add(st["id"])
        opts=[t for t in T[ty] if (t not in BIG or sum(s[BIG[t][0]] for s in L)>=BIG[t][1]) and (t not in SEA or sum(s["dock"] for s in L))]
        t=random.Random(f"{tag}-{ty}").choice(opts)
        if t in OFF: t=random.Random(f"{tag}-{ty}-2").choice([x for x in opts if x not in OFF])
        r[ty]=name(l,T[ty][t],st and st["name"],ty); r[ty+"_t"]=t; r[ty+"_s"]=f'{st["id"]} ({st[k]})' if st else "-"; r[ty+"_rej"]=bool(cs and not g)
    rows.append(r)
def install():
    p=Path("common/military_industrial_organization/organizations/00_generic_organization.txt")
    t=p.read_bytes().decode("utf-8").replace("\r\n","\n")
    tags=defaultdict(list)
    for r in rows:
        for ty in T: tags[r[ty+"_t"]].append(r["tag"])
    for tpl in [x for ty in T.values() for x in ty]:
        L=sorted(tags[tpl]); tok=tpl+"_organization"
        body="".join("\t\t\t"+" ".join("original_tag = "+x for x in L[i:i+6])+"\n" for i in range(0,len(L),6))
        new="\tallowed = {\n"+(("\t\tOR = {\n"+body+"\t\t}\n") if L else "\t\talways = no\n")+"\t}"
        t,n=re.subn(rf"(^{tok} = \{{.*?)^\tallowed = \{{.*?^\t\}}",lambda m:m[1]+new,t,count=1,flags=re.M|re.S)
        assert n==1,tok
    p.write_bytes(t.replace("\n","\r\n").encode("utf-8"))
    o=["l_english:"," # === Military industrial organizations ==="]
    for r in rows:
        o.append(f' # {r["tag"]} - {r["country"]}')
        o+=sorted((f' {r["tag"]}_{r[ty+"_t"]}_organization:0 "{r[ty]}" #!' for ty in T),key=str.lower)
    Path("localisation/english/global/LOK_mio_l_english.yml").write_bytes(b"\xef\xbb\xbf"+("\r\n".join(o)+"\r\n").encode("utf-8"))
if __name__=="__main__":
    if "--install" in sys.argv: install()
    Path("agent_tools/output/mio_names").mkdir(parents=True,exist_ok=True)
    with open("agent_tools/output/mio_names/companies.csv","w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows)
    o=["# Proposed MIO companies, one per type per country","",*INTRO.split("\n")]
    for head,sel in (("Countries on the map at start",True),("Countries without land at start (ranked by core states)",False)):
        o+=[f"## {head}","","| Tag | Country | Lang | Tank | Navy | Air | Materiel |","|---|---|---|---|---|---|---|"]
        o+=["| "+" | ".join([r["tag"],r["country"],r["lang"]]+[f'{r[t]} `{r[t+"_s"]}`' for t in T])+" |" for r in rows if r["land"]==sel]+[""]
    Path("agent_configuration/memory/plans/mio-company-names.md").write_bytes("\r\n".join(o).encode())
    print(len(rows),sum(r["land"] for r in rows)); print(Counter(r["lang"] for r in rows))
    for l in ("DE","FR","NL"): print(l,[(r["tag"],r["country"],r["why"]) for r in rows if r["lang"]==l])
    for t in T: print(t,"national",sum(r[t+"_s"]=="-" for r in rows if r["land"]),"of start;",sum(r[t+"_s"]=="-" for r in rows if not r["land"]),"of landless; rejected-only",[r["tag"] for r in rows if r[t+"_rej"]],Counter(r[t+"_t"] for r in rows))
