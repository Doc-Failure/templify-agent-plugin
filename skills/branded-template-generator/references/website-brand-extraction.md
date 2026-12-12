# Website brand extraction

Read this reference only when the user provides a website URL.

Use the Templify `inspect_website_brand` result for offline generation. Save the selected embedded resources as PNG files and compare their SHA-256 digests with the metadata. For a text-only client, request each chunk by the same URL and asset digest, beginning at offset zero. Advance to `nextOffset` until it equals `totalBytes`. If the digest changes, refresh the asset list before embedding the image. Report missing roles or inaccessible images and use the written brief where available.

## What to inspect

Review the homepage and the most relevant product, service, case-study, and about pages. Inspect linked CSS and, when browser tooling permits, computed styles at representative desktop and mobile widths.

Extract a small evidence-based design system:

- primary, secondary, accent, background, surface, text, and muted colors;
- display and body font families, weights, scale, line height, and letter spacing;
- container widths, spacing rhythm, border radii, borders, shadows, and button treatment;
- recurring geometry, gradients, patterns, illustration or photography treatment;
- logo and other first-party assets that are suitable for the requested document;
- writing voice: terse or explanatory, technical or accessible, bold or restrained.

CSS custom properties, font declarations, repeated computed values, and reusable component classes are stronger signals than isolated decorative values. Prefer styles used in high-salience areas such as the header, hero, calls to action, and section headings.

## Turn evidence into direction

Summarize the findings as design tokens rather than copying the webpage:

```text
Color: ink #..., surface #..., accent #...
Type: display ..., body ...; fallback ...
Shape: ... px radius, ... px strokes
Layout: spacious/compact, asymmetric/grid-led
Motif: one recurring visual idea
Voice: three useful adjectives
```

The target Office application may not contain the site's web fonts or support every CSS effect. Choose metrically and stylistically compatible portable fonts, simplify effects, and retain the hierarchy and character. Do not download or embed fonts without appropriate rights.

## Assets and attribution

Use the logo that identifies the designated brand and select other first-party images that illustrate the brief, such as a product screenshot for a feature description or a project photograph for a case study. Skip unrelated partner marks, advertising, and tracking pixels.

Follow the page’s actual image sources, including responsive image candidates, CSS backgrounds or masks, inline SVGs, and files served by the site’s CDN. Download the original asset or extract the inline graphic with its referenced shapes. Preserve its aspect ratio, colors, and transparency. If the Office format or conversion requires a raster copy, render the original at the intended display size or higher.

If an image cannot be retrieved or reused, omit it and identify the missing asset at handoff. Preserve the brand name as editable text when its logo is unavailable.

Record the URLs used as design sources. If access is blocked or the CSS cannot be inspected, say so and derive the style from the visible page or the user's written direction instead.
