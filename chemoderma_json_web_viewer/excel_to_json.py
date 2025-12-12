#!/usr/bin/env python3
import pandas as pd, numpy as np, json, re, os, argparse

def split_drugs(s: str):
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return []
    s = str(s).strip()
    if not s or s.lower()=="nan":
        return []
    if ":" in s:
        s = s.split(":", 1)[1].strip()
    parts = re.split(r"[,\n;]+", s)
    return [p.strip() for p in parts if p and p.strip()]

def slugify(s: str):
    s = str(s).strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s if s else "na"

def normalize_therapy(drug_class: str, drug_subclass: str):
    base = (drug_class or "").strip()
    sub = (drug_subclass or "").strip()
    if "Antibody-Drug Conjugates" in sub:
        return "Antibody Drug Conjugates (ADC)"
    if base.lower().startswith("immune checkpoint inhibitors") or "Immune Checkpoint" in base:
        return "Immune Checkpoint Inhibitors (ICI)"
    if base.lower().startswith("targeted therapy") or "Targeted therapy" in base:
        return "Targeted therapy"
    if "Cytotoxic" in base:
        return "Cytotoxic chemotherapy"
    return base if base else "Uncategorized"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", required=True, help="Ontology_ChemoDERMA_final(V3).xlsx")
    ap.add_argument("--sheet", default="Sheet1")
    ap.add_argument("--outdir", default=".")
    args = ap.parse_args()

    df = pd.read_excel(args.xlsx, sheet_name=args.sheet)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].astype(str).replace("nan", np.nan)

    df["Drug Class_"] = df["Drug Class_"].astype(str).str.strip()
    df["Drug Sub Class"] = df["Drug Sub Class"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df["Phenotype"] = df["Phenotype"].astype(str).str.strip()
    df["Therapy Class"] = df.apply(lambda r: normalize_therapy(r.get("Drug Class_",""), r.get("Drug Sub Class","")), axis=1)

    root = {"id":"root","name":"ChemoDERMA ontology","type":"root","children":[]}
    therapy_order = [
        "Targeted therapy",
        "Immune Checkpoint Inhibitors (ICI)",
        "Cytotoxic chemotherapy",
        "Antibody Drug Conjugates (ADC)"
    ]
    therapies = list(dict.fromkeys(therapy_order + sorted([t for t in df["Therapy Class"].dropna().unique() if t not in therapy_order])))

    for t in therapies:
        subdf = df[df["Therapy Class"]==t]
        if subdf.empty:
            continue
        tnode = {"id":f"class:{slugify(t)}","name":t,"type":"therapy_class","children":[]}
        for sc in sorted(subdf["Drug Sub Class"].dropna().unique(), key=lambda x: str(x).lower()):
            scdf = subdf[subdf["Drug Sub Class"]==sc]
            scnode = {"id":f"subclass:{slugify(t)}:{slugify(sc)}","name":sc,"type":"drug_subclass","children":[]}
            scdf = scdf.sort_values("Phenotype", key=lambda s: s.str.lower())
            for _, r in scdf.iterrows():
                p = str(r.get("Phenotype","")).strip()
                if not p or p.lower()=="nan":
                    continue
                pnode = {
                    "id":f"phenotype:{slugify(t)}:{slugify(sc)}:{slugify(p)}",
                    "name":p,
                    "type":"phenotype",
                    "cut_id": None if pd.isna(r.get("CUT ID")) else str(r.get("CUT ID")).strip(),
                    "incidence": None if pd.isna(r.get("Incidence")) else str(r.get("Incidence")).strip(),
                    "tti": None if pd.isna(r.get("TTI (Time to Onset)")) else str(r.get("TTI (Time to Onset)")).strip(),
                    "management_prevention": None if pd.isna(r.get("Management & Prevention")) else str(r.get("Management & Prevention")).strip(),
                    "drug_examples_raw": None if pd.isna(r.get("Specific drug examples")) else str(r.get("Specific drug examples")).strip(),
                    "drug_examples": split_drugs(r.get("Specific drug examples"))
                }
                scnode["children"].append(pnode)
            tnode["children"].append(scnode)
        root["children"].append(tnode)

    flat=[]
    for tnode in root["children"]:
        for scnode in tnode["children"]:
            for pnode in scnode["children"]:
                flat.append({
                    "therapy_class": tnode["name"],
                    "drug_subclass": scnode["name"],
                    "phenotype": pnode["name"],
                    "cut_id": pnode["cut_id"],
                    "incidence": pnode["incidence"],
                    "tti": pnode["tti"],
                    "management_prevention": pnode["management_prevention"],
                    "drug_examples": pnode["drug_examples"],
                    "drug_examples_raw": pnode["drug_examples_raw"],
                })

    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir,"chemoderma_tree.json"),"w",encoding="utf-8") as f:
        json.dump(root,f,ensure_ascii=False,indent=2)
    with open(os.path.join(args.outdir,"chemoderma_flat.json"),"w",encoding="utf-8") as f:
        json.dump(flat,f,ensure_ascii=False,indent=2)

    print("Wrote chemoderma_tree.json and chemoderma_flat.json")

if __name__ == "__main__":
    main()
