# adamgeorge.me — static site

A plain HTML/CSS/JS personal academic site for **Adam George**, served as static
files on GitHub Pages. No framework and no build step for the site itself — just
open the files or upload them to any static host. (The downloadable PDF CV is the
one generated artifact; see [The PDF CV](#the-pdf-cv) below.)

## File structure

```
.
├── index.html            Home — name, bio, photo, selected publications
├── projects.html         Project work — DEFINE country models + DEFINE-UK channels
├── cv.html               CV — the single source of truth for CV content
├── contact.html          Contact — SOAS email
├── 404.html              Custom not-found page (served by GitHub Pages)
├── style.css             Single shared stylesheet for every page
├── nav.js                Mobile menu toggle (the only JS on the site)
├── sitemap.xml           Sitemap for search engines
├── robots.txt            Crawler directives → points to the sitemap
├── CNAME                 Custom-domain file for GitHub Pages (adamgeorge.me)
├── build_cv.py           Generates the PDF CV from cv.html (see below)
├── Adam-George-CV.tex    GENERATED from cv.html — do not hand-edit
├── Adam-George-CV.pdf    GENERATED — the downloadable CV
├── .claude/launch.json   Local-preview config (python http.server)
└── assets/
    ├── profile.jpg                Portrait — home page + social-card image
    ├── favicon.svg                Favicon (AG monogram)
    ├── define-uk-structure.png    DEFINE-UK model structure diagram
    └── define-uk-channels.png     DEFINE-UK channels diagram
```

Every page shares the same header/nav and footer markup and the same `style.css`,
so to change the look site-wide you edit one CSS file. To add a nav item, add the
`<li>` to the `.nav-links` list on each page.

## The PDF CV

The single source of truth for the CV is **`cv.html`** (the page shown on the
site). The downloadable `Adam-George-CV.pdf` is **generated from it** by
`build_cv.py`, which parses `cv.html` and renders it into a LaTeX (RenderCV)
template. Edit the CV on the page, rebuild, and the PDF expands to match — you
never hand-edit the `.tex`.

To update the CV:

1. Edit `cv.html` (add a publication, a role, a talk, …).
2. Run:
   ```
   python build_cv.py
   ```
3. This regenerates `Adam-George-CV.tex` and `Adam-George-CV.pdf`.

**Requirements:** Python 3 (standard library only) and a LaTeX engine (`pdflatex`,
e.g. MiKTeX or TeX Live). Header details (name, email, LinkedIn, Google Scholar,
ORCID) live in the `CONFIG` block at the top of `build_cv.py`; the "Last updated"
date is stamped automatically at build time.

## Previewing locally

Double-click `index.html`, or run a local server from the project folder:

```
python -m http.server 8000
```

then visit `http://localhost:8000`.

## Hosting (GitHub Pages)

1. Push the contents of this folder to a public repo so `index.html` is at the
   repo root. The included `CNAME` already contains `adamgeorge.me`.
2. Repo → **Settings → Pages** → Source: `Deploy from a branch`, branch `main`,
   folder `/ (root)`.
3. Set the custom domain to `adamgeorge.me` and tick **Enforce HTTPS** once the
   certificate is issued.
4. Point DNS (below).
5. After it's live, submit `https://adamgeorge.me/sitemap.xml` in
   [Google Search Console](https://search.google.com/search-console) to start
   indexing.

Netlify and Cloudflare Pages also work for a static site of this size (drag-and-drop
the folder or connect the repo); both provision HTTPS automatically.

## Pointing the adamgeorge.me domain at GitHub Pages

Set these records at your DNS provider:

- Four `A` records for the apex `adamgeorge.me` →
  `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
- One `CNAME` record for `www` → `your-username.github.io`

DNS changes can take from a few minutes to ~48 hours to propagate. Once the site
resolves and HTTPS is green, you're done.
