"""Rebuild the portal's MAX entry from the published data of Hastings, Aditham, DelRosso et al.,
Nature Communications 16:636 (2025), doi 10.1038/s41467-024-55672-2.

  build_hastings.py <dir with MOESM8.xlsx (Source Data)> <wt_osf.json> <out rows.json>

Sources
  Source Data sheet '3b, 3e-f, 4e-h' : per-replicate Kd (nM), MAX variant x E-box motif (large library)
  Source Data sheet '3c, 4a, 4d'     : per-replicate ddG vs WT MAX on the same motif
  Source Data sheet '4i'             : ddG for three double mutants (follow-up library)
  Source Data sheet '5b-d'           : k-STAMMP on the kinetic cognate oligo: koff, Kd, inferred kon (MAX and Pho4)
  Source Data sheet '6a-c'           : follow-up library: Kd, koff, inferred kon for 6 MAX variants x 6 motifs
  Supplementary Table 3              : variants at the lower limit of assay detection (reported Kd is a lower limit)
  OSF jmz8t (wt_osf.json)            : WT replicate Kds for AACGTG/CGCGTG/CATGTG/CACGTT - the journal file's WT rows
                                       for the five non-cognate motifs repeat the D135N row above them
Values are median +/- SEM of the published replicates (the paper's convention); inferred kon is median +/- SD.
"""
import sys, os, ast, json, math, statistics, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xl

SRC, WT_OSF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
P, Y = "Hastings2025_NatComm", "2025"
RT = 0.5925
MOTIFS = ["CACGTG", "AACGTG", "CGCGTG", "CATGTG", "CACGCG", "CACGTT"]
OLIGO = {"CACGTG": "CCACGTGA", "AACGTG": "CAACGTGA", "CGCGTG": "CCGCGTGA", "CATGTG": "CCATGTGA", "CACGCG": "CCACGCGA", "CACGTT": "CCACGTTA"}
KIN_OLIGO = "TCACGTGA (kinetic oligo)"
LOWER = {  # Supplementary Table 3
    ("large", "CACGTG"): "R36L R35A R25W R36W R60E R25V R36V K24R R33V T124I R35H R35K R36N R36K R35L E32V R36M R36Q",
    ("large", "AACGTG"): "R35F R35H T124I R60E R25H R36K R35A L46A L46F K34V L64V R35V K24R E32K R33V L64A R35K F43V R60W R35C R36Q N29A",
    ("large", "CGCGTG"): "R60E R36Q L46A K24R R35H R35A T124I",
    ("large", "CATGTG"): "R36K T124I L46W",
    ("large", "CACGCG"): "L64V L64A R25H T124I R36A R35H R33V R60E R36K R60V V50A R36Q L46F R60A R60W R35A R35L K24R",
    ("large", "CACGTT"): "L64V R60W R36A R36L R36Q R25H F43A R35A L64A R35V K24R R60A R60V V50A L46A R35F R33V R36K R35H E32K T124I I71S D48G R35L A67V R60E L46F",
    ("followup", "CACGTG"): "A26G A30T",
    ("followup", "AACGTG"): "E32N A30T",
    ("followup", "CGCGTG"): "R35V H27VA30G A26G A30T",
    ("followup", "CATGTG"): "E32N A30T R35V",
    ("followup", "CACGCG"): "R60W H27VA30G A26G A30T",
    ("followup", "CACGTT"): "A30GK40A H27VA30G R60W A30T",
}
LOWER = {k: set(v.split()) for k, v in LOWER.items()}
LIMNOTE = "; at the lower limit of assay detection (Supplementary Table 3): reported value is a lower limit"

def lst(s):
    try:
        v = [float(x) for x in ast.literal_eval(str(s).strip())]
        return v or None
    except Exception:
        return None
def sem(v): return statistics.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else None
def sd(v): return statistics.stdev(v) if len(v) > 1 else None
def f_kd(x): return ("%.1f" % x) if x >= 100 else ("%.4g" % x)
def f_g(x): return "%.3f" % x
def f_rate(x): return "%.4g" % x
def pm_name(v):
    if v == "WT": return "WT"
    import re
    parts = re.findall(r"[A-Z]\d+[A-Z]", v)
    assert "".join(parts) == v, v
    return "/".join(parts)

def row(pw, pm, lib, lig, mt, v, u, e, et, lim, m, n):
    r = collections.OrderedDict()
    for k, x in (("p", P), ("y", Y), ("pw", pw), ("pm", pm), ("lib", lib), ("lig", lig), ("mt", mt), ("v", v), ("u", u),
                 ("e", e), ("et", et if e else ""), ("lim", lim), ("m", m), ("n", n)):
        if x not in ("", None): r[k] = x
    return r

sdw = xl.sheets(os.path.join(SRC, "MOESM8.xlsx"))
wt_osf = json.load(open(WT_OSF))
rows = []; stats = collections.Counter()

# ---------- A. equilibrium Kd, large library
kd = collections.OrderedDict()
raw = sdw["3b, 3e-f, 4e-h"]
for i, r in enumerate(raw[1:], 1):
    if len(r) >= 3 and r[1] and lst(r[0]):
        if r[1] == "WT" and r[2] != "CACGTG":
            assert r[0] == raw[i - 1][0] and raw[i - 1][1] == "D135N"      # the known copy error
            continue
        assert (r[1], r[2]) not in kd and r[2] in MOTIFS
        kd[(r[1], r[2])] = lst(r[0])
# 2b cross-check (published medians and SEMs for the cognate motif)
n2b = 0
for r in sdw["2b"][1:]:
    if len(r) >= 4 and r[3] and r[1] != "":
        v = kd[(r[3], "CACGTG")]
        assert abs(statistics.median(v) - float(r[1])) <= 1e-6 * float(r[1]) and abs(sem(v) - float(r[2])) <= 1e-6 * float(r[2]), r[3]
        n2b += 1
stats["check: Fig 2b published medians/SEMs reproduced"] = n2b
ddg = collections.OrderedDict()
for r in sdw["3c, 4a, 4d"][2:]:
    if len(r) >= 3 and r[1] and lst(r[0]):
        assert (r[1], r[2]) not in ddg
        ddg[(r[1], r[2])] = lst(r[0])
assert set(ddg) == {k for k in kd if k[0] != "WT"}
# WT reference per motif implied by the published Kd/ddG pairs
ref = {}
for m in MOTIFS:
    x = [k / math.exp(g / RT) for (v, mm), gl in ddg.items() if mm == m for k, g in zip(kd[(v, mm)], gl)]
    assert max(x) / min(x) < 1.01, (m, min(x), max(x))
    ref[m] = statistics.median(x)
assert abs(ref["CACGTG"] / statistics.median(kd[("WT", "CACGTG")]) - 1) < 1e-3
for m in MOTIFS:
    lib = "MAX mutant library"
    # WT first
    if m == "CACGTG":
        v = kd[("WT", m)]
        rows.append(row("MAX", "WT", lib, OLIGO[m], "Kd", f_kd(statistics.median(v)), "nM", f_kd(sem(v)), "SEM", "", "STAMMP",
                        "WT MAX; median of n=%d replicates (Source Data Fig. 3b); E-box motif %s" % (len(v), m)))
        stats["Kd WT (Source Data)"] += 1
    elif m in wt_osf:
        v = wt_osf[m]["kd_nM"]
        assert abs(statistics.median(v) / ref[m] - 1) < 2e-3, (m, statistics.median(v), ref[m])   # agrees with the published ddG reference
        rows.append(row("MAX", "WT", lib, OLIGO[m], "Kd", f_kd(statistics.median(v)), "nM", f_kd(sem(v)), "SEM", "", "STAMMP",
                        "WT MAX; median of n=%d replicates from the paper's OSF repository (osf.io/jmz8t, %s); E-box motif %s. The WT row for this motif in the journal Source Data file repeats the D135N row, so it is not used" % (len(v), wt_osf[m]["file"], m)))
        stats["Kd WT (OSF repository)"] += 1
    else:
        rows.append(row("MAX", "WT", lib, OLIGO[m], "Kd", f_kd(ref[m]), "nM", "", "", "", "STAMMP",
                        "WT MAX; reference Kd back-calculated from the published per-replicate Kd and ddG values (ddG = RT ln(Kd/Kd,WT)); E-box motif %s. The WT replicate list for this motif is not usable in the journal Source Data file (it repeats the D135N row)" % m))
        stats["Kd WT (back-calculated reference)"] += 1
    for (var, mm), v in kd.items():
        if mm != m or var == "WT": continue
        low = var in LOWER[("large", m)]
        rows.append(row("MAX", pm_name(var), lib, OLIGO[m], "Kd", f_kd(statistics.median(v)), "nM", f_kd(sem(v)), "SEM", "lower" if low else "", "STAMMP",
                        "Median of n=%d replicates (Source Data Fig. 3b); E-box motif %s%s" % (len(v), m, LIMNOTE if low else "")))
        stats["Kd mutant, large library"] += 1; stats["  of which lower limits"] += low
        g = ddg[(var, m)]
        assert len(g) == len(v)
        rows.append(row("MAX", pm_name(var), lib, OLIGO[m], "DDG", f_g(statistics.median(g)), "kcal/mol", f_g(sem(g)), "SEM", "lower" if low else "", "STAMMP",
                        "Median ddG relative to WT MAX on the same motif, n=%d replicates (Source Data Fig. 3c); E-box motif %s%s" % (len(g), m, LIMNOTE if low else "")))
        stats["DDG mutant, large library"] += 1
unused = {(k, x) for k, s in LOWER.items() if k[0] == "large" for x in s if (x, k[1]) not in kd}
stats["Supp Table 3 entries with no published Kd (not expressed / <3 replicates)"] = len(unused)

# ---------- B. double mutants (follow-up library), Fig. 4i
for r in sdw["4i"][1:]:
    if len(r) >= 3 and r[0] and lst(r[1]):
        g = lst(r[1]); m = r[2]; low = r[0] in LOWER[("followup", m)]
        rows.append(row("MAX", pm_name(r[0]), "MAX follow-up library", OLIGO[m], "DDG", f_g(statistics.median(g)), "kcal/mol", f_g(sem(g)), "SEM", "lower" if low else "", "STAMMP",
                        "Double mutant; median ddG relative to WT MAX on the same motif, n=%d replicates (Source Data Fig. 4i); E-box motif %s%s" % (len(g), m, LIMNOTE if low else "")))
        stats["DDG double mutants (Fig. 4i)"] += 1; stats["  of which lower limits"] += low

# ---------- C. kinetics on the cognate kinetic oligo (Fig. 5b-d), MAX and Pho4
seen = set()
for r in sdw["5b-d"][4:]:
    if len(r) < 5 or r[0] not in ("MAX", "Pho4") or not r[1]: continue
    tf, var = r[0], r[1].strip(); assert (tf, var) not in seen; seen.add((tf, var))
    kon, koff, kdl = lst(r[2]), lst(r[3]), lst(r[4])
    lib = "%s mutant library" % tf
    who = ("WT %s; " % tf) if var == "WT" else ""
    if koff:
        rows.append(row(tf, pm_name(var), lib, KIN_OLIGO, "koff", f_rate(statistics.median(koff)), "s-1", f_rate(sem(koff)) if sem(koff) else "", "SEM", "", "k-STAMMP",
                        "%sMacroscopic dissociation rate; median of n=%d replicates (Source Data Fig. 5b-d); cognate E-box CACGTG" % (who, len(koff))))
        stats["koff %s (kinetic oligo)" % tf] += 1
    if kdl:
        rows.append(row(tf, pm_name(var), lib, KIN_OLIGO, "Kd", f_kd(statistics.median(kdl)), "nM", f_kd(sem(kdl)) if sem(kdl) else "", "SEM", "", "STAMMP (k-STAMMP devices)",
                        "%sEquilibrium Kd measured on the k-STAMMP devices before dissociation; median of n=%d replicates (Source Data Fig. 5b-d); cognate E-box CACGTG" % (who, len(kdl))))
        stats["Kd %s (kinetic oligo)" % tf] += 1
    if kon:
        rows.append(row(tf, pm_name(var), lib, KIN_OLIGO, "kon", f_rate(statistics.median(kon)), "M-1s-1", f_rate(sd(kon)) if sd(kon) else "", "SD", "", "k-STAMMP",
                        "%sInferred apparent on-rate (koff/Kd, two-state assumption); median of %d published inferred values (Source Data Fig. 5b-d); cognate E-box CACGTG" % (who, len(kon))))
        stats["kon %s (kinetic oligo, inferred)" % tf] += 1

# ---------- D. follow-up library kinetics across motifs (Fig. 6a-c)
for r in sdw["6a-c"][5:]:
    if len(r) < 2 or not r[0] or r[1] not in MOTIFS: continue
    var, m = r[0], r[1]
    kdl, koff, kon = (lst(r[j]) if len(r) > j else None for j in (2, 3, 4))
    lib = "MAX follow-up library"; who = "WT MAX; " if var == "WT" else ""
    low = var in LOWER[("followup", m)]
    if kdl:
        rows.append(row("MAX", pm_name(var), lib, OLIGO[m], "Kd", f_kd(statistics.median(kdl)), "nM", f_kd(sem(kdl)) if sem(kdl) else "", "SEM", "lower" if low else "", "STAMMP (k-STAMMP devices)",
                        "%sFollow-up library; median of n=%d replicates (Source Data Fig. 6a-c); E-box motif %s%s" % (who, len(kdl), m, LIMNOTE if low else "")))
        stats["Kd follow-up library (Fig. 6)"] += 1
    if koff:
        rows.append(row("MAX", pm_name(var), lib, OLIGO[m], "koff", f_rate(statistics.median(koff)), "s-1", f_rate(sem(koff)) if sem(koff) else "", "SEM", "", "k-STAMMP",
                        "%sFollow-up library; macroscopic dissociation rate, median of n=%d replicates (Source Data Fig. 6a-c); E-box motif %s" % (who, len(koff), m)))
        stats["koff follow-up library (Fig. 6)"] += 1
    if kon:
        rows.append(row("MAX", pm_name(var), lib, OLIGO[m], "kon", f_rate(statistics.median(kon)), "M-1s-1", f_rate(sd(kon)) if sd(kon) else "", "SD", "", "k-STAMMP",
                        "%sFollow-up library; inferred apparent on-rate (koff/Kd), median of %d published inferred values (Source Data Fig. 6a-c); E-box motif %s" % (who, len(kon), m)))
        stats["kon follow-up library (Fig. 6, inferred)"] += 1

# ---------- sanity
keys = collections.Counter((r["pw"], r.get("pm", ""), r["lib"], r["lig"], r["mt"]) for r in rows)
assert max(keys.values()) == 1, [k for k, c in keys.items() if c > 1][:5]
for r in rows:
    float(r["v"]); assert float(r["v"]) > 0 or r["mt"] == "DDG"
    if "e" in r: assert float(r["e"]) >= 0 and r.get("et")
json.dump(rows, open(OUT, "w"), ensure_ascii=False)
print("rows", len(rows))
for k, v in stats.items(): print("  %-70s %d" % (k, v))
print("  by type:", dict(collections.Counter(r["mt"] for r in rows)))
print("  by protein:", dict(collections.Counter(r["pw"] for r in rows)))
print("  WT reference Kd per motif (nM):", {m: round(x, 1) for m, x in ref.items()})
