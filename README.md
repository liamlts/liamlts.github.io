# liamlts.github.io

Personal academic website of **Liam T. Schmidt** — PhD candidate in condensed
matter physics at Northeastern University (DeLTA Lab, Quantum Materials and
Sensing Institute).

Live at **https://liamlts.github.io/**.

## What this is

A hand-built static site — plain HTML, CSS, and vanilla JavaScript, no framework
or build step. The only external dependencies are loaded from CDNs at runtime
(Google Fonts, [Leaflet](https://leafletjs.com/) for the facilities map, and
Esri dark-gray basemap tiles).

## Structure

```
site/                  # everything that gets published
├── index.html         # single-page bio, research, publications, talks, teaching
├── projects/          # research-area detail pages
├── css/style.css      # all styling
├── images/            # photos, project/publication/event thumbnails
├── media/             # avatar, og-card.jpg (link-preview image)
├── favicon.svg, apple-touch-icon.png
├── robots.txt
└── 404.html
scripts/thumbs.py      # makes card thumbnails, shrinks images, draws icons (not published)
scripts/sources/       # original figures the script re-frames (not published)
.github/workflows/deploy.yml   # GitHub Pages deployment
```

## Thumbnails

Card images are 880×550 JPEGs (16:10) with the whole figure visible. To add one,
put a new entry in `THUMBS` at the top of `scripts/thumbs.py` (output path, source
image / PDF page / `deck.pptx::ppt/media/imageN.png`, crop box as fractions) and run
`python3 scripts/thumbs.py <word-in-output-name>`. `--shrink` downsizes any oversized
image, and `--icons` redraws the link-preview card and tab icon.

## Deployment

Pushing to `main` triggers `.github/workflows/deploy.yml`, which uploads the
`site/` directory as the GitHub Pages artifact and deploys it. There is no build
step — `site/` is served as-is.

To preview locally:

```bash
cd site && python3 -m http.server 8000
# open http://localhost:8000
```

## License

[MIT](LICENSE.md) © Liam T. Schmidt
