
import streamlit as st
import pandas as pd
import numpy as np
import re, io
from pathlib import Path
from skimage.color import rgb2lab, deltaE_ciede2000

st.set_page_config(page_title="Isacord 40 Color Matcher V2", page_icon="🧵", layout="wide")

CSS = """
<style>
.block-container{max-width:1400px;padding-top:1.4rem;padding-bottom:3rem}
.hero{padding:1.2rem 1.5rem;border:1px solid #dfe5e1;border-radius:22px;background:linear-gradient(135deg,#fbfcfb,#f1f6f2)}
.hero h1{margin:0}.hero p{color:#667085;margin:.35rem 0 0}
.metricbox{border:1px solid #e5e7eb;border-radius:16px;padding:16px;background:#fff}
.swatch{height:180px;border-radius:16px;border:1px solid rgba(0,0,0,.15)}
.match{border:1px solid #e5e7eb;border-radius:18px;padding:14px;margin-bottom:12px;background:#fff}
.small{color:#667085;font-size:.9rem}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)
BASE = Path(__file__).parent

def norm_hex(v):
    v=str(v).strip().upper()
    if not v.startswith("#"): v="#"+v
    if not re.fullmatch(r"#[0-9A-F]{6}",v): raise ValueError(f"Invalid HEX: {v}")
    return v
def h2rgb(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],dtype=np.uint8)
def rgbhex(rgb): return "#{:02X}{:02X}{:02X}".format(*map(int,rgb))
def lab(rgb):
    return rgb2lab(np.asarray(rgb,dtype=np.uint8).reshape(-1,1,3)/255).reshape(-1,3)
def clean_db(d):
    d=d.copy()
    cols={str(c).strip().lower():c for c in d.columns}
    aliases={"thread_code":"code","thread code":"code","colour":"name","color":"name","red":"r","green":"g","blue":"b"}
    d=d.rename(columns={cols.get(k,k):v for k,v in aliases.items() if k in cols})
    required=["code","r","g","b"]
    missing=[x for x in required if x not in d.columns]
    if missing: raise ValueError("Missing required columns: "+", ".join(missing))
    if "name" not in d.columns: d["name"]=""
    for c in ["r","g","b"]: d[c]=pd.to_numeric(d[c],errors="raise").clip(0,255).astype(int)
    d["code"]=d["code"].astype(str).str.replace(r"\.0$","",regex=True).str.zfill(4)
    d["name"]=d["name"].fillna("").astype(str)
    d["hex"]=[rgbhex(x) for x in d[["r","g","b"]].to_numpy()]
    return d[["code","name","r","g","b","hex"]].drop_duplicates("code")

@st.cache_data
def load_default(): return clean_db(pd.read_csv(BASE/"isacord40_complete.csv",dtype={"code":str}))

def matches(hexes, db, n=5):
    palette=db[["r","g","b"]].to_numpy(dtype=np.uint8)
    plab=lab(palette)
    out=[]
    for h in hexes:
        rgb=h2rgb(h); tlab=lab(rgb.reshape(1,3))[0]
        de=deltaE_ciede2000(np.repeat(tlab.reshape(1,3),len(db),axis=0),plab)
        ids=np.argsort(de)[:n]
        for rank,i in enumerate(ids,1):
            row=db.iloc[i]
            out.append({"input_hex":h,"input_r":int(rgb[0]),"input_g":int(rgb[1]),"input_b":int(rgb[2]),
                        "rank":rank,"isacord_code":row.code,"isacord_name":row["name"],
                        "thread_hex":row.hex,"thread_r":int(row.r),"thread_g":int(row.g),"thread_b":int(row.b),
                        "delta_e00":round(float(de[i]),3)})
    return pd.DataFrame(out)

def parse_svg(data):
    if isinstance(data,bytes): text=data.decode("utf-8",errors="ignore")
    else: text=str(data)
    found=re.findall(r'(?i)(?:fill|stroke)\s*[:=]\s*["\']?\s*(#[0-9a-f]{6})',text)
    found += re.findall(r'(?i)\b(#[0-9a-f]{6})\b',text)
    return sorted(set(norm_hex(x) for x in found))

st.markdown('<div class="hero"><h1>🧵 Isacord 40 Color Matcher</h1><p>Single matching • Bulk conversion • SVG color extraction • Excel/CSV database management • CIEDE2000 ΔE00 ranking</p></div>',unsafe_allow_html=True)

if "db" not in st.session_state: st.session_state.db=load_default()
db=st.session_state.db

with st.sidebar:
    st.header("Database")
    st.metric("Loaded thread colors",len(db))
    up=st.file_uploader("Replace / update database",type=["csv","xlsx"])
    if up and st.button("Load uploaded database"):
        try:
            x=pd.read_csv(up,dtype={"code":str}) if up.name.lower().endswith(".csv") else pd.read_excel(up,dtype={"code":str})
            st.session_state.db=clean_db(x); st.success(f"Loaded {len(st.session_state.db)} colors.")
            st.rerun()
        except Exception as e: st.error(str(e))
    st.download_button("Download current CSV",db.to_csv(index=False).encode(),"isacord40_database.csv","text/csv")
    bio=io.BytesIO()
    with pd.ExcelWriter(bio,engine="openpyxl") as w: db.to_excel(w,index=False,sheet_name="Isacord40")
    st.download_button("Download current Excel",bio.getvalue(),"isacord40_database.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if st.button("Reset to included 390-color database"):
        st.session_state.db=load_default(); st.rerun()

tab1,tab2,tab3,tab4=st.tabs(["🎨 Single Color","📦 Bulk Conversion","🖼️ SVG Colors","🗂️ Database Manager"])

with tab1:
    left,right=st.columns([1,2])
    with left:
        target=st.text_input("HEX color","#30443B")
        topn=st.slider("Alternatives",1,15,5)
    try:
        h=norm_hex(target)
        res=matches([h],db,topn)
        best=res.iloc[0]
        with right:
            a,b=st.columns(2)
            with a:
                st.markdown("**Target**"); st.markdown(f'<div class="swatch" style="background:{h}"></div>',unsafe_allow_html=True); st.write(h)
            with b:
                st.markdown(f"**Closest: {best.isacord_code} — {best.isacord_name}**")
                st.markdown(f'<div class="swatch" style="background:{best.thread_hex}"></div>',unsafe_allow_html=True)
                st.write(f"{best.thread_hex} • ΔE00 **{best.delta_e00}**")
        st.subheader("Top Isacord 40 matches")
        cols=st.columns(min(topn,5))
        for i,(_,r) in enumerate(res.iterrows()):
            with cols[i%len(cols)]:
                st.markdown(f'<div class="match"><b>#{int(r["rank"])} · {r["isacord_code"]}</b><br>{r["isacord_name"]}<div class="swatch" style="height:85px;margin:10px 0;background:{r["thread_hex"]}"></div><code>{r["thread_hex"]}</code><br><b>ΔE00 {r["delta_e00"]}</b></div>',unsafe_allow_html=True)
    except Exception as e: st.error(str(e))

with tab2:
    st.write("Upload CSV/XLSX containing a HEX column, or paste one HEX color per line. The app returns the closest match and alternatives.")
    bulk=st.file_uploader("Bulk input file",type=["csv","xlsx"],key="bulk")
    pasted=st.text_area("Or paste HEX colors",height=120,placeholder="#30443B\n#FF0000\n#123456")
    bn=st.slider("Matches per input",1,10,3,key="bn")
    hexes=[]
    if bulk:
        x=pd.read_csv(bulk) if bulk.name.lower().endswith(".csv") else pd.read_excel(bulk)
        hexcol=next((c for c in x.columns if str(c).lower() in ["hex","color","colour","input_hex"]),None)
        if not hexcol: st.error("Bulk file needs a HEX / color / colour / input_hex column.")
        else:
            for v in x[hexcol].dropna():
                try: hexes.append(norm_hex(v))
                except: pass
    if pasted.strip():
        for v in re.split(r"[\s,;]+",pasted.strip()):
            try: hexes.append(norm_hex(v))
            except: pass
    if hexes:
        out=matches(sorted(set(hexes)),db,bn)
        st.dataframe(out,use_container_width=True,hide_index=True)
        st.download_button("Download bulk results CSV",out.to_csv(index=False).encode(),"isacord_bulk_results.csv","text/csv")
        ob=io.BytesIO()
        with pd.ExcelWriter(ob,engine="openpyxl") as w: out.to_excel(w,index=False,sheet_name="Matches")
        st.download_button("Download bulk results Excel",ob.getvalue(),"isacord_bulk_results.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

with tab3:
    svg=st.file_uploader("Upload SVG artwork",type=["svg"],key="svg")
    if svg:
        colors=parse_svg(svg.getvalue())
        st.write(f"Found **{len(colors)} unique HEX colors**.")
        if colors:
            st.dataframe(matches(colors,db,3),use_container_width=True,hide_index=True)
            preview=st.columns(min(8,len(colors)))
            for i,h in enumerate(colors):
                with preview[i%len(preview)]: st.markdown(f'<div class="swatch" style="height:70px;background:{h}"></div><small>{h}</small>',unsafe_allow_html=True)
            sout=matches(colors,db,3)
            st.download_button("Download SVG conversion results",sout.to_csv(index=False).encode(),"svg_isacord_matches.csv","text/csv")

with tab4:
    st.write("The included database contains 390 Isacord 40 RGB entries. You can download it, edit it in Excel, and upload the revised version.")
    st.dataframe(db,use_container_width=True,hide_index=True,height=520)
    st.caption("Required columns: code, r, g, b. Optional: name. HEX is regenerated automatically.")

st.info("ΔE00 is a perceptual color-difference metric: lower values indicate a closer digital color match. Physical thread, sheen, fabric and lighting can still change the perceived result.")
