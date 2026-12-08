"""Replace the preprint-era MAX rows (Hastings2024_bioRxiv) in the data portal with the dataset rebuilt from the
published Nature Communications data (rows.json from build_hastings.py).   apply_hastings.py <rows.json>"""
import json, sys, pathlib, collections
portal = pathlib.Path.home() / "data-portal"
OLD, NEW = "Hastings2024_bioRxiv", "Hastings2025_NatComm"
new = json.load(open(sys.argv[1]))
assert all(r["p"] == NEW and r["y"] == "2025" for r in new)
assert all(ord(ch) < 128 for r in new for v in r.values() for ch in v)
data = json.loads((portal / "data.json").read_text())
idx = [i for i, r in enumerate(data) if r["p"] == OLD]
assert len(idx) == 3480 and idx[-1] - idx[0] + 1 == len(idx), (len(idx), idx[:1], idx[-1:])
assert not any(r["p"] == NEW for r in data)
final = data[:idx[0]] + new + data[idx[-1] + 1:]
assert len(final) == len(data) - 3480 + len(new)
others_before = collections.Counter(r["p"] for r in data if r["p"] != OLD)
others_after = collections.Counter(r["p"] for r in final if r["p"] != NEW)
assert others_before == others_after
with open(portal / "data.json", "w") as f:
    f.write("[\n")
    for i, r in enumerate(final):
        f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":"))); f.write(",\n" if i < len(final) - 1 else "\n")
    f.write("]\n")
chk = json.loads((portal / "data.json").read_text())
assert chk == final
meta = json.loads((portal / "paper_meta.json").read_text(), object_pairs_hook=collections.OrderedDict)
out = collections.OrderedDict()
for k, v in meta.items():
    if k == OLD:
        out[NEW] = collections.OrderedDict([
            ("title", "Hastings*, Aditham* et al."), ("year", 2025), ("journal", "Nature Communications"),
            ("badge", "{:,} <i>K</i><sub>d</sub>/&Delta;&Delta;<i>G</i>/<i>k</i><sub>off</sub>/<i>k</i><sub>on</sub>".format(len(new))),
            ("desc", "MAX-DNA binding: <i>K</i><sub>d</sub> and &Delta;&Delta;<i>G</i> for 236 MAX variants across 6 E-box motifs; <i>k</i><sub>off</sub> and inferred <i>k</i><sub>on</sub> for MAX and Pho4 variants (k-STAMMP)"),
            ("doi", "10.1038/s41467-024-55672-2")])
    else:
        out[k] = v
assert NEW in out
(portal / "paper_meta.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
print("data.json: %d -> %d rows; %s: %d rows replaced by %s: %d rows" % (len(data), len(final), OLD, 3480, NEW, len(new)))
