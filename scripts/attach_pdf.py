#!/usr/bin/env python3
"""attach_pdf.py - PDFs for papers.

  attach_pdf.py site <doi> [--url URL | --file PATH]   host a PDF for an entry ALREADY on the site and
                                                         set its PDF button (journal version for articles)
  attach_pdf.py prefetch                               for papers waiting on the dashboard card, fetch the
                                                         journal PDF now into pdf-inbox/ so it attaches on approval
  add --no-push to skip the git push
"""
import shutil
import sys
from pathlib import Path

from common import (CFG, PDFS, PENDING, PUBS, ROOT, first_author_of, git_commit_push, is_pdf, load_json, load_pubs,
                    log, norm_doi, renumber, save_json, slug, today)
from publish import biorxiv_pdf_urls, hosted, looks_like_preprint, publisher_pdf_urls, try_download_pdf

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = {sys.argv[i]: (sys.argv[i + 1] if i + 1 < len(sys.argv) else "") for i in range(len(sys.argv)) if sys.argv[i] in ("--url", "--file")}
args = [a for a in args if a not in opt.values()]
if "--no-push" in sys.argv:
    CFG["git_push"] = False


def site(doi):
    pubs = load_pubs()
    e = next((x for x in pubs["publications"] if (x.get("doi") or "").lower() == norm_doi(doi) or x.get("id") == doi), None)
    if not e:
        raise SystemExit("no entry with doi/id %s" % doi)
    published = e.get("type") != "preprint"
    base = slug("%s%s-%s" % (first_author_of(e["authors_html"]) or "paper", e.get("year") or "", e["title"][:40]), 70)
    dest = PDFS / (base + ("" if published else "-preprint") + ".pdf")
    PDFS.mkdir(exist_ok=True)
    if opt.get("--file"):
        src = Path(opt["--file"])
        if not is_pdf(src):
            raise SystemExit("not a PDF: %s" % src)
        if published and looks_like_preprint(src):
            print("WARNING: this file carries a preprint stamp; attaching anyway because you supplied it")
        if src.resolve() != dest.resolve():
            shutil.copy(src, dest)
        note = "from file"
    else:
        cands = [opt.get("--url")] if opt.get("--url") else []
        cands += (publisher_pdf_urls({"doi": e.get("doi")}) if published else biorxiv_pdf_urls(e.get("doi")))
        p, note = try_download_pdf(cands, dest, published=published)
        if not p:
            print("could not fetch a PDF for %s: %s" % (doi, note))
            return False
    links = [l for l in e["links"] if l["label"] != "PDF"]
    idx = 1 if links and links[0]["label"] == "web" else 0
    links.insert(idx, {"label": "PDF", "url": hosted(dest)})
    e["links"] = links
    renumber(pubs)
    pubs["updated"] = today()
    save_json(PUBS, pubs)
    log("attach_pdf: %s -> %s (%s)" % (doi, dest.name, note))
    print("attached:", dest.name, "|", note)
    print("git:", git_commit_push(ROOT, [PUBS, PDFS], "PDF for %s" % doi)[2])
    return True


def prefetch():
    inbox = ROOT / "pdf-inbox"
    inbox.mkdir(exist_ok=True)
    for it in load_json(PENDING, []):
        if it.get("type") != "article" or it.get("pdf_hosted") or not it.get("doi"):
            continue
        dest = inbox / (it["doi"].split("/")[-1] + ".pdf")
        if dest.exists() and is_pdf(dest):
            print("have   ", it["doi"], dest.name)
            continue
        cands = [it.get("pdf_url")] + it.get("pdf_candidates", []) + publisher_pdf_urls(it)
        p, note = try_download_pdf(cands, dest, published=True)
        print("FETCHED" if p else "MISSING", it["doi"], "|", it.get("venue"), "|", note[:160])


if args and args[0] == "site" and len(args) > 1:
    site(args[1])
elif args and args[0] == "prefetch":
    prefetch()
else:
    print(__doc__)
