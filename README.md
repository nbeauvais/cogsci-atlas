# CogSci Researcher Atlas

A searchable directory of cognitive science researchers, filterable by topic, institute and country. It has four views: a list of researchers, a topic index, a network (researchers ↔ topics, co-authorship, or PhD supervision) and a world map. Topics are grouped into nine fields by cognitive function; approaches (methods) are a separate, cross-cutting filter.

The site is static: one `index.html` plus two data files. It needs no build step.

```
index.html                  the page (HTML, CSS and JavaScript)
data/researchers.json       the researchers, the only file you normally edit
data/countries-110m.json    world geography for the map (Natural Earth, via world-atlas)
.nojekyll                   tells GitHub Pages to serve the files as they are
```

## Publish on GitHub Pages

1. On GitHub, create a new public repository, for example `cogsci-atlas`.
2. Upload the contents of this folder to the root of the repository: `index.html`, `README.md`, `.nojekyll` and the `data` folder. Choose **Add file → Upload files** and drag them in, then commit.
3. Go to **Settings → Pages**. Under **Build and deployment**, set Source to **Deploy from a branch**, Branch to `main` and folder to `/ (root)`. Save.
4. After a minute or two the site is live at `https://<your-username>.github.io/cogsci-atlas/`.

Or from a terminal:

```bash
cd cogsci-atlas            # this folder
git init && git add . && git commit -m "CogSci Researcher Atlas"
git branch -M main
git remote add origin https://github.com/<your-username>/cogsci-atlas.git
git push -u origin main
```

Then enable Pages as in step 3.

## Edit the data

Every researcher is one object in `data/researchers.json`:

```json
{
 "name": "Wim De Neys",
 "affiliation": "CNRS / LaPsyDÉ, Université Paris Cité, Paris",
 "country": "France",
 "city": "Paris",
 "lat": 48.857, "lng": 2.352,
 "topics": ["reasoning", "dual-process", "judgment & heuristics", "moral cognition"],
 "methods": ["computational modeling"],
 "bio": "One sentence on what they work on.",
 "known_for": "A well-known work (year)",
 "website": "https://…",
 "scholar": "https://scholar.google.com/citations?user=XXXXXXXXXXXX",
 "deceased": false,
 "source": "verified",
 "institute": "LaPsyDÉ (Université Paris Cité)",
 "keywords": ["dual-process", "logical intuitions"],
 "coauthors": ["Bence Bago", "Gordon Pennycook"]
}
```

- `topics` must come from the fixed list in `index.html` (the `FAMILIES` constant). A topic that isn't on that list is ignored. To add a topic, add it to a family there.
- `methods` lists how the person works, separately from what they study. It must come from the `METHODS` list in `index.html`: "cognitive neuroscience", "neural circuits & recordings", "computational modeling" or "Bayesian models".
- `coauthor_papers` is optional: `{"Other name": [{"t": "Title", "v": "Journal", "y": 2020, "u": "https://pubmed.ncbi.nlm.nih.gov/…"}]}`. It records the shared paper behind a co-author link; the profile shows the journal and year next to that co-author, linked to the paper, with the title on hover.
- `coauthors` lists research co-authors (shared journal or conference papers only), with names exactly as they appear in other entries. Listing a link on one side is enough; the page adds the reverse link itself.
- `lat`/`lng` place the city dot on the world map. Researchers who share a city should use the same coordinates.
- `source` is `"verified"` once the website and Scholar links have been checked. Any other value (`"coauthor"`, `"wikipedia"`) means the links are still pending; those entries show "pending" instead of "No website".
- `website` and `scholar` can be `null`.
- `institute` feeds the Institute filter. Use the same spelling for everyone in a lab.
- `keywords` are free-form and searchable; clicking one on a profile searches for it.
- `via` is optional. `"parisneuro"` marks entries drawn from the [ParisNeuro](https://parisneuro.fr/) directory and shows a credit on the profile. `"wikipedia"` marks entries from Wikipedia's list of cognitive scientists; add a `"wikipedia"` field with the article URL to show a link to it. `"oecs"` marks entries found through the [Open Encyclopedia of Cognitive Science](https://oecs.mit.edu/); it is not shown on the page.
- `check` is optional. It holds a short caveat shown in the profile panel.

Commit the edited file and GitHub Pages republishes within a minute or two.

## Let visitors suggest entries

Every profile has a "Suggest a correction" button, and the footer has "Suggest a researcher". Both open a form that builds the entry as JSON. Visitors can copy it. To let them open it as a pre-filled GitHub issue instead, set your repository near the top of the script in `index.html`:

```js
const REPO = "your-username/cogsci-atlas";
```

Suggestions then arrive in the repository's Issues tab, labelled `suggestion` (create that label once under Issues → Labels).

### Turn suggestions into pull requests automatically

The workflow in `.github/workflows/suggestion-to-pr.yml` reads every issue whose title starts with "New researcher:" or "Correction:", applies the suggestion to `data/researchers.json` on a new branch, and opens a pull request that closes the issue when merged. It also comments on the issue with a link, or explains what it could not apply. Editing the issue updates the pull request.

One-time setup: in the repository, go to **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions** and tick **Allow GitHub Actions to create and approve pull requests**.

The script (`.github/scripts/apply_suggestion.py`) only accepts topics and approaches listed in `index.html`, checks that links are web addresses and that Scholar links are profile links, refuses duplicates, and reuses coordinates from someone in the same city. New entries arrive with `source` set to `"pending"` and an empty `institute`: fill those in on the pull request's branch, then merge.

## Preview locally

The page loads its data with `fetch`, so opening `index.html` by double-clicking won't work. Serve the folder instead:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

## License and credits

**Code.** `index.html` is released under the [GNU General Public License v3.0](LICENSE) (GPL-3.0-or-later), Copyright (C) 2026 Nicolas Beauvais. If you share a modified version, you must release it under the same license.

**Data.** `data/researchers.json` is released under [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). You may reuse and adapt it if you credit "CogSci Researcher Atlas, Nicolas Beauvais". One exception: the keywords of entries marked `"via": "parisneuro"` come from the [ParisNeuro](https://parisneuro.fr/) directory ([source repository](https://github.com/jmourabarbosa/compneuroparis)). They are reused here with credit and are not covered by this license.

**Facts about researchers.** Names, affiliations and public profile links describe people's public academic activity. If you are listed and want something corrected or removed, use "Suggest a correction" on your profile or open an issue.

**Sources.** Many entries were found through Wikipedia's list of cognitive scientists and the author and editor lists of the [Open Encyclopedia of Cognitive Science](https://oecs.mit.edu/) (MIT Press).

**Third-party components.**
- World map geography: `data/countries-110m.json` from [world-atlas](https://github.com/topojson/world-atlas) (ISC License), derived from [Natural Earth](https://www.naturalearthdata.com/) (public domain).
- [D3](https://d3js.org/) (ISC License) and [TopoJSON](https://github.com/topojson/topojson) (ISC License) are loaded from cdnjs and not redistributed here.
- Fonts: Bricolage Grotesque, IBM Plex Sans and IBM Plex Mono via Google Fonts (SIL Open Font License).
