# Example brand kit: The Red Book

A ledger kept the way the Shire kept its records: red leather and gold leaf by night, parchment and red ink by day,
Cinzel capitals for headings, EB Garamond for text and Courier Prime for figures. The mark is a gold-tooled red book with a ring
and a lone mountain on its cover; the login backdrop is a hand-drawn map with hills, a wood, a river and a road that goes ever on.
All the art is original SVG; nothing is taken from the films or from any edition of the books.

```sh
cp examples/brand-kits/red-book/*.css examples/brand-kits/red-book/*.svg examples/brand-kits/red-book/words.json "$LEDGER_DATA"/brand/
```

It also brings its own flourish words (`words.json`: "The tale of the month") and five glyphs of its own (`glyphs.svg`: a quill,
a tooled book, a leaf, the mountain, a round door); the other glyphs fall back to the default set. The glyphs are plain drawings
that show the override at work.

Its motion is a book's: nothing drifts or sways (`--ambient-backdrop: none`, `--ambient-mark: none`), buttons neither rise nor
press, everything runs at four fifths of Bearings' speed (`--motion-scale: .8`), and `custom.css` redefines `app-in` so a panel
settles like ink, a fade with no rise. The viewer's motion switch still decides how much moves.

No restart is needed. The fonts come from Google Fonts, which the default Content-Security-Policy already allows. Delete the
files from the brand directory to go back to the built-in Bearings kit. `tests/test_contrast.py` checks this kit
against the same WCAG pairs as the built-in theme, and `tests/test_brand_motion.py` checks its motion tokens and keyframes.
