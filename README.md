# Engineering Knowledge Base

Static dark-mode documentation and reading site covering computer science, C systems programming, operating systems, computer networking, security and authentication, database internals, distributed system design, AI engineering, and 110 public research papers.

## Layout

- `index.html`: Editorial homepage with chapter accordions, live search, and local reading-progress resume (`localStorage`).
- `articles/`: 147 technical study notes and 110 research paper viewer pages with mobile navigation, table of contents sheet, and diagram zoom.
- `papers/`: Local PDFs for the research papers chapter.
- `assets/`: Monochrome CSS (`tokens.css`, `base.css`, `style.css`), vanilla JS (`app.js`), and diagram assets.
- `build.py`: Python static-site generator (`markdown`, `pymdown-extensions`, `pygments`, `Pillow`).
- `AGENTS.md`: Architecture notes, StitchMCP design workflow, and verification commands.

## Local Preview

```bash
python3 -m http.server 8080
```

Open `http://localhost:8080/` in a browser.

## Study Materials Notice

This archive mixes personal notes, materials shared by peers, excerpts from textbooks and online articles, and publicly available research papers for personal educational study and fair use. Copyright and intellectual property rights stay with the original authors and publishers. If you own any material here and want it removed, contact [i.ombharati@gmail.com](mailto:i.ombharati@gmail.com).
