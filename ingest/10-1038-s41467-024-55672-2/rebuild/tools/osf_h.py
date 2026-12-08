import csv, sys, collections, statistics, os, ast
sys.path.insert(0, sys.argv[1])
import xl
sd = xl.sheets(os.path.join(sys.argv[2], "MOESM8.xlsx"))
def lst(s):
    try: return [float(x) for x in ast.literal_eval(str(s).strip())]
    except Exception: return None
kd = {}
for r in sd["3b, 3e-f, 4e-h"][1:]:
    if len(r) >= 3 and r[1] and lst(r[0]): kd[(r[1], r[2])] = lst(r[0])
def load(path):
    import re
    rd = csv.DictReader(open(path, newline=""))
    cols = [h for h in rd.fieldnames if h.startswith("kd_raw_")] or [h for h in rd.fieldnames if re.fullmatch(r"kd(_\d+)?", h)]
    devs = cols
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    seen = collections.defaultdict(set)
    for r in rd:
        v = r["Onum"]
        for d in devs:
            x = r.get(d, "")
            if x in ("", "nan", "NaN"): continue
            if (d, x) not in seen[v]:
                seen[v].add((d, x)); per[v][d].append(float(x))
    return devs, per
import glob
D = sys.argv[3]
FILES = {"CACGTG": "MAX_CCACGTGA_offset_summary.csv", "AACGTG": "MAX_CAACGTGA_offset_summary.csv", "CGCGTG": "MAX_CCGCGTGA_offset_summary.csv",
         "CATGTG": "MAX_CCATGTGA_100mM_offset_summary.csv", "CACGCG": "MAX_CCACGCGA_100mM_offset_summary.csv", "CACGTT": "MAX_CCACGTTA_offset_summary.csv"}
for motif, fn in FILES.items():
    devs, per = load(os.path.join(D, fn))
    wt = per["WT"]
    allwt = [x for d in devs for x in wt[d]]
    print("=====", motif, "devices", devs, "variants", len(per), "| WT n per device", {d: len(wt[d]) for d in devs}, "total", len(allwt), "median", round(statistics.median(allwt), 1))
    ok = bad = 0; ex = []; notin = []
    for v in per:
        s = kd.get((v, motif))
        if s is None:
            n = sum(len(per[v][d]) for d in devs)
            if n: notin.append((v, n))
            continue
        if v == "WT" and motif != "CACGTG": continue
        o = sorted(x for d in devs for x in per[v][d]); ss = sorted(s)
        if len(o) == len(ss) and all(abs(a - b) <= 1e-4 * b + 0.01 for a, b in zip(o, ss)): ok += 1
        else:
            bad += 1
            if len(ex) < 3: ex.append((v, len(o), len(ss), [round(x) for x in o[:8]], [round(x) for x in ss[:8]]))
    print("   OSF == Source Data:", ok, "| differ:", bad, ex)
    print("   in OSF with data but not in Source Data:", notin[:14])
    print("   in Source Data but not OSF:", [k[0] for k in kd if k[1] == motif and k[0] not in per])
