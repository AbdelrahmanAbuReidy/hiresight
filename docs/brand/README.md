# Hiresight brand files

| File | What |
|---|---|
| `logo_source_nano_banana.jpg` | The chosen design, generated with Nano Banana (Google Gemini) on 2 Nov 2026 from a prompt asking for an "H" whose right stem turns into a rising arrow |
| `logo_transparent.png` | The same pixels with the white background removed and recoloured to the site blue, for places that cannot use SVG |
| `../../site/assets/logo.svg` | The master mark: traced into two straight-edged polygons (`tools/trace_logo.py`, which needs `opencv-python-headless`, not in `requirements.txt`), near-equal coordinates snapped so edges are straight |
| `../../site/assets/favicon.svg` | Browser tab icon: the mark in white on a rounded blue tile, so it stays visible on dark tab bars |
| `../../site/assets/apple-touch-icon.png` | Phone home-screen icon, 180 by 180 |
| `../../site/assets/og.png` | Link preview card, 1200 by 630, shown when the site is shared |

Colour: #0F6CBD (Fluent blue, the site and Power BI theme accent). The generated image used a slightly duller blue; the traced files use the site's.
