# Render a carousel

1. Draft the slide sequence, caption and alt text. If the user asks for final images, use their provided assets and brand direction, and proceed with the requested files. Present a copy approval step when the user asks to review the copy first.
2. Build one standalone HTML page per slide, named with zero-padded numbers. Use each page's full 1080 × 1350 viewport, a zero-margin body and a 1080 × 1350 slide container. Use local assets or data URLs, keep fonts available to the local renderer and avoid external scripts. Keep cover text within a centered 840 × 1110 safe area. Use a legible mobile scale and room for accented glyphs.
3. Render using a locally installed Chrome, Chromium, or Edge. Pass the pages in the order they should appear. The script can accept `--browser` with a full path to the browser binary.

```bash
python3 /path/to/ig-carousel/render.py output-folder slides/01.html slides/02.html slides/03.html
```

4. Open the resulting PNGs. Check dimensions, crop, text fit, faces and image content, font substitutions, contrast, and visual continuity at thumbnail and phone scales. Deliver in numbered upload order with separate alt text. If Chromium is unavailable, render with an available supported design tool or browser capture that can produce 1080 × 1350 output and check it the same way. Use the original HTML as an editable source if requested.
