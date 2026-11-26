#!/usr/bin/env python3
"""
humanize.py - find what makes a piece of writing read as machine-made, and prove a rewrite kept
every fact.

  check   list the tells in a text (email, blog post, article, docs, message), strongest first,
          skipping code, commands, links, frontmatter and quotations
  compare list every number, date, name, link and quotation the rewrite dropped, and anything new
  learn   learn how you write from your own samples (one profile per kind, e.g. "email")
  show    print the profile in use and where it is

Standard library only, Python 3.9+, no network. Every check is a local rule of thumb, not an AI
detector.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tells as T  # noqa: E402

DISCLAIMER = ("These are local rules of thumb. They point at sentences worth a second look; they are not an "
              "AI detector and say nothing about how any detector would score the text.")
KINDS = ("auto", "email", "blog", "article", "docs", "message")
MIN_SAMPLES = 3

INVISIBLE = {"​": "zero-width space", "‌": "zero-width non-joiner", "‍": "zero-width joiner",
             "⁠": "word joiner", "﻿": "byte-order mark", "­": "soft hyphen",
             "‎": "direction mark", "‏": "direction mark", "‪": "direction control",
             "‫": "direction control", "‬": "direction control", "‭": "direction control",
             "‮": "direction control"}
ODD_SPACES = "              　"
EM, EN = "—", "–"
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿←-⇿]")
WORD_RE = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’][A-Za-z]+)*")
SPLIT_RE = re.compile(r"(?<=[.!?…])[\"')\]”’*_]*\s+(?=[\"'(\[“‘*_]*[A-Z0-9])")
LIST_RE = re.compile(r"^(\s*)([-*+•]|\d+[.)])\s+")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
HR_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
GREETING_RE = re.compile(r"^(hi|hello|hey|dear|good (morning|afternoon|evening))\b[^\n]{0,40}[,!:]?\s*$", re.I)
SIGNOFF_RE = re.compile(r"^(best|thanks|thank you|many thanks|cheers|regards|best regards|kind regards|warm regards|"
                        r"sincerely|warmly|all the best|talk soon|speak soon|take care)[,!.]?\s*$", re.I)
SMALL = {"a", "an", "the", "and", "or", "but", "of", "for", "to", "in", "on", "at", "by", "with", "vs", "from",
         "as", "is", "into", "via", "nor"}
LONG_FORMS = {"do not": "don't", "does not": "doesn't", "did not": "didn't", "is not": "isn't",
              "are not": "aren't", "was not": "wasn't", "were not": "weren't", "can not": "can't",
              "cannot": "can't", "will not": "won't", "would not": "wouldn't", "should not": "shouldn't",
              "could not": "couldn't", "have not": "haven't", "has not": "hasn't", "i am": "I'm",
              "it is": "it's", "that is": "that's", "there is": "there's", "you are": "you're",
              "we are": "we're", "they are": "they're", "i have": "I've", "i will": "I'll",
              "you will": "you'll", "let us": "let's"}
LONG_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, LONG_FORMS), key=len, reverse=True)) + r")\b", re.I)
CONTRACTION_RE = re.compile(r"\b(\w+n't|i'm|i've|i'll|i'd|you're|you've|you'll|you'd|we're|we've|we'll|they're|"
                            r"they've|it's|that's|there's|let's)\b", re.I)


def words(text):
    return WORD_RE.findall(text)


# ---------------------------------------------------------------- reading a document

def mask_span(chars, start, end, keep_ends=0):
    for k in range(start + keep_ends, end - keep_ends):
        if chars[k] not in "\n":
            chars[k] = "x"


def mask_inline(text):
    """Same-length copy of `text` with inline code, URLs, link targets, e-mail addresses and double-quoted
    passages replaced by x's, so the checks never read them but offsets still line up."""
    chars = list(text)
    for rx, keep in ((r"`[^`\n]+`", 1), (r"\]\([^)\s]*\)", 1), (r"<https?://[^>]+>", 1),
                     (r"https?://\S+|www\.\S+", 0), (r"\b[\w.+-]+@[\w-]+\.[\w.]+\b", 0),
                     (r"\"[^\"\n]{2,}\"", 1), (r"“[^”\n]{2,}”", 1)):
        for m in re.finditer(rx, text):
            mask_span(chars, m.start(), m.end(), keep)
    return "".join(chars)


def blocks(text, kind):
    """Split a document into blocks: {type, start (1-based line), text, masked}.

    Types: frontmatter, code, table, html, heading, hr, list (one item), quote, para, greeting, signoff.
    Only heading, list, para are read for tells; quote is a quotation and is left alone.
    """
    lines = text.split("\n")
    out = []
    i = 0
    if lines and lines[0].strip() == "---":
        for j in range(1, min(len(lines), 200)):
            if lines[j].strip() in ("---", "..."):
                out.append({"type": "frontmatter", "start": 1, "text": "\n".join(lines[:j + 1])})
                i = j + 1
                break
    para = []

    def flush():
        if para:
            start, body = para[0][0], "\n".join(t for _, t in para)
            out.append({"type": "para", "start": start, "text": body})
            para.clear()

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            flush()
            fence = s[:3]
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith(fence):
                j += 1
            out.append({"type": "code", "start": i + 1, "text": "\n".join(lines[i:j + 1])})
            i = j + 1
            continue
        if not s:
            flush()
            i += 1
            continue
        if (ln[:1] in (" ", "\t") and not para and not LIST_RE.match(ln)) or s.startswith(".. "):
            # an indented block (Markdown or reStructuredText code), or an rST directive and its body
            j = i + 1
            while j < len(lines) and (lines[j][:1] in (" ", "\t") or
                                      (not lines[j].strip() and j + 1 < len(lines) and
                                       lines[j + 1][:1] in (" ", "\t"))):
                j += 1
            out.append({"type": "html" if s.startswith(".. ") else "code", "start": i + 1,
                        "text": "\n".join(lines[i:j])})
            i = j
            continue
        if s.startswith("|") or s.startswith("<") and not s.startswith("<http"):
            flush()
            out.append({"type": "table" if s.startswith("|") else "html", "start": i + 1, "text": ln})
            i += 1
            continue
        if not para and i + 1 < len(lines) and re.match(r"^\s*([=\-~^\"'`#*+])\1{2,}\s*$", lines[i + 1]) \
                and not HR_RE.match(ln) and len(s) <= 120:
            # a Setext or reStructuredText heading: a line underlined with === or ---
            out.append({"type": "heading", "start": i + 1, "text": s, "raw": ln})
            i += 2
            continue
        if re.match(r"^\s*([=\-~^\"'`#*+])\1{2,}\s*$", ln) and i + 2 < len(lines) and \
                re.match(r"^\s*([=\-~^\"'`#*+])\1{2,}\s*$", lines[i + 2]) and lines[i + 1].strip():
            # an overlined rST title
            flush()
            out.append({"type": "heading", "start": i + 2, "text": lines[i + 1].strip(), "raw": lines[i + 1]})
            i += 3
            continue
        if HR_RE.match(ln):
            flush()
            out.append({"type": "hr", "start": i + 1, "text": ln})
            i += 1
            continue
        m = HEADING_RE.match(s)
        if m:
            flush()
            out.append({"type": "heading", "start": i + 1, "text": m.group(2).strip(), "raw": ln})
            i += 1
            continue
        if s.startswith(">"):
            flush()
            out.append({"type": "quote", "start": i + 1, "text": ln})
            i += 1
            continue
        if LIST_RE.match(ln):
            flush()
            item = [ln]
            j = i + 1
            while j < len(lines) and lines[j].strip() and not LIST_RE.match(lines[j]) \
                    and lines[j].startswith((" ", "\t")):
                item.append(lines[j])
                j += 1
            out.append({"type": "list", "start": i + 1, "text": "\n".join(item)})
            i = j
            continue
        para.append((i + 1, ln))
        i += 1
    flush()
    if kind == "email":
        prose = [b for b in out if b["type"] == "para"]
        if prose and re.match(r"^subject:", prose[0]["text"], re.I) and "\n" not in prose[0]["text"].strip():
            prose[0]["type"] = "greeting"
            prose = prose[1:]
        if prose and GREETING_RE.match(prose[0]["text"].split("\n")[0]) and "\n" not in prose[0]["text"].strip():
            prose[0]["type"] = "greeting"
        for b in out:
            if b["type"] == "para" and SIGNOFF_RE.match(b["text"].split("\n")[0].strip()):
                b["type"] = "signoff"
                for later in out[out.index(b) + 1:]:
                    if later["type"] == "para":
                        later["type"] = "signoff"
                break
    for b in out:
        if b["type"] in ("para", "list", "heading"):
            b["masked"] = mask_inline(b["text"])
    return out


def sentence_spans(masked):
    """(start, end) offsets of each sentence in a block, found on the masked text."""
    flat = masked.replace("\n", " ")
    flat = LIST_RE.sub(lambda m: " " * len(m.group(0)), flat, count=1)
    spans, pos = [], 0
    for m in SPLIT_RE.finditer(flat):
        spans.append((pos, m.start()))
        pos = m.end()
    spans.append((pos, len(flat)))
    return [(a + (len(flat[a:b]) - len(flat[a:b].lstrip())), b) for a, b in spans if flat[a:b].strip()]


def detect_kind(text, bl):
    prose = [b for b in bl if b["type"] in ("para", "list")]
    first = prose[0]["text"].split("\n")[0] if prose else ""
    if re.match(r"^subject:", first, re.I) and len(prose) > 1:
        first = prose[1]["text"].split("\n")[0]
    n = sum(len(words(b["text"])) for b in prose)
    if GREETING_RE.match(first) or re.match(r"^(hi|hey|hello|dear)\s+\w+", first, re.I):
        return "email"
    # docs means code: a code block, or headings plus inline code. Words like "run" or "API" alone are
    # just as common in blog posts about software.
    if any(b["type"] == "code" for b in bl) or (len(re.findall(r"`[^`\n]+`", text)) >= 2
                                                and any(b["type"] == "heading" for b in bl)):
        return "docs"
    if any(b["type"] == "heading" for b in bl) or n > 350:
        return "article"
    if n < 70:
        return "message"
    return "blog"


# ---------------------------------------------------------------- profile

def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "humanize"


def profile_path(arg=None, name="default"):
    if arg:
        return Path(arg).expanduser()
    env = os.environ.get("HUMANIZE_PROFILE")
    if env:
        return Path(env).expanduser()
    return config_dir() / f"profile-{name}.json"


def load_profile(path, name="default"):
    """The named profile, else the default one beside it, else None."""
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    fallback = p.with_name("profile-default.json")
    if name != "default" and fallback.exists() and not os.environ.get("HUMANIZE_PROFILE"):
        return json.loads(fallback.read_text(encoding="utf-8"))
    return None


def pct(values, q):
    if not values:
        return 0
    v = sorted(values)
    k = (len(v) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 1)


def prose_of(text, kind="blog"):
    """(sentences, masked prose text, blocks) of a text, reading only the prose blocks."""
    bl = blocks(text, kind)
    sents, prose = [], []
    for b in bl:
        if b["type"] not in ("para", "list"):
            continue
        flat = b["masked"].replace("\n", " ")
        prose.append(flat)
        sents += [flat[a:e] for a, e in sentence_spans(b["masked"])]
    return sents, " ".join(prose), bl


def build_profile(samples, name="default"):
    all_sents, all_text, used = [], [], set()
    title_case = headings = 0
    for s in samples:
        sents, prose, bl = prose_of(s)
        all_sents += sents
        all_text.append(prose)
        for sent in sents:
            for h in T.find_phrases(sent):
                used.update(raw for k, raw, *_ in T.PHRASES if k == h["key"] and re.search(raw, T.norm(sent), re.I))
        for b in bl:
            if b["type"] == "heading":
                headings += 1
                title_case += is_title_case(b["text"])
    text = " ".join(all_text)
    n = max(len(words(text)), 1)
    lengths = [len(words(s)) for s in all_sents if words(s)]
    longs = len(LONG_RE.findall(text))
    shorts = len(CONTRACTION_RE.findall(text.replace("’", "'")))
    return {
        "name": name,
        "samples": len(samples),
        "words": n,
        "sentence_words": {"p10": pct(lengths, 0.1), "median": pct(lengths, 0.5), "p90": pct(lengths, 0.9),
                           "spread": round(statistics.pstdev(lengths), 1) if len(lengths) > 1 else 0},
        "contraction_share": round(shorts / (shorts + longs), 2) if shorts + longs >= 5 else None,
        "dashes_per_100": round(dash_count(text) * 100 / n, 2),
        "semicolons_per_100": round(text.count(";") * 100 / n, 2),
        "triples_per_100": round(T.count_triples(text) * 100 / n, 2),
        "title_case_headings": headings >= 2 and title_case * 2 > headings,
        "used_tells": sorted(used),
    }


def describe(prof):
    sw = prof["sentence_words"]
    cs = prof["contraction_share"]
    lines = [
        f"- From {prof['samples']} samples, {prof['words']} words of prose.",
        f"- Sentences: usually {sw['p10']:g} to {sw['p90']:g} words, median {sw['median']:g}.",
        "- Contractions: " + ("not enough evidence" if cs is None else f"{round(cs * 100)}% of the time") + ".",
        f"- Dashes: {prof['dashes_per_100']:g} per 100 words"
        + (" (you use them, so they won't be flagged at about that rate)." if prof["dashes_per_100"] else
           " (none, so every dash in a draft is flagged)."),
        f"- Semicolons: {prof['semicolons_per_100']:g} per 100 words. Lists of three: "
        f"{prof['triples_per_100']:g} per 100 words.",
    ]
    if prof["used_tells"]:
        lines.append(f"- {len(prof['used_tells'])} entries from the tell list match your own writing, so they "
                     f"are never flagged for you.")
    return "\n".join(lines)


# ---------------------------------------------------------------- fixes

def dash_count(text):
    t = re.sub(r"(\d)\s*[" + EN + EM + r"]\s*(\d)", r"\1-\2", text)
    return t.count(EM) + t.count(EN) + len(re.findall(r"(?<=\w) -- (?=\w)", t))


def clean(text, prof=None):
    """Mechanical fixes that are always safe, outside code blocks. Returns (text, changes)."""
    changes = []
    bl = blocks(text, "blog")
    code_lines = set()
    for b in bl:
        if b["type"] in ("code", "frontmatter"):
            code_lines.update(range(b["start"], b["start"] + b["text"].count("\n") + 1))
    out = []
    counts = {}
    for n, ln in enumerate(text.split("\n"), 1):
        if n in code_lines:
            out.append(ln)
            continue
        new = []
        for i, ch in enumerate(ln):
            if ch in INVISIBLE:
                if ch == "‍" and 0 < i < len(ln) - 1 and EMOJI_RE.match(ln[i - 1]) and EMOJI_RE.match(ln[i + 1]):
                    new.append(ch)
                    continue
                counts[INVISIBLE[ch]] = counts.get(INVISIBLE[ch], 0) + 1
                continue
            if ch in ODD_SPACES:
                counts["special space"] = counts.get("special space", 0) + 1
                new.append(" ")
                continue
            new.append(ch)
        out.append("".join(new))
    text = "\n".join(out)
    for what, c in counts.items():
        changes.append({"what": f"{what} removed" if what != "special space" else "special spaces made normal",
                        "count": c, "why": "invisible, survives copy-paste, nobody types it"})
    curly = sum(text.count(c) for c in "“”")
    straight = text.count('"')
    if curly and straight:  # a mix is a sign of pasted text; make it consistent
        to_straight = straight >= curly
        if to_straight:
            text = text.replace("“", '"').replace("”", '"')
            changes.append({"what": "curly double quotes made straight", "count": curly,
                            "why": "the text mixed curly and straight quotes; most of it was straight"})
    return text, changes


# ---------------------------------------------------------------- checks

def is_title_case(heading):
    w = [x for x in re.findall(r"[A-Za-z][\w'-]*", heading)]
    if len(w) < 3:
        return False
    rest = w[1:]
    caps = [x for x in rest if x[0].isupper() and not x.isupper()]
    small_caps = [x for x in rest if x.lower() in SMALL and x[0].isupper()]
    content = [x for x in rest if x.lower() not in SMALL]
    return bool(content) and len(caps) >= max(2, len(content)) or (len(small_caps) >= 1 and len(caps) >= 2)


def check(text, kind="auto", prof=None, top=6):
    text = text.replace("\r\n", "\n")
    cleaned, fixes = clean(text, prof)
    bl0 = blocks(cleaned, "blog")
    if kind == "auto":
        kind = detect_kind(cleaned, bl0)
    bl = blocks(cleaned, kind)
    informal = kind == "message"
    skip = set((prof or {}).get("used_tells", []))
    found = []  # {line, sentence, block, hit}
    sents_all = []  # (block index, line, original sentence, masked sentence)

    def line_of(b, offset):
        return b["start"] + b["text"][:offset].count("\n")

    prose_blocks = [k for k, b in enumerate(bl) if b["type"] in ("para", "list")]
    for k in prose_blocks:
        b = bl[k]
        spans = sentence_spans(b["masked"])
        orig = b["text"].replace("\n", " ")
        flat = b["masked"].replace("\n", " ")
        ss = [(line_of(b, a), orig[a:e].strip(), flat[a:e]) for a, e in spans]
        for ln, o, m in ss:
            sents_all.append((k, ln, o, m))
            for h in T.find_phrases(m, skip):
                found.append({"line": ln, "sentence": o, "block": k, **h})
        for i, hs in T.find_shapes([m for _, _, m in ss], informal).items():
            for h in hs:
                found.append({"line": ss[i][0], "sentence": ss[i][1], "block": k, **h})
    # list items in a row behave like one paragraph for shapes such as repeated openings
    for k in [k for k, b in enumerate(bl) if b["type"] == "heading"]:
        for h in T.find_phrases(bl[k]["masked"], skip):
            if h["key"] in ("ai-word", "sales", "significance"):
                found.append({"line": bl[k]["start"], "sentence": bl[k]["text"], "block": k, **h})

    for b in bl:
        if b["type"] in ("code", "frontmatter", "quote"):
            continue
        src = b.get("raw", b["text"])
        inline = [m.span() for m in re.finditer(r"`[^`\n]+`", src)]
        for off, h in T.find_raw(src):
            if any(a <= off < z for a, z in inline):
                continue  # shown in inline code: someone discussing the tag, not a leftover
            ln = b["start"] + b["text"][:off].count("\n")
            line = cleaned.split("\n")[ln - 1].strip()
            if h["key"] == "placeholder" and re.search(r" = |==|\w\(|\);?$|^\$ |>>>", line):
                continue  # a line of code shown in prose, not a template to fill in
            found.append({"line": ln, "sentence": line, "block": bl.index(b), **h})
    doc_notes = document_checks(bl, sents_all, prof, kind, found)

    # weak tells need company: another tell (a different habit) in the same block, or a text full of tells
    strong_total = sum(1 for f in found if f["strength"] == T.STRONG)
    n_prose = max(sum(len(words(m)) for *_, m in sents_all), 1)
    full_of_tells = strong_total >= 4 and strong_total * 1000 / n_prose >= 4  # then every weak tell counts
    keys_by_block = {}
    for f in found:
        keys_by_block.setdefault(f["block"], set()).add(f["key"])
    listed, quiet = [], []
    for f in found:
        company = len(keys_by_block.get(f["block"], set()) - {f["key"]}) >= 1 or full_of_tells
        if f["strength"] == T.STRONG or company:
            listed.append(f)
        else:
            quiet.append(f)
    if informal:
        distinct = {f["key"] for f in listed}
        if len(distinct) < 2 and not any(f["key"] in ("chatbot", "cutoff") for f in listed):
            quiet += listed
            listed = []

    rewrite = []
    for f in sorted(listed, key=lambda f: (f["line"], f["strength"] != T.STRONG)):
        if rewrite and rewrite[-1]["sentence"] == f["sentence"]:
            if f["hint"] not in [h["hint"] for h in rewrite[-1]["hits"]]:
                rewrite[-1]["hits"].append(f)
            continue
        rewrite.append({"line": f["line"], "sentence": f["sentence"], "hits": [f]})
    for r in rewrite:
        r["strength"] = T.STRONG if any(h["strength"] == T.STRONG for h in r["hits"]) else T.WEAK

    unlike = voice_flags(sents_all, prof, kind) if prof else []
    n_words = sum(len(words(m)) for _, _, _, m in sents_all)
    left_alone = {t: sum(1 for b in bl if b["type"] == t) for t in ("code", "quote", "table", "frontmatter")}
    left_alone["quotations"] = sum(len(re.findall(r"\"[^\"\n]{2,}\"|“[^”\n]{2,}”", bl[k]["text"]))
                                   for k in prose_blocks)
    n_strong = sum(1 for r in rewrite if r["strength"] == T.STRONG)
    if not rewrite and not doc_notes["flags"]:
        verdict = "No tells found. Leave it as it is."
    elif n_strong == 0 and not doc_notes["strong"]:
        verdict = "Only minor tells. A light edit at most."
    else:
        verdict = "Rewrite the listed sentences."
    return {
        "kind": kind,
        "profile": bool(prof),
        "words": n_words,
        "sentences": len(sents_all),
        "verdict": verdict,
        "rewrite": rewrite,
        "whole_text": doc_notes["flags"],
        "unlike_you": unlike[:top],
        "quiet_weak": len(quiet),
        "left_alone": {k: v for k, v in left_alone.items() if v},
        "fixed": fixes,
        "cleaned": cleaned,
        "note": DISCLAIMER,
    }


def document_checks(bl, sents_all, prof, kind, found):
    """Checks that need the whole text. Adds sentence-level hits to `found`; returns whole-text notes."""
    flags, strong = [], False
    n = max(sum(len(words(m)) for _, _, _, m in sents_all), 1)

    def add_hit(k, ln, sent, key, st, group, hint, match=""):
        found.append({"line": ln, "sentence": sent, "block": k, "key": key, "match": match or sent,
                      "strength": st, "group": group, "hint": hint})

    # dashes
    rate = (prof or {}).get("dashes_per_100")
    dash_sents = [(k, ln, o) for k, ln, o, m in sents_all if dash_count(m)]
    total = sum(dash_count(m) for *_, m in sents_all)
    if dash_sents:
        if rate:
            if total * 100 / n > rate * 2 + 0.5:
                flags.append(f"{total} dashes, about {total * 100 / n:.1f} per 100 words; you use about {rate:g}. "
                             f"Cut back to your rate.")
                strong = True
        else:
            # weak on its own: newer models often avoid dashes entirely, and many people use them
            st = T.WEAK
            for k, ln, o in dash_sents:
                add_hit(k, ln, o, "dash", st, "rhythm",
                        "a dash where a period, comma, colon or parentheses would say how the parts relate"
                        + ("" if prof else " (no profile: if you do use dashes, run learn and they'll stop "
                                           "being flagged)"), match="—")
    # lists of three
    triples = [(k, ln, o) for k, ln, o, m in sents_all if T.find_triples(m)]
    usual = (prof or {}).get("triples_per_100")
    if len(triples) >= 3 and len(triples) * 100 / n > max(0.8, (usual or 0) * 2):
        for k, ln, o in triples:
            add_hit(k, ln, o, "triad", T.STRONG, "rhythm",
                    f"one of {len(triples)} lists of three: keep the ones where the meaning has three parts")
    # bold labels and decoration in lists
    labelled = [b for b in bl if b["type"] == "list" and re.match(r"^\s*([-*+•]|\d+[.)])\s+(\*\*|__)[^*_]+"
                                                                     r"(\*\*|__)\s*:?", b["text"])]
    if len(labelled) >= 2:
        flags.append(f"{len(labelled)} list items start with a bold label (line {labelled[0]['start']} on). "
                     f"If the labels carry nothing the sentence doesn't, turn the list into prose.")
        strong = True
    bold = sum(len(re.findall(r"\*\*[^*\n]+\*\*|__[^_\n]+__", b["text"])) for b in bl if b["type"] == "para")
    if bold >= 4 and bold * 100 / n > 1.5:
        flags.append(f"{bold} bold phrases in running text. Keep bold for the one thing a skimmer must not miss.")
    deco = [b for b in bl if b["type"] in ("heading", "list") and
            EMOJI_RE.match(LIST_RE.sub("", b["text"]).strip()[:1] or " ")]
    if len(deco) >= 2:
        flags.append(f"{len(deco)} headings or list items start with an emoji or arrow (line {deco[0]['start']} "
                     f"on). Remove the decoration.")
        strong = True
    heads = [b for b in bl if b["type"] == "heading"]
    tc = [b for b in heads if is_title_case(b["text"])]
    if len(tc) >= 2 and not (prof or {}).get("title_case_headings"):
        flags.append(f"{len(tc)} headings in Title Case (line {tc[0]['start']} on). Use sentence case.")
    stock = [b for b in heads if re.match(r"^(awards and recognition|recognition|challenges and (legacy|future"
                                          r"|opportunities)|future (outlook|prospects)|legacy and impact|"
                                          r"conclusion|in conclusion)\b", b["text"].strip().lower())]
    if stock:
        flags.append("A stock section heading (" + ", ".join(f"\"{b['text']}\" line {b['start']}" for b in stock[:3])
                     + "). Name what the section actually holds, or fold it into the text.")
        strong = True
    h1 = [b for b in heads if b.get("raw", "").startswith("# ")]
    if len(h1) >= 2:
        flags.append(f"{len(h1)} top-level headings (line {h1[0]['start']} on). Use one for the title, and the "
                     f"next level down for sections.")
    hrs = [b for b in bl if b["type"] == "hr"]
    if len(hrs) >= 2 and heads and len(hrs) >= len(heads) - 1:
        flags.append(f"A horizontal rule between almost every section ({len(hrs)}). The headings already "
                     f"separate them.")
    # a heading restated by a one-line paragraph right under it
    for idx, b in enumerate(bl[:-1]):
        nxt = bl[idx + 1]
        if b["type"] == "heading" and nxt["type"] == "para" and idx + 2 < len(bl):
            nw = words(nxt["text"])
            hw = {w.lower() for w in words(b["text"]) if w.lower() not in SMALL and len(w) > 2}
            extra = {w.lower() for w in nw if w.lower() not in SMALL and len(w) > 2} - hw
            if len(nw) <= 6 and len(sentence_spans(nxt["masked"])) == 1 and \
                    ((len(extra) <= 1 and hw & {w.lower() for w in nw})
                     or (len(nw) <= 3 and nxt["text"].rstrip(".! ").lower().endswith("matters"))):
                add_hit(idx + 1, nxt["start"], nxt["text"].strip(), "heading-echo", T.STRONG, "leftover",
                        "restates the heading before the content starts: cut it")
    # the same closer ending several paragraphs; one-line punchline paragraphs
    last = {}
    for k, ln, o, m in sents_all:
        last[k] = (ln, o)
    seen = {}
    for k, (ln, o) in last.items():
        key = re.sub(r"\W+", " ", o.lower()).strip()
        if 3 <= len(words(o)) <= 10 and re.search(r"[.!]$", o):
            seen.setdefault(key, []).append((k, ln, o))
    for key, rows in seen.items():
        if len(rows) >= 2 and key:
            for k, ln, o in rows:
                add_hit(k, ln, o, "closer", T.STRONG, "staging",
                        f"the same closer ends {len(rows)} paragraphs: cut it")
    paras = [k for k, b in enumerate(bl) if b["type"] == "para"]
    # a short line that introduces a code block, list or table ("Run it:") is not a punchline
    def leads_in(k):
        nxt = bl[k + 1]["type"] if k + 1 < len(bl) else None
        return bl[k]["text"].rstrip().endswith(":") or nxt in ("code", "list", "table", "html")
    punch = [k for i, k in enumerate(paras) if i and len(words(bl[k]["text"])) <= 7
             and len(sentence_spans(bl[k]["masked"])) == 1 and not leads_in(k)
             and kind not in ("email", "message", "docs")]
    if len(punch) >= 3:
        flags.append(f"{len(punch)} one-line paragraphs after longer ones (line {bl[punch[0]]['start']} on). "
                     f"If they restate the paragraph above, cut them; if they add a fact, fold it in.")
    # rhythm
    # running prose only: headings and list items are short by nature
    lengths = [len(words(m)) for k, ln, o, m in sents_all if words(m) and bl[k]["type"] == "para"]
    if len(lengths) >= 8 and sum(lengths) >= 150:
        spread = statistics.pstdev(lengths)
        theirs = ((prof or {}).get("sentence_words") or {}).get("spread")
        if spread < 3.5 and (not theirs or spread < theirs / 2):
            flags.append(f"Every sentence is about the same length ({min(lengths)} to {max(lengths)} words). "
                         f"Vary it where the meaning allows.")
    return {"flags": flags, "strong": strong}


def voice_flags(sents_all, prof, kind):
    """Sentences least like the writer's own samples. Only with a profile."""
    out = []
    sw = prof.get("sentence_words") or {}
    cs = prof.get("contraction_share")
    for k, ln, o, m in sents_all:
        reasons, score = [], 0
        n = len(words(m))
        if sw.get("p90") and kind != "message" and n > max(sw["p90"] * 1.3, sw["p90"] + 5):
            reasons.append(f"{n} words; yours usually run up to {sw['p90']:g}")
            score += 2
        if cs is not None and cs >= 0.6:
            longs = LONG_RE.findall(m)
            if longs:
                reasons.append(f"\"{longs[0].lower()}\" where you'd write \"{LONG_FORMS[longs[0].lower()]}\"")
                score += 2
        if ";" in m and not prof.get("semicolons_per_100"):
            reasons.append("a semicolon, which you never use")
            score += 2
        if score >= 2:
            out.append({"line": ln, "sentence": o, "score": score, "reasons": reasons})
    out.sort(key=lambda r: (-r["score"], r["line"]))
    return out


# ---------------------------------------------------------------- compare

NUMBER_RE = re.compile(r"(?<![\w.])[$€£]?\d[\d,]*(?:\.\d+)?(?:\s?(?:%|percent|k|m|bn|x))?(?![\w])", re.I)
_UNITS = ("one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
          "sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|"
          "thousand|million|billion|half|third|quarter|dozen|twice|double|triple")
# spelled-out numbers ("sixty-six", "a third"), so a rewrite that drops one is caught too
SPELLED_RE = re.compile(r"\b(?:" + _UNITS + r")(?:[- ](?:" + _UNITS + r"))*\b", re.I)
CAP_SEQ_RE = re.compile(r"\b[A-Z][\w'&-]*(?:[ \t]+(?:(?:of|the|and|de|la|van|von|for)[ \t]+)?[A-Z][\w'&-]*)*")
LEAD_WORDS = {"The", "A", "An", "This", "That", "These", "Those", "It", "I", "We", "You", "He", "She", "They",
              "But", "And", "So", "Or", "If", "When", "In", "On", "At", "For", "My", "Our", "Your", "Its", "As",
              "Then", "Now", "Here", "There", "What", "Why", "How", "Who", "Each", "Every", "Some", "Most",
              "Hi", "Hey", "Hello", "Dear", "Thanks", "Best", "Yes", "No", "Not", "With", "After", "Before"}


def facts(text):
    """Things a rewrite must keep: numbers, links, e-mail addresses, handles, code, quotations, names."""
    out = {}

    def add(kind, value):
        value = value.strip(" .,;:!?")
        if value:
            out.setdefault(kind, []).append(value) if value not in out.get(kind, []) else None

    for m in re.finditer(r"https?://\S+|www\.\S+", text):
        add("link", m.group(0).rstrip(").,"))
    for m in re.finditer(r"\]\(([^)\s]+)\)", text):
        add("link", m.group(1))
    for m in re.finditer(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b", text):
        add("e-mail", m.group(0))
    for m in re.finditer(r"(?<![\w@])@[A-Za-z0-9_.]{2,}", text):
        add("handle", m.group(0))
    for m in re.finditer(r"`([^`\n]+)`", text):
        add("code", m.group(1))
    for m in re.finditer(r"\"([^\"\n]{3,})\"|“([^”\n]{3,})”", text):
        add("quotation", m.group(1) or m.group(2))
    bare = re.sub(r"https?://\S+|www\.\S+|`[^`\n]+`|\]\([^)]*\)|\b[\w.+-]+@[\w-]+\.[\w.]+\b", " ", text)
    for m in NUMBER_RE.finditer(bare):
        add("number", m.group(0))
    for m in SPELLED_RE.finditer(bare):
        add("number", m.group(0).lower())
    for m in CAP_SEQ_RE.finditer(bare):
        parts = m.group(0).split()
        while parts and parts[0] in LEAD_WORDS:
            parts = parts[1:]
        name = " ".join(parts)
        start = m.start() + m.group(0).find(parts[0]) if parts else m.start()
        if not name or len(name) < 2:
            continue
        before = bare[:start].rstrip()
        at_start = not before or before[-1] in ".!?:\n#>*-" or before.endswith(("“", '"'))
        if at_start and len(parts) == 1:
            continue  # a capital at a sentence start is not evidence of a name
        add("name", name)
    return out


def _present(value, text):
    norm = lambda s: re.sub(r"\s+", " ", s.replace("’", "'").replace("“", '"').replace("”", '"')).lower()
    return norm(value) in norm(text)


def compare(before, after):
    fb, fa = facts(before), facts(after)
    missing = {k: [v for v in vs if not _present(v, after)] for k, vs in fb.items()}
    new = {k: [v for v in vs if not _present(v, before)] for k, vs in fa.items()}
    return {"missing": {k: v for k, v in missing.items() if v}, "new": {k: v for k, v in new.items() if v},
            "kept": sum(len(v) for v in fb.values()) - sum(len(v) for v in missing.values()),
            "total": sum(len(v) for v in fb.values())}


# ---------------------------------------------------------------- output

def render(res, profile_label):
    out = ["# humanize report", ""]
    out.append(f"{res['words']} words, {res['sentences']} sentences, read as **{res['kind']}**. {res['verdict']}")
    out.append("")
    out.append(f"Profile: {profile_label}.")
    if res["left_alone"]:
        out.append("Left alone: " + ", ".join(f"{v} {k.replace('frontmatter', 'frontmatter block')}"
                                              + ("" if k == "quotations" else " block" + ("s" if v > 1 else ""))
                                              for k, v in res["left_alone"].items()).replace("block block", "block")
                   + ".")
    out.append("")
    if res["fixed"]:
        out.append("## Fixed automatically")
        out.append("")
        for f in res["fixed"]:
            out.append(f"- {f['what']}: {f['count']} ({f['why']})")
        out.append("")
    strong = [r for r in res["rewrite"] if r["strength"] == T.STRONG]
    weak = [r for r in res["rewrite"] if r["strength"] != T.STRONG]
    if strong:
        out.append(f"## Rewrite these ({len(strong)})")
        out.append("")
        out.append("Strong tells: rare in careful human writing, worth a rewrite on one sighting.")
        out.append("")
        for i, r in enumerate(strong, 1):
            out += _item(i, r)
        out.append("")
    if weak:
        out.append(f"## Also look at ({len(weak)})")
        out.append("")
        out.append("Weak tells, listed because other tells sit near them. One alone would be fine.")
        out.append("")
        for i, r in enumerate(weak, 1):
            out += _item(i, r)
        out.append("")
    if res["whole_text"]:
        out.append("## Whole text")
        out.append("")
        out += [f"- {f}" for f in res["whole_text"]]
        out.append("")
    if res["unlike_you"]:
        out.append("## Least like you")
        out.append("")
        for r in res["unlike_you"]:
            out.append(f"- line {r['line']}: \"{_short(r['sentence'])}\": " + "; ".join(r["reasons"]))
        out.append("")
    if res["quiet_weak"]:
        out.append(f"{res['quiet_weak']} weak tell(s) left unlisted: each stands alone, which is normal in "
                   f"human writing.")
        out.append("")
    out.append(res["note"])
    return "\n".join(out) + "\n"


def _short(s, n=220):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 3] + "..."


def _item(i, r):
    lines = [f"{i}. line {r['line']}: \"{_short(r['sentence'])}\""]
    for h in r["hits"]:
        m = f"\"{_short(h['match'], 60)}\": " if h["match"] and h["match"] != r["sentence"] else ""
        lines.append(f"   - {m}{h['hint']}" + (" (weak)" if h["strength"] == T.WEAK else ""))
    return lines


def render_compare(res):
    out = ["# compare", ""]
    out.append(f"Kept {res['kept']} of {res['total']} facts (numbers, dates, names, links, quotations, code).")
    out.append("")
    if res["missing"]:
        out.append("## Missing from the rewrite")
        out.append("")
        for k, vs in res["missing"].items():
            out += [f"- {k}: {v}" for v in vs]
        out.append("")
        out.append("Put each one back, or say why it was cut (a pattern that calls for cutting a whole sentence "
                   "can take a fact with it; that has to be a choice, not an accident).")
        out.append("")
    if res["new"]:
        out.append("## New in the rewrite")
        out.append("")
        for k, vs in res["new"].items():
            out += [f"- {k}: {v}" for v in vs]
        out.append("")
        out.append("Each of these must be true and known, not invented to sound specific. A spelled-out number "
                   "('three' for '3') shows up here too.")
        out.append("")
    if not res["missing"] and not res["new"]:
        out.append("Nothing missing, nothing new.")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- commands

def read_text(path):
    if path in (None, "-"):
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def split_samples(paths):
    texts = []
    for p in paths:
        p = Path(p)
        files = sorted(x for x in p.rglob("*") if x.suffix in (".txt", ".md", ".eml")) if p.is_dir() else [p]
        for f in files:
            raw = f.read_text(encoding="utf-8")
            parts = re.split(r"\n\s*={3,}\s*\n", raw) if re.search(r"\n\s*={3,}\s*\n", raw) else [raw]
            texts += [t.strip() for t in parts if len(words(t)) >= 20]
    return texts


def cmd_learn(a):
    path = profile_path(a.profile, a.name)
    samples = split_samples(a.paths)
    if a.add and path.exists():
        old = path.parent / "samples" / a.name
        if old.exists():
            samples = [f.read_text(encoding="utf-8") for f in sorted(old.glob("*.txt"))] + samples
    if not samples:
        print("No samples of 20 words or more found.", file=sys.stderr)
        return 1
    prof = build_profile(samples, a.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prof, indent=2) + "\n", encoding="utf-8")
    keep = path.parent / "samples" / a.name
    keep.mkdir(parents=True, exist_ok=True)
    for f in keep.glob("*.txt"):
        f.unlink()
    for i, s in enumerate(samples, 1):
        (keep / f"{i:02d}.txt").write_text(s + "\n", encoding="utf-8")
    print(f"Saved profile '{a.name}' to {path}\n")
    print(describe(prof))
    if len(samples) < MIN_SAMPLES:
        print(f"\nOnly {len(samples)} sample(s): a rough profile. {MIN_SAMPLES} to 10 is better.")
    return 0


def cmd_check(a):
    text = read_text(a.file)
    prof = None
    label = "none (general checks only; `learn` on 3 to 10 of your own pieces makes it fit you)"
    if not a.no_profile:
        path = profile_path(a.profile, a.name)
        prof = load_profile(path, a.name)
        if prof:
            label = f"'{prof.get('name', 'default')}' ({prof['samples']} samples)"
    res = check(text, a.kind, prof, a.top)
    report = render(res, label)
    if a.output:
        Path(a.output).write_text(res["cleaned"], encoding="utf-8")
    if a.report:
        Path(a.report).write_text(report, encoding="utf-8")
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(report)
    listed = any(r["strength"] == T.STRONG for r in res["rewrite"]) or res["whole_text"]
    return 2 if a.strict and listed else 0


def cmd_compare(a):
    res = compare(read_text(a.before), read_text(a.after))
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(render_compare(res))
    return 2 if a.strict and res["missing"] else 0


def cmd_show(a):
    path = profile_path(a.profile, a.name)
    print(f"Profile file: {path}")
    prof = load_profile(path, a.name)
    if not prof:
        print("No profile saved yet. Run: humanize.py learn <your samples>")
        return 0
    print(f"Using profile '{prof.get('name')}'.\n")
    print(describe(prof))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="humanize.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--profile", help="profile file (default: $HUMANIZE_PROFILE or "
                                         "$XDG_CONFIG_HOME/humanize/profile-<name>.json)")
        p.add_argument("--as", dest="name", default="default", help="profile name, e.g. email or blog")

    p = sub.add_parser("check", help="list the tells in a text")
    p.add_argument("file", nargs="?", help="text or Markdown file (- or nothing for stdin)")
    p.add_argument("--kind", choices=KINDS, default="auto")
    p.add_argument("-o", "--output", help="write the text with the mechanical fixes applied")
    p.add_argument("--report", help="also write the report to this file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--no-profile", action="store_true")
    p.add_argument("--strict", action="store_true", help="exit 2 when a strong tell or a whole-text note is listed")
    p.add_argument("--top", type=int, default=6)
    common(p)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("compare", help="what a rewrite dropped or added")
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true", help="exit 2 when anything is missing")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("learn", help="learn how you write from your own samples")
    p.add_argument("paths", nargs="+", help="files or folders (.txt, .md, .eml); a line of === separates "
                                           "several samples in one file")
    p.add_argument("--add", action="store_true", help="add to the saved samples instead of replacing them")
    common(p)
    p.set_defaults(func=cmd_learn)

    p = sub.add_parser("show", help="print the profile in use")
    common(p)
    p.set_defaults(func=cmd_show)

    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
