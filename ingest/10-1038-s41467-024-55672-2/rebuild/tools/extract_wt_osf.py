"""Extract WT MAX replicate Kd lists for the five non-cognate E-box motifs from the paper's OSF repository tables
(osf.io/jmz8t, Data/BindingAffinityDatasets/MAX_*_offset_summary.csv) -> wt_osf.json.
The WT rows for these motifs in the journal Source Data file (sheet '3b, 3e-f, 4e-h') repeat the D135N row above them."""
import csv, sys, os, json, collections
D, out = sys.argv[1], sys.argv[2]
FILES = {"AACGTG": "MAX_CAACGTGA_offset_summary.csv", "CGCGTG": "MAX_CCGCGTGA_offset_summary.csv",
         "CATGTG": "MAX_CCATGTGA_100mM_offset_summary.csv", "CACGTT": "MAX_CCACGTTA_offset_summary.csv"}
res = {}
for motif, fn in FILES.items():
    rd = csv.DictReader(open(os.path.join(D, fn), newline=""))
    cols = [h for h in rd.fieldnames if h.startswith("kd_raw_")]
    seen = set(); vals = []
    for r in rd:
        if r["Onum"] != "WT": continue
        for c in cols:
            x = r.get(c, "")
            if x in ("", "nan", "NaN") or (c, x) in seen: continue
            seen.add((c, x)); vals.append(float(x))
    res[motif] = {"file": fn, "devices": [c.replace("kd_raw_", "") for c in cols], "kd_nM": vals}
    print(motif, fn, "n", len(vals))
json.dump(res, open(out, "w"), indent=1)
