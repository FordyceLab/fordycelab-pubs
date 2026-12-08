"""Refresh the Data page Code block (squarespace/data-page-code-block.html): fallback numbers and citations from stats.json.
   build_data_block.py <block.html> <stats.json> <out.html>   (idempotent)"""
import json, re, sys
src, stats_path, out = sys.argv[1:4]
t = open(src, encoding="utf8").read()
S = json.load(open(stats_path, encoding="utf8"))
fb = {k: S[k] for k in ("total", "total_label", "studies", "protein_systems", "technologies", "rows_in_master_csv", "by_type", "by_technology")}
fb["papers"] = [{k: p[k] for k in ("year", "title", "journal", "badge", "desc", "doi")} for p in S["papers"]]
def js(o, ind=4):
    lines = ["  var FALLBACK = {"]
    scal = ", ".join("%s: %s" % (k, json.dumps(fb[k])) for k in ("total", "total_label", "studies", "protein_systems", "technologies", "rows_in_master_csv"))
    lines.append("    " + scal + ",")
    for key in ("by_type", "by_technology", "papers"):
        lines.append("    %s: [" % key)
        items = fb[key]
        for i, it in enumerate(items):
            lines.append("      " + json.dumps(it, ensure_ascii=False) + ("," if i < len(items) - 1 else ""))
        lines.append("    ]" + ("," if key != "papers" else ""))
    lines.append("  };")
    return "\n".join(lines)
a = t.index("  var FALLBACK = {"); b = t.index("  // ===== Animated Counters")
t = t[:a] + js(fb) + "\n\n" + t[b:]
t = re.sub(r"\(the numbers as of [^)]*\)", "(the numbers as of %s)" % S["updated"], t)
old = "<div class=\"fdp-paper-title\">${paper.title} &mdash;<em>${paper.journal}</em><span class=\"fdp-paper-badge\">${paper.badge}</span></div>"
new = "<div class=\"fdp-paper-title\">${paper.title} &mdash;<em>${paper.doi ? '<a href=\"https://doi.org/' + paper.doi + '\" target=\"_blank\" rel=\"noopener\">' + paper.journal + '</a>' : paper.journal}</em><span class=\"fdp-paper-badge\">${paper.badge}</span></div>"
if old in t:
    assert t.count(old) == 1
    t = t.replace(old, new)
assert t.count(new) == 1
for key in ("total", "studies", "protein_systems", "technologies"):
    t, n = re.subn(r'(data-key="%s" data-target=")\d+(")' % key, lambda m: m.group(1) + str(S[key]) + m.group(2), t)
    assert n == 1
mb = max(1, round(S["rows_in_master_csv"] * 220 / 1e6))
t, n = re.subn(r'(id="fdp-master-size">)\([^<]*\)(</span>)', lambda m: "%s(%s rows &middot; ~%d MB)%s" % (m.group(1), "{:,}".format(S["rows_in_master_csv"]), mb, m.group(2)), t)
assert n == 1
open(out, "w", encoding="utf8").write(t)
print("written", out, len(t))
