# Karteek Sreenivasaiah — personal website

This is a static website that can be hosted on any static web host. A small local JavaScript file saves the chosen light or dark theme in the browser; no server-side application is needed.

## Updating the site

- **Home page:** edit `index.html`.
- **Teaching:** edit the course rows in `teaching.html`.
- **Publications:** edit `publications.bib`, then run `python3 build_publications.py` to regenerate `publications.html`. Publication titles may use TeX notation for mathematics. Add non-DOI links with the BibTeX `url` field; DOI and other links use the same “Link” label on the page.
- **Portrait:** replace `assets/portrait.png` with a new portrait using the same filename. Keep a square or portrait crop for the circular frame.
- **Visual style:** edit `site.css`; it defines both the light and dark palettes.

The publication HTML is generated and should not be edited by hand. Building requires Python 3 and `htlatex` from TeX4ht with the `amsmath` and `amssymb` packages. The theme switcher runs in the browser and does not require a server.
