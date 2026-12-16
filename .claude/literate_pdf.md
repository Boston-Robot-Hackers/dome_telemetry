# Building the literate PDF

Only when the user asks for it.

1. Check that `process/01-literate/00-overview.md` exists and matches the
   current chapters. Write or update it if not.
2. Run pandoc from `process/01-literate/` on the numbered chapters, in order.
   Leave out the appendices (`X*.md`).

```bash
pandoc [0-9][0-9]-*.md -o literate.pdf --pdf-engine=xelatex \
  -V monofont="Fira Code"
```

Pandoc does not draw mermaid diagrams by itself; without a filter they appear
as code. Tell the user if that is the case.
