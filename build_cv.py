#!/usr/bin/env python3
"""
build_cv.py  -  Generate Adam George's PDF CV from the website.

SINGLE SOURCE OF TRUTH = cv.html
--------------------------------
This script reads the CV content straight out of `cv.html` (the same content
shown on the website) and renders it into the RenderCV LaTeX template, then
compiles it to `Adam-George-CV.pdf` (the file the website's download button
points at).

So: edit the CV on the website (cv.html), then run this script and the PDF
expands to match. You never hand-edit the .tex.

Usage:
    python build_cv.py

Requirements: Python 3 (standard library only) and a LaTeX engine (pdflatex).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from html.parser import HTMLParser

# ---------------------------------------------------------------------------
# Config: header / contact details (site-wide info, not part of a CV section).
# ---------------------------------------------------------------------------
NAME          = "Adam George"
EMAIL         = "ag98@soas.ac.uk"
LINKEDIN_URL  = "https://linkedin.com/in/adam-george-56853b10b"
LINKEDIN_TEXT = "adamgeorge"
SCHOLAR_URL   = "https://scholar.google.com/citations?user=ryYi6vgAAAAJ"
ORCID_URL     = "https://orcid.org/0009-0004-4148-1864"
ORCID_TEXT    = "0009-0004-4148-1864"

HERE      = os.path.dirname(os.path.abspath(__file__))
SRC_HTML  = os.path.join(HERE, "cv.html")
OUT_TEX   = os.path.join(HERE, "Adam-George-CV.tex")
OUT_PDF   = os.path.join(HERE, "Adam-George-CV.pdf")

# ---------------------------------------------------------------------------
# LaTeX helpers
# ---------------------------------------------------------------------------
_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}

def esc(text):
    """Escape LaTeX special characters in a run of plain text."""
    return "".join(_LATEX_ESCAPES.get(c, c) for c in text)

def collapse_ws(s):
    return re.sub(r"\s+", " ", s).strip()

def highlights_group(items):
    """Return a {\\begin{highlights}...\\end{highlights}} group, or {} if empty."""
    if not items:
        return "{}"
    inner = "".join("        \\item " + it + "\n" for it in items)
    return "{\\begin{highlights}\n" + inner + "    \\end{highlights}}"

def split3(items):
    """Split a list into 3 sequential, roughly-equal chunks."""
    n, k = len(items), 3
    sizes = [n // k + (1 if i < n % k else 0) for i in range(k)]
    out, idx = [], 0
    for s in sizes:
        out.append(items[idx:idx + s])
        idx += s
    return out

# ---------------------------------------------------------------------------
# Parser: walk cv.html -> structured sections
# ---------------------------------------------------------------------------
INLINE_OPEN = {
    "strong": "\\textbf{", "b": "\\textbf{",
    "em": "\\textit{", "i": "\\textit{",
    "sup": "\\textsuperscript{",
}
INLINE_CLOSE = {"strong", "b", "em", "i", "sup", "a"}

class CVParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_main = False
        self.summary = None
        self.sections = []          # [{title, blocks:[...]}]
        self.section = None
        self.capture = None         # None | 'h2' | 'h3' | 'li' | 'body' | 'date' | 'summary'
        self.buf = []               # active inline buffer
        self.date_buf = []
        self.list_kind = None       # 'cv-list' | 'tag-list'
        self.list_items = None
        self.entry = None

    # -- helpers
    def _emit(self, frag):
        (self.date_buf if self.capture == "date" else self.buf).append(frag)

    # -- tag handlers
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "main":
            self.in_main = True
            return
        if not self.in_main:
            return

        if tag == "section" and "cv-section" in cls:
            self.section = {"title": None, "blocks": []}
        elif tag == "h2":
            self.capture, self.buf = "h2", []
        elif tag == "h3":
            self.capture, self.buf = "h3", []
        elif tag == "p" and "lead" in cls:
            self.capture, self.buf = "summary", []
        elif tag == "ul" and ("cv-list" in cls or "tag-list" in cls):
            self.list_kind = "tag-list" if "tag-list" in cls else "cv-list"
            self.list_items = []
        elif tag == "li" and self.list_items is not None:
            self.capture, self.buf = "li", []
        elif tag == "p" and "cv-entry" in cls:
            self.entry = {"date": None, "body": None}
            self.capture, self.buf = "body", []
        elif tag == "span" and "date" in cls and self.capture == "body":
            self.capture, self.date_buf = "date", []
        elif self.capture in ("h2", "h3", "li", "body", "date", "summary"):
            # inline formatting inside a captured block
            if tag == "a":
                self._emit("\\href{" + a.get("href", "") + "}{")
            elif tag in INLINE_OPEN:
                self._emit(INLINE_OPEN[tag])
            elif tag == "br":
                self._emit(" \\\\ ")

    def handle_endtag(self, tag):
        if not self.in_main:
            return
        if tag in INLINE_CLOSE and self.capture in ("h2", "h3", "li", "body", "date", "summary"):
            if tag == "span":
                pass  # handled below
            else:
                self._emit("}")
        if tag == "span" and self.capture == "date":
            self.entry["date"] = collapse_ws("".join(self.date_buf)).rstrip(":").strip()
            self.capture = "body"
        elif tag == "h2":
            self.section["title"] = collapse_ws("".join(self.buf))
            self.capture = None
        elif tag == "h3":
            self.section["blocks"].append(("h3", collapse_ws("".join(self.buf))))
            self.capture = None
        elif tag == "p" and self.capture == "summary":
            self.summary = collapse_ws("".join(self.buf))
            self.capture = None
        elif tag == "li" and self.capture == "li":
            self.list_items.append(collapse_ws("".join(self.buf)))
            self.capture = None
        elif tag == "ul" and self.list_items is not None:
            self.section["blocks"].append(("list", self.list_kind, self.list_items))
            self.list_items, self.list_kind = None, None
        elif tag == "p" and self.entry is not None:
            self.entry["body"] = collapse_ws("".join(self.buf))
            self.section["blocks"].append(("entry", self.entry))
            self.entry = None
            self.capture = None
        elif tag == "section" and self.section is not None:
            self.sections.append(self.section)
            self.section = None
        elif tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.capture in ("h2", "h3", "li", "body", "date", "summary"):
            self._emit(esc(data))

# ---------------------------------------------------------------------------
# Render parsed sections -> LaTeX body
# ---------------------------------------------------------------------------
def render_body(sections):
    out = []
    for sec in sections:
        out.append("\n    \\section{%s}\n" % sec["title"])
        for block in sec["blocks"]:
            if block[0] == "h3":
                out.append("        \\begin{onecolentry}\\textbf{%s}\\end{onecolentry}\n"
                           "        \\vspace{0.10 cm}\n" % block[1])
            elif block[0] == "list" and block[1] == "cv-list":
                items = block[2]
                inner = "".join("            \\item %s\n" % it for it in items)
                out.append("        \\begin{onecolentry}\n        \\begin{highlights}\n"
                           + inner +
                           "        \\end{highlights}\n        \\end{onecolentry}\n"
                           "        \\vspace{0.10 cm}\n")
            elif block[0] == "list" and block[1] == "tag-list":
                c1, c2, c3 = split3(block[2])
                out.append("        \\begin{threecolentry}%s%s\n        %s\n"
                           "        \\end{threecolentry}\n        \\vspace{0.10 cm}\n"
                           % (highlights_group(c2), highlights_group(c3), highlights_group(c1)))
            elif block[0] == "entry":
                e = block[1]
                if e["date"]:
                    # Entries whose body is "Title \\ [Subtitle \\] Description"
                    # (i.e. they have a bold heading line) get the full-width
                    # heading layout: title + date on one line, body below.
                    # Single-line dated entries keep the date in a right column.
                    segs = [s for s in (s.strip() for s in e["body"].split("\\\\")) if s]
                    if len(segs) >= 2:
                        title = segs[0]
                        if len(segs) >= 3:          # title \\ subtitle \\ description
                            subtitle, desc = segs[1], " \\\\ ".join(segs[2:])
                        else:                       # title \\ description (no subtitle)
                            subtitle, desc = "", segs[1]
                        out.append("        \\cventry{%s}{%s}{%s}{%s}\n        \\vspace{0.10 cm}\n"
                                   % (e["date"], title, subtitle, desc))
                    else:
                        out.append("        \\begin{twocolentry}{\\textit{%s}}\n            %s\n"
                                   "        \\end{twocolentry}\n        \\vspace{0.10 cm}\n"
                                   % (e["date"], e["body"]))
                else:
                    out.append("        \\begin{onecolentry}\n            %s\n"
                               "        \\end{onecolentry}\n        \\vspace{0.10 cm}\n"
                               % e["body"])
    return "".join(out)

def _contact(icon, url, text):
    return ("        \\mbox{\\hrefWithoutArrow{%s}{\\color{black}{\\footnotesize%s}"
            "\\hspace*{0.13cm}%s}}%%" % (url, icon, esc(text)))

def render_header(summary):
    contacts = [
        _contact("\\faEnvelope[regular]", "mailto:" + EMAIL, EMAIL),
        _contact("\\faLinkedinIn", LINKEDIN_URL, LINKEDIN_TEXT),
        _contact("\\faGraduationCap", SCHOLAR_URL, "Google Scholar"),
        _contact("\\faOrcid", ORCID_URL, ORCID_TEXT),
    ]
    sep = "\n        \\kern 0.25 cm%\n        \\AND%\n        \\kern 0.25 cm%\n"
    parts = [
        "    \\begin{header}",
        "        \\textbf{\\fontsize{24 pt}{24 pt}\\selectfont %s}" % esc(NAME),
        "",
        "        \\vspace{0.1 cm}",
        "",
        "        \\normalsize",
        sep.join(contacts),
        "    \\end{header}",
        "",
        "    \\vspace{0.3 cm}",
        "",
    ]
    if summary:
        parts.append("    " + summary)
        parts.append("")
    return "\n".join(parts)

# ---------------------------------------------------------------------------
# LaTeX template (RenderCV "classic"). @@TOKENS@@ are filled in below.
# ---------------------------------------------------------------------------
PREAMBLE = r"""\documentclass[10pt, letterpaper]{article}

\usepackage[
    ignoreheadfoot, top=2 cm, bottom=2 cm, left=2 cm, right=2 cm, footskip=1.0 cm,
]{geometry}
\usepackage{titlesec}
\usepackage{tabularx}
\usepackage{array}
\usepackage[dvipsnames]{xcolor}
\definecolor{primaryColor}{RGB}{0, 79, 144}
\usepackage{enumitem}
\usepackage{fontawesome5}
\usepackage{amsmath}
\usepackage[
    pdftitle={@@NAME@@'s CV},
    pdfauthor={@@NAME@@},
    pdfcreator={LaTeX from cv.html via build_cv.py},
    colorlinks=true,
    urlcolor=primaryColor
]{hyperref}
\usepackage[pscoord]{eso-pic}
\usepackage{calc}
\usepackage{bookmark}
\usepackage{lastpage}
\usepackage{changepage}
\usepackage{paracol}
\usepackage{ifthen}
\usepackage{needspace}
\usepackage{iftex}

\ifPDFTeX
    \input{glyphtounicode}
    \pdfgentounicode=1
    \usepackage[utf8]{inputenc}
    \usepackage{lmodern}
\fi

\AtBeginEnvironment{adjustwidth}{\partopsep0pt}
\pagestyle{empty}
\setcounter{secnumdepth}{0}
\setlength{\parindent}{0pt}
\setlength{\topskip}{0pt}
\setlength{\columnsep}{0cm}
\makeatletter
\let\ps@customFooterStyle\ps@plain
\patchcmd{\ps@customFooterStyle}{\thepage}{
    \color{gray}\textit{\small @@NAME@@ - Page \thepage{} of \pageref*{LastPage}}
}{}{}
\makeatother
\pagestyle{customFooterStyle}

\titleformat{\section}{\needspace{4\baselineskip}\bfseries\large}{}{0pt}{}[\vspace{1pt}\titlerule]
\titlespacing{\section}{-1pt}{0.3 cm}{0.2 cm}

\renewcommand\labelitemi{$\circ$}
\newenvironment{highlights}{
    \begin{itemize}[topsep=0.10 cm, parsep=0.10 cm, partopsep=0pt, itemsep=0pt, leftmargin=0.4 cm + 10pt]
}{
    \end{itemize}
}

\newenvironment{onecolentry}{
    \begin{adjustwidth}{0.2 cm + 0.00001 cm}{0.2 cm + 0.00001 cm}
}{
    \end{adjustwidth}
}

\newenvironment{twocolentry}[2][]{
    \onecolentry
    \def\secondColumn{#2}
    \setcolumnwidth{\fill, 4.5 cm}
    \begin{paracol}{2}
}{
    \switchcolumn \raggedleft \secondColumn
    \end{paracol}
    \endonecolentry
}

\newenvironment{threecolentry}[2]{
    \onecolentry
    \def\secondColumn{#1}
    \def\thirdColumn{#2}
    \setcolumnwidth{\fill, 6cm, 6cm}
    \begin{paracol}{3}
}{
    \switchcolumn \raggedleft \secondColumn
    \switchcolumn \raggedleft \thirdColumn
    \end{paracol}
    \endonecolentry
}

% Heading entry: bold title on the left with the date right-aligned on the same
% line; the institution (subtitle) sits flush-left beneath it, and the
% description is a justified paragraph at full width but slightly left-indented
% to aid readability (mirrors the indented-description layout of the classic CV).
% #1 = date, #2 = title, #3 = subtitle (may be empty), #4 = description.
% \needspace keeps the header (and at least the first body line) from being
% orphaned at the foot of a page; \\* bonds the subtitle to the title so the
% two never split across a page break.
\newcommand{\cventry}[4]{%
    \needspace{3\baselineskip}%
    \begin{onecolentry}%
        #2\hfill\textit{#1}%
        \ifthenelse{\equal{#3}{}}{}{\\*#3}%
        \par
        \ifthenelse{\equal{#4}{}}{}{\vspace{0.05 cm}{\leftskip=0.5cm #4\par}}%
    \end{onecolentry}%
}

\newenvironment{header}{
    \setlength{\topsep}{0pt}\par\kern\topsep\centering\linespread{1.5}
}{
    \par\kern\topsep
}

\newcommand{\placelastupdatedtext}{
  \AddToShipoutPictureFG*{
    \put(\LenToUnit{\paperwidth-2 cm-0.2 cm+0.05cm}, \LenToUnit{\paperheight-1.0 cm}){\vtop{{\null}\makebox[0pt][c]{
        \small\color{gray}\textit{@@LASTUPDATED@@}\hspace{\widthof{@@LASTUPDATED@@}}
    }}}
  }
}

\let\hrefWithoutArrow\href
\renewcommand{\href}[2]{\hrefWithoutArrow{#1}{\ifthenelse{\equal{#2}{}}{ }{#2 }\raisebox{.15ex}{\footnotesize \faExternalLink*}}}

\begin{document}
    \newcommand{\AND}{\unskip\cleaders\copy\ANDbox\hskip\wd\ANDbox\ignorespaces}
    \newsavebox\ANDbox
    \sbox\ANDbox{}

    \placelastupdatedtext
@@HEADER@@
@@BODY@@
\end{document}
"""

# ---------------------------------------------------------------------------
def find_pdflatex():
    exe = shutil.which("pdflatex")
    if exe:
        return exe
    guess = os.path.expandvars(r"%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe")
    return guess if os.path.exists(guess) else None

def main():
    with open(SRC_HTML, encoding="utf-8") as fh:
        html = fh.read()

    parser = CVParser()
    parser.feed(html)
    if not parser.sections:
        sys.exit("No <section class='cv-section'> blocks found in cv.html")

    last_updated = "Last updated in " + datetime.now().strftime("%B %Y")
    tex = (PREAMBLE
           .replace("@@NAME@@", NAME)
           .replace("@@LASTUPDATED@@", last_updated)
           .replace("@@HEADER@@", render_header(parser.summary))
           .replace("@@BODY@@", render_body(parser.sections)))

    header = "%% GENERATED FROM cv.html BY build_cv.py -- DO NOT EDIT BY HAND.\n" \
             "%% Edit cv.html (the website CV) and re-run: python build_cv.py\n"
    with open(OUT_TEX, "w", encoding="utf-8") as fh:
        fh.write(header + tex)
    print("Wrote", os.path.basename(OUT_TEX),
          "(%d sections)" % len(parser.sections))

    pdflatex = find_pdflatex()
    if not pdflatex:
        sys.exit("pdflatex not found - install MiKTeX/TeX Live or compile "
                 "Adam-George-CV.tex manually.")

    build = tempfile.mkdtemp(prefix="cvbuild-")
    try:
        shutil.copy(OUT_TEX, os.path.join(build, "cv.tex"))
        for i in range(2):  # two passes so the 'Page x of y' footer resolves
            subprocess.run([pdflatex, "-interaction=nonstopmode", "cv.tex"],
                           cwd=build, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pdf = os.path.join(build, "cv.pdf")
        if not os.path.exists(pdf):
            log = os.path.join(build, "cv.log")
            tail = ""
            if os.path.exists(log):
                with open(log, encoding="utf-8", errors="replace") as fh:
                    tail = "".join(l for l in fh if l.startswith("!"))[:1500]
            sys.exit("pdflatex failed.\n" + tail)
        shutil.copy(pdf, OUT_PDF)
        print("Built", os.path.basename(OUT_PDF),
              "(%.0f KB)" % (os.path.getsize(OUT_PDF) / 1024))
    finally:
        shutil.rmtree(build, ignore_errors=True)

if __name__ == "__main__":
    main()
