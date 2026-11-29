"""Traces the flat logo into straight-edged SVG polygons and a transparent PNG.

The shapes are all straight lines, so each outline is simplified to its corners
(approxPolyDP) instead of keeping thousands of jagged pixel steps."""
import sys
import cv2
import numpy as np

src, out_dir = sys.argv[1], sys.argv[2]
img = cv2.imread(src)
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
# Blue logo is dark against white: everything clearly darker than the background is logo
_, mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # drop JPEG specks

contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
shapes = [c for c in contours if cv2.contourArea(c) > 2000]
x0, y0, w, h = cv2.boundingRect(np.vstack(shapes))
print(f"{len(shapes)} shapes, logo box {w} x {h} at ({x0}, {y0})")

# Square viewBox around the logo with a small even margin, so it centres in any square slot
side = max(w, h)
pad = round(side * 0.04)
vb = side + 2 * pad
ox = x0 - pad - (side - w) / 2
oy = y0 - pad - (side - h) / 2

paths = []
for c in shapes:
    poly = cv2.approxPolyDP(c, 2.5, True).reshape(-1, 2)
    pts = " ".join(f"{(x - ox) / vb * 100:.2f},{(y - oy) / vb * 100:.2f}" for x, y in poly)
    paths.append(pts)
    print(f"  shape with {len(poly)} corners")

blue = "#0F6CBD"    # the site's accent (the generated image used a slightly different blue)
polys = "\n  ".join(f'<polygon points="{p}"/>' for p in paths)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="{blue}">\n'
       f'  {polys}\n</svg>\n')
open(f"{out_dir}/logo.svg", "w", newline="\n").write(svg)

# Transparent PNG of the original pixels, recoloured, for places that cannot use SVG
rgba = np.zeros((img.shape[0], img.shape[1], 4), np.uint8)
rgba[..., 0], rgba[..., 1], rgba[..., 2] = 0xBD, 0x6C, 0x0F       # BGR of #0F6CBD
rgba[..., 3] = cv2.GaussianBlur(mask, (3, 3), 0)                   # soft edge, no halo
crop = rgba[int(oy):int(oy + vb), int(ox):int(ox + vb)]
cv2.imwrite(f"{out_dir}/logo_transparent.png", crop)
print("written logo.svg and logo_transparent.png")
