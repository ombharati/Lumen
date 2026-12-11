#!/usr/bin/env python3
"""
Curates, deduplicates, cleans, and organizes raw notes into a structured
knowledge base (`knowledge-base/content/`) and generates a dark-mode static
documentation website (`knowledge-base/site/`).

Source notes in `/var/home/ombharati/notes/` are strictly read-only.
"""

import html
import os
import re
import shutil
import urllib.parse
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

import markdown
from pygments.formatters import HtmlFormatter
from pymdownx.superfences import fence_div_format

SOURCE_ROOT = "/var/home/ombharati/notes"
KB_ROOT = "/var/home/ombharati/notes/knowledge-base"
CONTENT_ROOT = os.path.join(KB_ROOT, "content")
SITE_ROOT = os.path.join(KB_ROOT, "site")
SITE_ARTICLES = os.path.join(SITE_ROOT, "articles")
SITE_ASSETS = os.path.join(SITE_ROOT, "assets")
SITE_PAPERS = os.path.join(SITE_ROOT, "papers")
CONTENT_ASSETS = os.path.join(CONTENT_ROOT, "assets")
RESEARCH_PRINT_ROOT = os.path.join(SOURCE_ROOT, "research-print")


@dataclass
class ArticleSpec:
    source_rel: str
    dest_filename: str
    title_override: Optional[str] = None
    custom_transform: Optional[str] = None
    is_pdf: bool = False


@dataclass
class ChapterSpec:
    numeral: str
    index: int
    folder: str
    title: str
    subtitle: str
    articles: List[ArticleSpec] = field(default_factory=list)


@dataclass
class BuiltArticle:
    chapter_index: int
    chapter_numeral: str
    chapter_title: str
    article_num: int
    slug: str
    title: str
    word_count: int
    read_minutes: int
    html_body: str
    content_rel_path: str
    source_rel_path: str
    is_pdf: bool = False
    meta_label: str = ""


def build_curriculum() -> List[ChapterSpec]:
    def list_numbered(folder: str, skip=None) -> List[str]:
        skip = set(skip or [])
        p = os.path.join(SOURCE_ROOT, folder)
        return sorted(
            f"{folder}/{fn}"
            for fn in os.listdir(p)
            if fn.endswith(".md") and fn not in skip
        )

    chapters: List[ChapterSpec] = []

    # Chapter I: Computer Science & C Systems Programming
    c_files = [
        ("computer science/whats a computer_.md", "01-whats-a-computer.md", "What Is a Computer? Layers of Abstraction", "whats_a_computer"),
        ("c-programming/01-Fundamentals/Algorithms-and-Flowcharts.md", "02-algorithms-and-flowcharts.md", None, None),
        ("c-programming/01-Fundamentals/Memory-and-Data-Types.md", "03-memory-and-data-types.md", None, None),
        ("c-programming/01-Fundamentals/Operators-and-Precedence.md", "04-operators-and-precedence.md", None, None),
        ("c-programming/01-Fundamentals/Control-Flow/Branching-Conditionals.md", "05-branching-and-conditionals.md", None, None),
        ("c-programming/01-Fundamentals/Control-Flow/Loops-and-Iteration.md", "06-loops-and-iteration.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Functions-and-Call-Stack.md", "07-functions-and-call-stack.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Recursion-and-Stack-Frames.md", "08-recursion-and-stack-frames.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Arrays-and-Memory-Layout.md", "09-arrays-and-memory-layout.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Matrix-Operations.md", "10-matrix-operations.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Strings-and-Null-Termination.md", "11-strings-and-null-termination.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Structures-and-Memory-Alignment.md", "12-structures-and-memory-alignment.md", None, None),
        ("c-programming/02-Functions-Arrays-Types/Unions-and-Type-Punning.md", "13-unions-and-type-punning.md", None, None),
    ]
    chapters.append(ChapterSpec(
        numeral="Chapter I",
        index=1,
        folder="01-computer-science-and-c",
        title="Computer Science & C Systems Programming",
        subtitle="Hardware abstractions, bit-level data representation, control flow, call stacks, memory layout, and strict aliasing in C.",
        articles=[ArticleSpec(s, d, t, tr) for s, d, t, tr in c_files],
    ))

    # Chapter II: Operating Systems
    os_files = list_numbered("operating-system-basics", skip={"README.md"})
    chapters.append(ChapterSpec(
        numeral="Chapter II",
        index=2,
        folder="02-operating-systems",
        title="Operating Systems",
        subtitle="Kernel boundaries, processes and threads, CPU scheduling, virtual memory, filesystems, synchronization, and revision challenges.",
        articles=[ArticleSpec(rel, slugify_numbered(rel)) for rel in os_files],
    ))

    # Chapter III: Computer Networking
    net_files = list_numbered("internet-is-wild", skip={"README.md", "00 - Overview.md"})
    chapters.append(ChapterSpec(
        numeral="Chapter III",
        index=3,
        folder="03-computer-networking",
        title="Computer Networking",
        subtitle="Layer 2 delivery, IPv4/IPv6 routing, TCP/UDP, DNS, TLS, HTTP/2 & HTTP/3, VPN tunnels, and packet troubleshooting.",
        articles=[ArticleSpec(rel, slugify_numbered(rel)) for rel in net_files],
    ))

    # Chapter IV: Security, Authentication & Authorization
    auth_files = list_numbered("authentication-and-authorization", skip={"README.md", "00 - Overview.md"})
    chapters.append(ChapterSpec(
        numeral="Chapter IV",
        index=4,
        folder="04-security-and-auth",
        title="Authentication & Authorization",
        subtitle="Trust boundaries, password hashing, sessions and JWTs, RBAC/ABAC, OAuth 2.0/OIDC/SAML, Kerberos, and reference architectures.",
        articles=[ArticleSpec(rel, slugify_numbered(rel)) for rel in auth_files],
    ))

    # Chapter V: Database Internals
    db_files = list_numbered("database-internals", skip={"README.md", "00 - Overview.md"})
    db_articles = [
        ArticleSpec(
            "understanding database/introduction",
            "00-postgresql-engine-internals.md",
            "PostgreSQL & Relational Engine Internals",
            "understanding_db",
        )
    ] + [ArticleSpec(rel, slugify_numbered(rel)) for rel in db_files]
    chapters.append(ChapterSpec(
        numeral="Chapter V",
        index=5,
        folder="05-database-internals",
        title="Database Internals",
        subtitle="Slotted pages, B-Trees, WAL recovery, MVCC, LSM-trees, distributed replication, consensus, and distributed transactions.",
        articles=db_articles,
    ))

    # Chapter VI: System Design Principles
    compass_dir = "The System Designer_s Compass_ A Practitioner_s Guide to Building Resilient Systems from First Principles"
    compass_files = list_numbered(compass_dir, skip={"README.md", "00 - Overview.md"})
    chapters.append(ChapterSpec(
        numeral="Chapter VI",
        index=6,
        folder="06-system-design-principles",
        title="System Design Principles",
        subtitle="First-principles architectural reasoning, core distributed trade-offs, mental models, and real-world scale case studies.",
        articles=[ArticleSpec(rel, slugify_numbered(rel)) for rel in compass_files],
    ))

    # Chapter VII: System Design Case Studies
    sd_root = os.path.join(SOURCE_ROOT, "system-design-notes-main")
    sd_articles = []
    for sub in sorted(os.listdir(sd_root)):
        sub_path = os.path.join(sd_root, sub)
        if not os.path.isdir(sub_path):
            continue
        readme = next((fn for fn in os.listdir(sub_path) if fn.lower() == "readme.md"), None)
        if not readme:
            continue
        rel = f"system-design-notes-main/{sub}/{readme}"
        dest = slugify_sd_folder(sub) + ".md"
        sd_articles.append(ArticleSpec(rel, dest, None, "system_design"))
    chapters.append(ChapterSpec(
        numeral="Chapter VII",
        index=7,
        folder="07-system-design-case-studies",
        title="System Design Case Studies",
        subtitle="28 end-to-end architecture blueprints from rate limiters and key-value stores to YouTube, Google Maps, S3, and Stock Exchanges.",
        articles=sd_articles,
    ))

    # Chapter VIII: Generative AI & LLM Engineering
    ai_articles = [
        ArticleSpec("LLM-underthehood/00_Bedrock.md", "01-phase-0-the-bedrock.md"),
        ArticleSpec("LLM-underthehood/01_API_Layer.md", "02-phase-1-api-layer.md"),
        ArticleSpec("LLM-underthehood/02_Vector_Layer.md", "03-phase-2-vector-layer.md"),
        ArticleSpec("LLM-underthehood/03_ML_Fundamentals.md", "04-phase-3-ml-fundamentals.md"),
        ArticleSpec("LLM-underthehood/04_Infrastructure.md", "05-phase-4-infrastructure-and-serving.md"),
        ArticleSpec("LLM-underthehood/05_Optimization.md", "06-phase-5-optimization-and-bare-metal.md"),
        ArticleSpec("gpt-FUNDAMENTALS", "07-gpt-architecture-from-scratch.md", None, "gpt_fundamentals"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 1/Introduction and Generative AI Project Lifecycle/Introduction.md", "08-genai-introduction.md", "Generative AI & LLMs: Introduction", "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 1/Introduction and Generative AI Project Lifecycle/Prompting and Prompt Engineering.md", "09-prompting-and-prompt-engineering.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 1/Introduction and Generative AI Project Lifecycle/Transformers.md", "10-transformers.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 1/LLM Pre-training and Scaling Laws/Pre-training Large Language Models.md", "11-pre-training-large-language-models.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 1/LLM Pre-training and Scaling Laws/Efficient Multi-GPU Compute Strategies.md", "12-efficient-multi-gpu-compute-strategies.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 2/Instruction Fine-Tuning, Model Evaluation and PEFT/Instruction Fine-Tuning.md", "13-instruction-fine-tuning.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 2/Instruction Fine-Tuning, Model Evaluation and PEFT/Parameter Efficient Fine-Tuning (PEFT).md", "14-parameter-efficient-fine-tuning-peft.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 2/Instruction Fine-Tuning, Model Evaluation and PEFT/Model Evaluation - Metrics and Benchmarks.md", "15-model-evaluation-metrics-and-benchmarks.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 3/Reinforcement Learning From Human Feedback/Reinforcement Learning From Human Feedback (RLHF).md", "16-reinforcement-learning-from-human-feedback-rlhf.md", None, "genai"),
        ArticleSpec("generative-ai-with-llms-notes/markdown/Week 3/LLM-Powered Applications/Deploying LLM-Powered Applications.md", "17-deploying-llm-powered-applications.md", None, "genai"),
    ]
    chapters.append(ChapterSpec(
        numeral="Chapter VIII",
        index=8,
        folder="08-ai-and-llm-engineering",
        title="Generative AI & LLM Engineering",
        subtitle="Python/CUDA memory bedrock, LLM APIs, vector retrieval, transformer mechanics, pre-training, PEFT/LoRA, RLHF, and inference serving.",
        articles=ai_articles,
    ))

    # Chapter IX: Research Papers (public PDFs from research-print/)
    if os.path.isdir(RESEARCH_PRINT_ROOT):
        pdf_names = [
            fn for fn in os.listdir(RESEARCH_PRINT_ROOT)
            if fn.lower().endswith(".pdf") and os.path.isfile(os.path.join(RESEARCH_PRINT_ROOT, fn))
        ]

        def pdf_sort_key(name: str):
            m = re.match(r"^(\d+)_", name)
            return (0, int(m.group(1)), name.lower()) if m else (1, 0, name.lower())

        pdf_names.sort(key=pdf_sort_key)
        paper_specs = []
        for fn in pdf_names:
            stem = os.path.splitext(fn)[0]
            clean_stem = re.sub(r"^\d+_", "", stem)
            clean_title = re.sub(r"_(\d{4})$", r" (\1)", clean_stem).replace("_", " ").strip()
            paper_specs.append(
                ArticleSpec(
                    source_rel=os.path.join("research-print", fn),
                    dest_filename=fn,
                    title_override=clean_title,
                    is_pdf=True,
                )
            )
        if paper_specs:
            chapters.append(ChapterSpec(
                numeral="Chapter IX",
                index=9,
                folder="09-research-papers",
                title="Research Papers",
                subtitle="Curated public research papers spanning autonomous agents, operating systems, distributed computing, networking, security, compilers, and LLM architectures.",
                articles=paper_specs,
            ))

    return chapters


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = text.replace("—", "-").replace("–", "-")
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def slugify_numbered(rel: str, prefix_offset: int = 0) -> str:
    base = os.path.splitext(os.path.basename(rel))[0]
    m = re.match(r"^(\d+)\s*[-–—.]\s*(.+)$", base)
    if m:
        num = int(m.group(1)) + prefix_offset
        return f"{num:02d}-{slugify(m.group(2))}.md"
    return f"{slugify(base)}.md"


def slugify_sd_folder(folder_name: str) -> str:
    m = re.match(r"^(\d+)\.\s*(.+)$", folder_name.strip())
    if m:
        return f"{int(m.group(1)):02d}-{slugify(m.group(2))}"
    return slugify(folder_name)


def build_wikilink_lookup(chapters: List[ChapterSpec]) -> Dict[str, Tuple[str, str]]:
    """Map source file basenames and relative paths to (html_slug, title_hint)."""
    lookup: Dict[str, Tuple[str, str]] = {}
    for ch in chapters:
        for art in ch.articles:
            html_slug = f"ch{ch.index:02d}-{os.path.splitext(art.dest_filename)[0]}.html"
            src_base = os.path.splitext(os.path.basename(art.source_rel))[0]
            lookup[src_base.lower()] = (html_slug, art.title_override or src_base)
            lookup[art.source_rel.lower()] = (html_slug, art.title_override or src_base)
    return lookup


def transform_understanding_db(text: str) -> str:
    lines = text.splitlines()
    out = []
    # Strip NotebookLM media placeholder blurbs and promote plain headings
    skip_blurbs = {
        "### Connection Pooling Architecture & Lifecycle": "A structured presentation detailing",
        "### Slotted-Page Binary Architecture & Relational Mapping": "An infographic illustrating",
        "### ACID & WAL Mechanics Flashcards": "Active recall flashcards",
        "### Index Anatomy & Traversal Mind Map": "A branching concept map",
        "### MVCC Mechanics & Visibility Deep Dive": "A video presentation walking",
        "### Database Internals Comprehension Assessment": "A comprehensive multiple-choice quiz",
    }
    heading_promotions = {
        "Introduction": "# PostgreSQL & Relational Database Engine Internals",
        "Connection Pooling": "## 1. Connection Pooling",
        "Relational Schema and Normalization": "## 2. Relational Schema and Normalization",
        "ACID Guarantees and Write-Ahead Logging (WAL)": "## 3. ACID Guarantees and Write-Ahead Logging (WAL)",
        "B-Tree Indexing": "## 4. B-Tree Indexing",
        "Multi-Version Concurrency Control (MVCC)": "## 5. Multi-Version Concurrency Control (MVCC)",
        "Summary": "## 6. Summary & Key Takeaways",
    }

    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped in skip_blurbs:
            prefix = skip_blurbs[stripped]
            # skip this heading and its following blank + blurb paragraph
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith(prefix)):
                i += 1
            continue
        if stripped in heading_promotions:
            out.append(heading_promotions[stripped])
        else:
            out.append(lines[i])
        i += 1
    return "\n".join(out).strip() + "\n"


def transform_whats_a_computer(text: str) -> str:
    text = re.sub(r"^\*\*1\. The Core Hardware Resources & Mechanics\*\*\s*$", "### 1. The Core Hardware Resources & Mechanics", text, flags=re.M)
    if not text.lstrip().startswith("# "):
        text = "# What Is a Computer? Layers of Abstraction\n\n" + text
    return text.strip() + "\n"


def transform_gpt_fundamentals(text: str) -> str:
    text = text.replace(r"\\(\\(\operatorname{softmax}(QK^T/\sqrt{d_k})V\\))", r"\\(\operatorname{softmax}(QK^T/\sqrt{d_k})V\\)")
    return text


def clean_markdown(
    raw: str,
    spec: ArticleSpec,
    ch: ChapterSpec,
    lookup: Dict[str, Tuple[str, str]],
) -> Tuple[str, str]:
    """
    Returns (cleaned_markdown_for_content_folder, cleaned_markdown_for_site_html).
    """
    text = raw.replace("\r\n", "\n")

    if spec.custom_transform == "understanding_db":
        text = transform_understanding_db(text)
    elif spec.custom_transform == "whats_a_computer":
        text = transform_whats_a_computer(text)
    elif spec.custom_transform == "gpt_fundamentals":
        text = transform_gpt_fundamentals(text)

    # Strip ChatGPT/tool `id="..."` attributes from opening code fences (e.g. ```bash id="hpmbml")
    text = re.sub(r'^([ \t]*```[a-zA-Z0-9_+-]*)[ \t]+id="[^"]*"[ \t]*$', r'\1', text, flags=re.M)

    # Strip YAML frontmatter
    text = re.sub(r"^---\n.*?\n---\n+", "", text, flags=re.S)

    # Strip "> Source: ..." lines at top
    text = re.sub(r"^>\s*Source:.*$\n+", "", text, flags=re.M)

    # Strip trailing Obsidian boilerplate sections (Related Concepts / Navigation)
    # Keep "Obsidian Graph Connections" only after rewriting its links, or convert to "Related Articles"
    text = re.sub(r"\n+---\s*\n+## (Related Concepts|Navigation)\b.*$", "", text, flags=re.S)
    text = re.sub(r"\n+## (Related Concepts|Navigation)\b.*$", "", text, flags=re.S)

    # Remove references to [[00-Index]] in c-programming
    text = re.sub(r"^\*\s+\*\*Master Index:\*\*\s*\[\[00-Index\]\].*$\n?", "", text, flags=re.M)
    text = text.replace("## 6. Obsidian Graph Connections & Related Concepts", "## 6. Related Articles")

    # Strip broken missing image lines in GenAI notes
    for missing in (
        "../../assets/prompt-templating-examples.png",
        "../../assets/samsum-template.png",
        "../../../Pasted%20image%2020231101214605.png",
    ):
        text = re.sub(rf"^!\[[^\]]*\]\({re.escape(missing)}\)\s*\n?", "", text, flags=re.M)

    # Fix GenAI redundant top TOC list right under H1 (optional: keep or strip self-referential anchor TOC)
    if spec.custom_transform == "genai":
        # Remove the top duplicate TOC bullet list if it starts with "- [Title](#anchor)"
        text = re.sub(r"^(#\s+.+\n+)\n(?:-\s+\[[^\]]+\]\(#[^)]+\)\n(?:\s+-\s+\[[^\]]+\]\(#[^)]+\)\n)*)\n*", r"\1\n", text, flags=re.M)

    # Rewrite relative .md links (e.g. in GenAI notes)
    src_dir = os.path.dirname(spec.source_rel)

    def rewrite_rel_md(match):
        label, target = match.group(1), match.group(2)
        if target.startswith(("http://", "https://", "#")):
            return match.group(0)
        path_part, _, frag = target.partition("#")
        dec_path = urllib.parse.unquote(path_part)
        resolved = os.path.normpath(os.path.join(src_dir, dec_path)).replace("\\", "/")
        entry = lookup.get(resolved.lower())
        if entry:
            html_slug, _ = entry
            frag_str = f"#{slugify(urllib.parse.unquote(frag))}" if frag else ""
            return f"[{label}]({html_slug}{frag_str})"
        return label

    # Protect fenced code blocks & inline code while rewriting links and wikilinks
    code_blocks: List[str] = []

    def stash_code(m):
        code_blocks.append(m.group(0))
        return f"@@CODE_BLOCK_{len(code_blocks) - 1}@@"

    text_stashed = re.sub(r"```[\s\S]*?```|`[^`\n]+`", stash_code, text)

    # Rewrite relative .md links for HTML (handles balanced parens like (PEFT).md and (ICL))
    site_text = re.sub(
        r"(?<!!)\[([^\]]+)\]\(((?:[^()\s]|\([^)]*\))+\.md(?:#(?:[^()\s]|\([^)]*\))*)?)\)",
        rewrite_rel_md,
        text_stashed,
        flags=re.I,
    )
    # Fix GenAI malformed empty link [](1.3%20Prompting...#...|ICL)
    site_text = site_text.replace(
        "[](1.3%20Prompting%20and%20Prompt%20Engineering#In-Context%20Learning%20(ICL)|ICL)",
        "[In-Context Learning (ICL)](ch08-09-prompting-and-prompt-engineering.html)",
    )
    # Fix Stock Exchange relative chapter link
    site_text = site_text.replace(
        "[digital wallet chapter](../chapter28)",
        "[digital wallet chapter](ch07-27-digital-wallet.html)",
    )
    # Prevent Markdown reference-link false positive on [host]:port lines outside code blocks
    site_text = re.sub(r"^(\[[^\]]+\]):(\d+)\s*$", r"\\\1:\2", site_text, flags=re.M)

    # Rewrite [[#Heading|label]] -> [label](#heading)
    def rewrite_anchor_wiki(m):
        heading = m.group(1).strip()
        label = m.group(2).strip()
        return f"[{label}](#{slugify(heading)})"

    site_text = re.sub(r"\[\[#([^|\]]+)\|([^\]]+)\]\]", rewrite_anchor_wiki, site_text)

    # Rewrite [[Page]] or [[Page#Section]] or [[Page|Alias]]
    def rewrite_wiki(m):
        inner = m.group(1)
        # Skip markdown citations like [[120](https://...)]
        if inner.isdigit():
            return m.group(0)
        target, _, alias = inner.partition("|")
        page, _, frag = target.partition("#")
        entry = lookup.get(page.strip().lower())
        display = alias.strip() if alias else page.strip().replace("-", " ")
        if entry:
            html_slug, _ = entry
            frag_str = f"#{slugify(frag)}" if frag else ""
            return f"[{display}]({html_slug}{frag_str})"
        return display

    site_text = re.sub(r"\[\[([^\]]+)\]\](?!\()", rewrite_wiki, site_text)

    # Also build clean markdown version for content/ (using relative .md paths where applicable)
    content_text = re.sub(r"\[\[#([^|\]]+)\|([^\]]+)\]\]", rewrite_anchor_wiki, text_stashed)

    def rewrite_wiki_for_content(m):
        inner = m.group(1)
        if inner.isdigit():
            return m.group(0)
        target, _, alias = inner.partition("|")
        page, _, frag = target.partition("#")
        display = alias.strip() if alias else page.strip().replace("-", " ")
        # Find dest_filename in same chapter
        for a in ch.articles:
            if os.path.splitext(os.path.basename(a.source_rel))[0].lower() == page.strip().lower():
                frag_str = f"#{slugify(frag)}" if frag else ""
                return f"[{display}]({a.dest_filename}{frag_str})"
        return display

    content_text = re.sub(r"\[\[([^\]]+)\]\](?!\()", rewrite_wiki_for_content, content_text)

    # Handle images: copy to content/assets/... and site/assets/... and rewrite paths
    def process_image_url(raw_url: str, for_site: bool) -> str:
        if raw_url.startswith(("http://", "https://", "data:")):
            return raw_url
        dec = urllib.parse.unquote(raw_url.split("#")[0])
        src_img = os.path.normpath(os.path.join(SOURCE_ROOT, src_dir, dec))
        if not os.path.exists(src_img):
            return raw_url

        # Determine clean asset subpath
        if spec.custom_transform == "system_design":
            sub = os.path.join("system-design", slugify_sd_folder(os.path.basename(src_dir)), os.path.basename(src_img))
        elif spec.custom_transform == "genai":
            sub = os.path.join("genai", os.path.basename(src_img))
        else:
            sub = os.path.join("misc", os.path.basename(src_img))

        for base_assets in (CONTENT_ASSETS, SITE_ASSETS):
            dst = os.path.join(base_assets, sub)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not os.path.exists(dst):
                shutil.copy2(src_img, dst)

        prefix = "../assets/"
        return prefix + urllib.parse.quote(sub.replace("\\", "/"))

    def rewrite_md_img(m, for_site: bool):
        alt, url = m.group(1), m.group(2)
        return f"![{alt}]({process_image_url(url, for_site)})"

    def rewrite_html_img(m, for_site: bool):
        before, url, after = m.group(1), m.group(2), m.group(3)
        return f'<img{before}src="{process_image_url(url, for_site)}"{after}>'

    site_text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: rewrite_md_img(m, True), site_text)
    site_text = re.sub(r'<img([^>]*?)src=["\']([^"\']+)["\']([^>]*)>', lambda m: rewrite_html_img(m, True), site_text)

    content_text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: rewrite_md_img(m, False), content_text)
    content_text = re.sub(r'<img([^>]*?)src=["\']([^"\']+)["\']([^>]*)>', lambda m: rewrite_html_img(m, False), content_text)

    # Restore code blocks
    def restore_code(txt: str) -> str:
        for idx, block in enumerate(code_blocks):
            txt = txt.replace(f"@@CODE_BLOCK_{idx}@@", block)
        return txt

    site_text = restore_code(site_text).strip() + "\n"
    content_text = restore_code(content_text).strip() + "\n"

    return content_text, site_text


def extract_title(md_text: str, spec: ArticleSpec) -> str:
    if spec.title_override:
        return spec.title_override
    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith("# "):
            t = s[2:].strip().replace("`", "")
            # Clean leading "Chapter X: " or "1. " if repetitive? Keep clean readable title
            t = re.sub(r"^Chapter\s+\d+:\s*", "", t)
            t = re.sub(r"^\d+\.\s+", "", t)
            return t
    base = os.path.splitext(os.path.basename(spec.dest_filename))[0]
    return base.replace("-", " ").title()


def make_markdown_renderer() -> markdown.Markdown:
    return markdown.Markdown(
        extensions=[
            "pymdownx.superfences",
            "pymdownx.highlight",
            "pymdownx.arithmatex",
            "tables",
            "sane_lists",
            "toc",
            "md_in_html",
        ],
        extension_configs={
            "pymdownx.arithmatex": {"generic": True},
            "pymdownx.highlight": {
                "css_class": "highlight",
                "guess_lang": False,
                "use_pygments": True,
            },
            "pymdownx.superfences": {
                "custom_fences": [
                    {
                        "name": "mermaid",
                        "class": "mermaid",
                        "format": fence_div_format,
                    }
                ]
            },
            "toc": {"slugify": lambda value, separator: slugify(value)},
        },
    )


def generate_tokens_css() -> str:
    return """/* Stitch Editorial Dark Tokens — Monochrome Charcoal (#121415 / #1A1C1D / #0C0E0F) */
:root {
  color-scheme: dark;
  --space-3xs: 2px;
  --space-2xs: 4px;
  --space-xs: 8px;
  --space-sm: 12px;
  --space-md: 16px;
  --space-lg: 24px;
  --space-xl: 32px;
  --space-2xl: 48px;
  --space-3xl: 64px;
  --space-4xl: 96px;

  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-md: 1rem;
  --text-lg: 1.25rem;
  --text-xl: 1.5rem;
  --text-2xl: 1.75rem;
  --text-3xl: 2.25rem;
  --text-display-s: 2rem;
  --text-display: 3rem;
  --text-section: 1.75rem;
  --text-title: 1rem;
  --text-lead: 1rem;

  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-in: cubic-bezier(0.7, 0, 0.84, 0);
  --ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);
  --dur-micro: 120ms;
  --dur-short: 200ms;
  --dur-long: 420ms;

  --container: 1280px;
  --gutter: 32px;
  --gap-columns: 24px;
  --section-gap-s: 64px;
  --section-gap: 96px;
  --section-gap-l: 128px;
  --sidebar-w: 280px;
  --measure: 72ch;
  --home-measure: 1280px;

  --z-base: 1;
  --z-raised: 10;
  --z-dropdown: 100;
  --z-sticky: 200;
  --z-sticky-nav: 300;
  --z-modal: 400;
  --z-toast: 500;
  --z-tooltip: 600;

  /* Stitch Monochrome Charcoal Surfaces */
  --color-paper: oklch(19% 0.004 220);
  --color-paper-2: oklch(22.5% 0.004 220);
  --color-paper-box: oklch(24.5% 0.004 220);
  --color-paper-3: oklch(16% 0.004 220);
  --color-paper-hover: oklch(28% 0.004 220);
  --color-ink: oklch(91.5% 0.003 240);
  --color-ink-2: oklch(82.5% 0.003 240);
  --color-muted: oklch(71.5% 0.004 220);
  --color-dim: oklch(64.5% 0.005 220);
  --color-rule: oklch(32.5% 0.004 220);
  --color-rule-2: oklch(40% 0.006 220);

  /* Pure white & neutral gray structural accents */
  --color-accent: oklch(91.5% 0.003 240);
  --color-accent-ink: oklch(22.5% 0.004 220);
  --color-accent-soft: oklch(28% 0.004 220);
  --color-focus: oklch(91.5% 0.003 240);
  --color-cool: oklch(74% 0.004 220);
  --color-cool-soft: oklch(28% 0.004 220);
  --color-ok: oklch(88% 0 0);
  --color-bad: oklch(82% 0 0);
  --color-diagram-bg: oklch(94% 0 0);
  --color-backdrop: oklch(10% 0.004 220 / 0.8);

  /* Quiet Monochrome Syntax Highlighting */
  --syn-kw: oklch(94% 0 0);
  --syn-fn: oklch(87% 0 0);
  --syn-str: oklch(79% 0 0);
  --syn-num: oklch(83% 0 0);
  --syn-type: oklch(90% 0 0);
  --syn-cm: oklch(58% 0 0);
  --syn-op: oklch(74% 0 0);
  --syn-err: oklch(92% 0 0);

  --font-display: "Tinos", Georgia, "Times New Roman", serif;
  --font-body: "SF Pro Display", "SF Pro Text", -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif;
  --font-outlier: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, monospace;

  --radius-card: 4px;
  --radius-pill: 2px;
  --radius-chip: 2px;
  --rule-hair: 1px;
  --shadow-card: none;
  --tracking-display: -0.015em;
  --display-weight: 700;
}
"""


def generate_base_css() -> str:
    return """*, *::before, *::after { box-sizing: border-box; }
html, body { overflow-x: clip; }
html { scrollbar-color: var(--color-rule-2) var(--color-paper); scroll-padding-top: var(--space-2xl); }
body {
  margin: 0;
  background: var(--color-paper);
  color: var(--color-ink);
  font-family: var(--font-body);
  font-size: var(--text-md);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  caret-color: var(--color-ink);
}
::selection { background: color-mix(in oklab, var(--color-ink) 20%, transparent); }
:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
a { color: inherit; text-decoration-thickness: 1px; text-underline-offset: 0.18em; }
h1, h2, h3, h4 {
  margin: 0;
  font-family: var(--font-display);
  font-weight: var(--display-weight, 500);
  font-synthesis: none;
  letter-spacing: var(--tracking-display);
  line-height: 1.15;
  overflow-wrap: break-word;
  min-width: 0;
  text-wrap: balance;
}
p { margin: 0; text-wrap: pretty; }
img, video { max-width: 100%; height: auto; display: block; }
svg { display: block; flex-shrink: 0; }
[hidden] { display: none !important; }
button, input, select, textarea { font: inherit; }
button, a, summary { touch-action: manipulation; }
h2, h3, h4 { scroll-margin-top: var(--space-lg); }
.num, .figure, td.num { font-variant-numeric: tabular-nums; }
@media (max-width: 60rem) {
  :root { --gutter: 24px; }
}
@media (max-width: 40rem) {
  :root { --gutter: 16px; --gap-columns: 16px; }
}
@media (prefers-reduced-motion: reduce) {
  *:not(.keep-motion), *:not(.keep-motion)::before, *:not(.keep-motion)::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
"""


def generate_css() -> str:
    return """/* Hallmark · shape: app screen · genre: modern-minimal · theme: Console (deal 3/3, seed dark-mode-technical-documentation-7dee·39c5153d·2026-12-11·r0) · redesign: full · copy: verbatim
 * nav: top-bar (home) + sticky-sidebar (articles) · signature: minimalist monochrome charcoal boxes & crisp white active spine · states: default, hover, focus, active, disabled, expanded, empty · console: charcoal
 * axes: dark/grotesk-sans/monochrome-charcoal · posture: restrained · contrast: pass · v2.1.0 */
/* Hallmark · pre-emit critique: P5 H5 E5 S5 R5 V5 · weakest: R, kept quiet monochrome charcoal boxes with hairline rules and crisp white typography · stitch: Quiet Monochrome Boxes */
@import url("./tokens.css");
@import url("./base.css");

button:disabled, input:disabled, [aria-disabled="true"] {
  opacity: 0.55;
  cursor: not-allowed;
}

/* ================= TOP CHROME (HOMEPAGE) ================= */
.topbar {
  border-bottom: var(--rule-hair) solid var(--color-rule);
  background: var(--color-paper-3);
  color: var(--color-ink);
}

.topbar-inner {
  max-width: var(--container);
  margin-inline: auto;
  padding: var(--space-md) var(--gutter);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
}

.brand-mark {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  font-family: var(--font-display);
  font-weight: 700;
  font-size: var(--text-md);
  color: var(--color-ink);
  text-decoration: none;
  min-width: 0;
}

.brand-mark:hover {
  text-decoration: none;
  color: var(--color-ink);
}

.brand-swatch {
  width: 8px;
  height: 8px;
  background: var(--color-ink);
  border-radius: var(--radius-chip);
  flex-shrink: 0;
}

.topbar-tools {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex: 0 1 320px;
}

.search-wrap {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
}

.search-icon {
  position: absolute;
  left: var(--space-sm);
  top: 50%;
  transform: translateY(-50%);
  color: var(--color-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 38px;
  padding: 0 var(--space-xl);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-sm);
  transition: border-color var(--dur-micro) var(--ease-out);
}

.search-input::placeholder {
  color: var(--color-muted);
}

.search-input:focus {
  border-color: var(--color-ink);
  outline: none;
}

.kbd-hint {
  position: absolute;
  right: var(--space-xs);
  top: 50%;
  transform: translateY(-50%);
  font-family: var(--font-outlier);
  font-size: var(--text-xs);
  color: var(--color-muted);
  background: var(--color-paper-hover);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-chip);
  padding: var(--space-3xs) var(--space-xs);
  pointer-events: none;
  line-height: 1.3;
}

/* ================= HOMEPAGE ================= */
.home-shell {
  max-width: var(--home-measure);
  margin-inline: auto;
  padding: var(--space-2xl) var(--gutter);
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
}

.home-header {
  padding-bottom: var(--space-xl);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.resume-box {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-md) var(--space-lg);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule-2);
  border-radius: var(--radius-card);
  box-shadow: inset 2px 0 0 var(--color-ink);
}

.resume-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-3xs);
}

.resume-kicker {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-muted);
}

.resume-title {
  font-family: var(--font-display);
  font-size: var(--text-md);
  font-weight: 700;
  color: var(--color-ink);
  overflow-wrap: break-word;
}

.resume-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 0 var(--space-md);
  background: var(--color-paper-box);
  border: var(--rule-hair) solid var(--color-rule-2);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-xs);
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
}

.resume-btn:hover {
  background: var(--color-paper-hover);
  text-decoration: none;
}

.home-header h1 {
  font-family: var(--font-display);
  font-size: clamp(2rem, 4vw, 3rem);
  font-weight: 700;
  letter-spacing: var(--tracking-display);
  line-height: 1.12;
  color: var(--color-ink);
  margin-bottom: var(--space-md);
  max-width: 28ch;
}

.home-subtitle {
  font-size: var(--text-lead);
  font-weight: 500;
  line-height: 1.62;
  color: var(--color-muted);
  max-width: 65ch;
}

.home-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
  margin-bottom: var(--space-lg);
}

.home-title-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-2xs);
}

.curriculum-heading {
  font-family: var(--font-display);
  font-size: var(--text-section);
  font-weight: 700;
  line-height: 1.2;
  color: var(--color-ink);
}

.home-summary {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-muted);
  font-variant-numeric: tabular-nums;
}

.control-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-xs);
  min-height: 38px;
  padding: var(--space-xs) var(--space-md);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-sm);
  font-weight: 600;
  white-space: nowrap;
  flex-shrink: 0;
  cursor: pointer;
  transition: background-color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out);
}

.control-btn:hover {
  background: var(--color-paper-hover);
  border-color: var(--color-muted);
}

.control-btn:active {
  transform: translateY(1px);
}

/* 3-Column Tiered Editorial Chapter Grid */
.chapters-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-lg);
  align-items: start;
}

.chapter-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-lg);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  color: var(--color-ink);
  transition: background-color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out);
}

.chapter-card:hover {
  background: var(--color-paper-box);
  border-color: var(--color-dim);
}

.chapter-card.is-open {
  border-color: var(--color-rule-2);
}

.chapter-head {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.chapter-head-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
}

.chapter-numeral {
  font-family: var(--font-display);
  font-size: var(--text-section);
  font-weight: 700;
  line-height: 1;
  font-variant-numeric: tabular-nums;
  color: var(--color-ink);
}

.chapter-right {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  flex-shrink: 0;
}

.chapter-count {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.chapter-trigger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 32px;
  min-height: 32px;
  padding: 0;
  background: var(--color-paper-box);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-muted);
  white-space: nowrap;
  cursor: pointer;
  transition: background-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out);
}

.chapter-trigger:hover {
  color: var(--color-ink);
  border-color: var(--color-muted);
}

.chapter-body-copy {
  display: flex;
  flex-direction: column;
  gap: var(--space-2xs);
}

.chapter-title {
  font-family: var(--font-body);
  font-size: var(--text-title);
  font-weight: 600;
  line-height: 1.35;
  letter-spacing: 0;
  color: var(--color-ink);
}

.chapter-desc {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-muted);
  line-height: 1.55;
}

.chevron {
  width: 18px;
  height: 18px;
  color: inherit;
  transition: transform var(--dur-short) var(--ease-out);
}

.chapter-card.is-open .chevron {
  transform: rotate(180deg);
}

.chapter-panel {
  padding-top: var(--space-md);
  border-top: var(--rule-hair) solid var(--color-rule);
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.panel-kicker {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-ink);
}

.article-list {
  list-style: none;
  margin: 0;
  padding: 0;
  max-height: 300px;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  display: flex;
  flex-direction: column;
  gap: var(--space-3xs);
}

.article-list::-webkit-scrollbar {
  width: 6px;
}

.article-list::-webkit-scrollbar-track {
  background: transparent;
}

.article-list::-webkit-scrollbar-thumb {
  background: var(--color-rule);
  border-radius: var(--radius-pill);
}

.article-link-item {
  display: block;
  min-width: 0;
}

.article-link {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: var(--space-xs) var(--space-xs);
  border-radius: var(--radius-pill);
  color: var(--color-muted);
  text-decoration: none;
  min-width: 0;
  transition: background-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out);
}

.article-link:hover {
  text-decoration: none;
  background: var(--color-paper-hover);
  color: var(--color-ink);
}

.article-link-main {
  display: flex;
  align-items: baseline;
  gap: var(--space-xs);
  min-width: 0;
}

.article-idx {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-dim);
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}

.article-name {
  font-size: var(--text-sm);
  font-weight: 500;
  line-height: 1.45;
  color: inherit;
  overflow-wrap: break-word;
}

.article-time {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-dim);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  flex-shrink: 0;
}

.empty-state {
  display: none;
  text-align: center;
  padding: var(--space-xl) var(--space-lg);
  color: var(--color-muted);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  margin-top: var(--space-md);
}

/* Stitch Two-Column Colophon Footer */
.site-footer {
  border-top: var(--rule-hair) solid var(--color-rule);
  background: var(--color-paper-3);
  color: var(--color-muted);
  margin-top: var(--space-xl);
}

.footer-inner {
  max-width: var(--home-measure);
  margin-inline: auto;
  padding: var(--space-2xl) var(--gutter);
  display: grid;
  grid-template-columns: 7fr 5fr;
  gap: var(--space-xl);
  align-items: center;
}

.footer-left {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.footer-left h2 {
  font-family: var(--font-display);
  font-size: var(--text-section);
  font-weight: 700;
  color: var(--color-ink);
}

.footer-left p {
  font-size: var(--text-sm);
  color: var(--color-muted);
  max-width: 65ch;
}

.footer-sources {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-sm);
}

.footer-sources li {
  position: relative;
  padding-left: var(--space-md);
  font-size: var(--text-sm);
  color: var(--color-muted);
  line-height: 1.5;
}

.footer-sources li::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0.62em;
  width: 6px;
  height: 1px;
  background: var(--color-ink);
}

.disclaimer-card {
  padding: var(--space-lg);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  font-size: var(--text-sm);
  color: var(--color-muted);
  line-height: 1.6;
}

.disclaimer-card a {
  font-family: var(--font-body);
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-ink);
  text-decoration: underline;
  text-decoration-color: var(--color-rule-2);
}

.disclaimer-card a:hover {
  text-decoration-color: var(--color-ink);
}

/* ================= ARTICLE READING SHELL ================= */
.docs-layout {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  min-height: 100vh;
}

.mobile-topbar {
  display: none;
}

.sidebar {
  background: var(--color-paper-2);
  border-right: var(--rule-hair) solid var(--color-rule);
  position: sticky;
  top: 0;
  height: 100dvh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sidebar-top-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  margin-bottom: var(--space-sm);
}

.sidebar-close {
  display: none;
  min-width: 44px;
  min-height: 44px;
  align-items: center;
  justify-content: center;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-xs);
  font-weight: 500;
  cursor: pointer;
}

.sidebar-header {
  padding: var(--space-md);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.home-link {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-muted);
  text-decoration: none;
  margin-bottom: var(--space-sm);
  transition: color var(--dur-micro) var(--ease-out);
}

.home-link:hover {
  text-decoration: none;
  color: var(--color-ink);
}

.sidebar-brand {
  font-family: var(--font-display);
  font-size: var(--text-md);
  font-weight: 500;
  letter-spacing: -0.015em;
  color: var(--color-ink);
  margin-bottom: var(--space-sm);
}

.sidebar-filter {
  width: 100%;
  height: 34px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-xs);
  transition: border-color var(--dur-micro) var(--ease-out);
}

.sidebar-filter::placeholder {
  color: var(--color-dim);
}

.sidebar-filter:focus {
  border-color: var(--color-rule-2);
  outline: none;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-sm) var(--space-xs) var(--space-lg);
}

.side-chapter {
  margin-bottom: var(--space-2xs);
}

.side-chapter-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-xs);
  padding: var(--space-xs) var(--space-sm);
  background: transparent;
  border: 0;
  border-radius: var(--radius-pill);
  color: var(--color-muted);
  font-size: var(--text-xs);
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out);
}

.side-chapter-btn > span {
  overflow: hidden;
  text-overflow: ellipsis;
}

.side-chapter-btn:hover {
  background: var(--color-paper-hover);
  color: var(--color-ink);
}

.side-chapter.is-current > .side-chapter-btn {
  color: var(--color-ink);
}

.side-chevron {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  transition: transform var(--dur-short) var(--ease-out);
}

.side-chapter.is-open .side-chevron {
  transform: rotate(180deg);
}

.side-articles {
  list-style: none;
  margin: var(--space-3xs) 0 var(--space-xs) var(--space-sm);
  padding: 0 0 0 var(--space-xs);
  border-left: var(--rule-hair) solid var(--color-rule);
}

.side-article-link {
  display: block;
  padding: var(--space-2xs) var(--space-sm);
  margin: var(--space-3xs) 0;
  border-radius: 0 var(--radius-pill) var(--radius-pill) 0;
  font-size: var(--text-xs);
  line-height: 1.4;
  color: var(--color-muted);
  text-decoration: none;
  transition: background-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out);
}

.side-article-link:hover {
  text-decoration: none;
  background: var(--color-paper-hover);
  color: var(--color-ink);
}

.side-article-link.is-active {
  background: var(--color-paper-3);
  color: var(--color-ink);
  font-weight: 500;
  box-shadow: inset 2px 0 0 var(--color-ink);
}

/* ================= ARTICLE CONTENT ================= */
.article-main {
  min-width: 0;
  padding: var(--space-xl) var(--space-2xl) var(--space-3xl);
}

.article-container {
  max-width: var(--measure);
  width: 100%;
  min-width: 0;
  margin-inline: auto;
}

.article-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding-bottom: var(--space-md);
  margin-bottom: var(--space-lg);
  border-bottom: var(--rule-hair) solid var(--color-rule);
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.breadcrumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-xs);
}

.breadcrumb a {
  color: var(--color-muted);
  text-decoration: none;
}

.breadcrumb a:hover {
  color: var(--color-ink);
  text-decoration: underline;
}

.breadcrumb-sep {
  color: var(--color-dim);
}

.prose {
  color: var(--color-ink-2);
  font-size: var(--text-md);
  font-weight: 500;
  line-height: 1.7;
  overflow-wrap: break-word;
  min-width: 0;
  max-width: 100%;
}

.prose > h1:first-child {
  margin-top: 0;
  font-size: clamp(1.75rem, 3vw, 2.25rem);
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: var(--tracking-display);
  color: var(--color-ink);
  margin-bottom: var(--space-lg);
  max-width: 34ch;
}

.prose h1 {
  font-size: var(--text-2xl);
  color: var(--color-ink);
  margin: var(--space-xl) 0 var(--space-md);
  max-width: 34ch;
}

.prose h2 {
  font-size: var(--text-section);
  color: var(--color-ink);
  margin: var(--space-xl) 0 var(--space-md);
  padding-bottom: var(--space-xs);
  border-bottom: var(--rule-hair) solid var(--color-rule);
  line-height: 1.25;
  max-width: 42ch;
}

.prose h3 {
  font-size: var(--text-title);
  color: var(--color-ink);
  margin: var(--space-lg) 0 var(--space-sm);
  line-height: 1.3;
  max-width: 48ch;
}

.prose h4 {
  font-size: var(--text-md);
  color: var(--color-ink);
  margin: var(--space-md) 0 var(--space-xs);
}

.prose p {
  margin: var(--space-md) 0;
  max-width: 68ch;
}

.prose ul, .prose ol {
  margin: var(--space-md) 0;
  padding-left: var(--space-lg);
  max-width: 68ch;
}

.prose li {
  margin: var(--space-2xs) 0;
}

.prose strong {
  color: var(--color-ink);
  font-weight: 600;
}

.prose a {
  color: var(--color-ink);
  text-decoration: underline;
  text-decoration-color: var(--color-muted);
  overflow-wrap: anywhere;
}

.prose a:hover {
  color: var(--color-ink);
  text-decoration-color: var(--color-ink);
}

.prose hr {
  border: 0;
  border-top: var(--rule-hair) solid var(--color-rule);
  margin: var(--space-xl) 0;
}

.prose blockquote {
  margin: var(--space-lg) 0;
  padding: var(--space-sm) var(--space-md);
  border-left: 2px solid var(--color-ink);
  background: var(--color-paper-2);
  border-radius: 0 var(--radius-pill) var(--radius-pill) 0;
  color: var(--color-ink-2);
}

.prose blockquote p {
  margin: var(--space-2xs) 0;
}

.prose code {
  font-family: var(--font-outlier);
  font-size: 0.875em;
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  color: var(--color-ink);
  padding: var(--space-3xs) var(--space-xs);
  border-radius: var(--radius-chip);
  overflow-wrap: anywhere;
}

.prose pre {
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  padding: var(--space-md);
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin: var(--space-lg) 0;
  line-height: 1.55;
  position: relative;
}

.prose pre code {
  background: transparent;
  border: 0;
  color: var(--color-ink);
  padding: 0;
  font-size: var(--text-sm);
  overflow-wrap: normal;
}

.prose .highlight,
.prose .code-box {
  position: relative;
  margin: var(--space-lg) 0;
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  overflow: hidden;
}

.prose .highlight pre,
.prose .code-box pre {
  margin: 0;
  border: 0;
  border-radius: 0;
}

.code-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: var(--space-2xs) var(--space-sm) var(--space-2xs) var(--space-md);
  background: var(--color-paper-2);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.code-lang {
  font-family: var(--font-outlier);
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.copy-btn {
  min-height: 36px;
  min-width: 56px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  color: var(--color-ink-2);
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 500;
  border-radius: var(--radius-pill);
  cursor: pointer;
  white-space: nowrap;
  transition: color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out), background-color var(--dur-micro) var(--ease-out);
}

.copy-btn:hover {
  color: var(--color-ink);
  border-color: var(--color-rule-2);
  background: var(--color-paper-hover);
}

/* Equations & Math Overflow Protection */
.prose .arithmatex {
  position: relative;
  display: inline-block;
  max-width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  vertical-align: bottom;
  -webkit-overflow-scrolling: touch;
}

.prose div.arithmatex,
.katex-display {
  position: relative;
  display: block;
  max-width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  -webkit-overflow-scrolling: touch;
  padding: var(--space-xs) 0;
}

.katex-mathml {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  border: 0;
  overflow: hidden;
  clip: rect(1px, 1px, 1px, 1px);
}

.table-wrap {
  position: relative;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  margin: var(--space-lg) 0;
  border-top: var(--rule-hair) solid var(--color-rule);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.prose table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-sm);
}

.prose th, .prose td {
  padding: var(--space-sm) var(--space-md);
  text-align: left;
  border-bottom: var(--rule-hair) solid var(--color-rule);
  vertical-align: top;
}

.prose th {
  color: var(--color-muted);
  font-weight: 500;
  font-size: var(--text-xs);
}

.prose tr:last-child td {
  border-bottom: 0;
}

.prose img {
  margin: var(--space-lg) auto;
  background: var(--color-diagram-bg);
  padding: var(--space-sm);
  border-radius: var(--radius-card);
  border: var(--rule-hair) solid var(--color-rule);
}

.figure-box {
  margin: var(--space-lg) 0;
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  overflow: hidden;
}

.figure-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: var(--space-2xs) var(--space-sm) var(--space-2xs) var(--space-md);
  background: var(--color-paper-2);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.figure-label {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.figure-expand-btn {
  min-height: 36px;
  min-width: 64px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-xs);
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
}

.figure-expand-btn:hover {
  background: var(--color-paper-hover);
  border-color: var(--color-rule-2);
}

.figure-scroll {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  padding: var(--space-md);
  text-align: center;
}

.figure-box img {
  margin: 0 auto;
  border: 0;
  cursor: zoom-in;
}

.figure-box .mermaid {
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  border-radius: 0;
  cursor: zoom-in;
}

.figure-box .mermaid svg {
  max-width: 100%;
  height: auto;
  margin-inline: auto;
}

/* Fullscreen Diagram & Image Lightbox */
.diagram-lightbox {
  position: fixed;
  inset: 0;
  z-index: var(--z-modal);
  background: var(--color-paper);
  display: flex;
  flex-direction: column;
}

.lightbox-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: max(var(--space-xs), env(safe-area-inset-top)) var(--space-md) var(--space-xs);
  background: var(--color-paper-2);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.lightbox-title {
  font-size: var(--text-xs);
  color: var(--color-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lightbox-controls {
  display: flex;
  align-items: center;
  gap: var(--space-2xs);
  flex-shrink: 0;
}

.lightbox-btn {
  min-width: 44px;
  min-height: 44px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.lightbox-stage {
  flex: 1;
  overflow: hidden;
  touch-action: none;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-md);
  cursor: grab;
}

.lightbox-stage:active {
  cursor: grabbing;
}

.lightbox-content {
  transform-origin: center center;
  max-width: 100%;
  max-height: 100%;
  user-select: none;
}

.lightbox-content img {
  max-width: 92vw;
  max-height: 78dvh;
  background: var(--color-diagram-bg);
  padding: var(--space-sm);
  border-radius: var(--radius-card);
}

.lightbox-content svg {
  max-width: 92vw;
  max-height: 78dvh;
  width: auto;
  height: auto;
}

.prose details {
  margin: var(--space-md) 0;
  padding: var(--space-sm) var(--space-md);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
}

.prose summary {
  cursor: pointer;
  font-weight: 500;
  color: var(--color-ink);
}

/* PDF Research Paper Viewer */
.pdf-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  margin-bottom: var(--space-md);
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
}

.pdf-meta {
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-muted);
}

.pdf-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-xs);
}

.pdf-zoom-group {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3xs);
}

.pdf-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2xs);
  min-height: 36px;
  min-width: 40px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-xs);
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color var(--dur-micro) var(--ease-out), border-color var(--dur-micro) var(--ease-out);
}

.prose .pdf-btn {
  color: var(--color-ink);
  text-decoration: none;
}

.prose .pdf-btn:hover,
.pdf-btn:hover {
  background: var(--color-paper-hover);
  border-color: var(--color-rule-2);
  text-decoration: none;
}

.pdf-viewer {
  width: 100%;
  height: min(82dvh, 920px);
  overflow: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  touch-action: pan-x pan-y pinch-zoom;
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  background: var(--color-paper-3);
  padding: var(--space-sm);
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.pdf-viewer::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.pdf-viewer::-webkit-scrollbar-track {
  background: var(--color-paper-3);
  border-radius: var(--radius-card);
}

.pdf-viewer::-webkit-scrollbar-thumb {
  background: var(--color-rule);
  border-radius: var(--radius-pill);
}

.pdf-viewer::-webkit-scrollbar-thumb:hover {
  background: var(--color-rule-2);
}

@supports not selector(::-webkit-scrollbar) {
  .pdf-viewer {
    scrollbar-width: thin;
    scrollbar-color: var(--color-rule) var(--color-paper-3);
  }
}

.pdf-viewer:focus {
  outline: none;
  border-color: var(--color-rule-2);
}

.pdf-viewer.is-fallback {
  padding: 0;
  overflow: hidden;
}

.pdf-page-slot {
  width: calc(100% * var(--pdf-zoom, 1));
  background: var(--color-paper-2);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-chip);
  overflow: hidden;
  flex-shrink: 0;
}

.pdf-page-canvas {
  width: 100%;
  height: auto;
  display: block;
  filter: brightness(0.94);
}

.pdf-status {
  padding: var(--space-xl);
  text-align: center;
  color: var(--color-muted);
  font-size: var(--text-sm);
}

.pdf-frame {
  width: 100%;
  height: 100%;
  border: 0;
  background: var(--color-paper-3);
  display: block;
}

.prose .mermaid {
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  padding: var(--space-md);
  margin: var(--space-lg) 0;
  overflow-x: auto;
  text-align: center;
  font-family: var(--font-outlier);
  font-size: var(--text-xs);
  color: var(--color-muted);
}

/* Mobile One-Hand Bottom Dock & ToC Sheet */
.mobile-dock {
  display: none;
}

.toc-sheet-backdrop {
  display: none;
  position: fixed;
  inset: 0;
  background: var(--color-backdrop);
  z-index: var(--z-sticky-nav);
}

.toc-sheet-backdrop.is-open {
  display: block;
}

.toc-sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  max-height: 72dvh;
  background: var(--color-paper-2);
  border-top: var(--rule-hair) solid var(--color-rule-2);
  border-radius: var(--radius-card) var(--radius-card) 0 0;
  z-index: var(--z-modal);
  display: flex;
  flex-direction: column;
  padding-bottom: max(var(--space-sm), env(safe-area-inset-bottom));
  transform: translateY(105%);
  transition: transform var(--dur-short) var(--ease-out);
}

.toc-sheet.is-open {
  transform: translateY(0);
}

.toc-sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}

.toc-sheet-title {
  font-family: var(--font-display);
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-ink);
}

.toc-sheet-close {
  min-width: 44px;
  min-height: 44px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-xs);
  cursor: pointer;
}

.toc-sheet-body {
  flex: 1;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  padding: var(--space-xs) var(--space-sm);
}

.toc-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.toc-link {
  display: flex;
  align-items: center;
  min-height: 44px;
  padding: var(--space-xs) var(--space-sm);
  border-radius: var(--radius-pill);
  color: var(--color-ink-2);
  text-decoration: none;
  font-size: var(--text-sm);
  line-height: 1.35;
}

.toc-link.is-sub {
  padding-left: var(--space-lg);
  color: var(--color-muted);
  font-size: var(--text-xs);
}

.toc-link.is-active {
  background: var(--color-paper-3);
  color: var(--color-ink);
  box-shadow: inset 2px 0 0 var(--color-ink);
}

.toc-pdf-form {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-xs) var(--space-sm) var(--space-sm);
}

.toc-pdf-input {
  width: 88px;
  min-height: 44px;
  padding: 0 var(--space-sm);
  background: var(--color-paper-3);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-pill);
  color: var(--color-ink);
  font-size: var(--text-sm);
}

/* Previous / Next Article Footer */
.pager {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-md);
  margin-top: var(--space-2xl);
  padding-top: var(--space-lg);
  border-top: var(--rule-hair) solid var(--color-rule);
}

.pager-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-2xs);
  padding: var(--space-md) var(--space-lg);
  border: var(--rule-hair) solid var(--color-rule);
  border-radius: var(--radius-card);
  background: var(--color-paper-2);
  color: var(--color-ink);
  text-decoration: none;
  transition: border-color var(--dur-micro) var(--ease-out), background-color var(--dur-micro) var(--ease-out);
}

.pager-card:hover {
  text-decoration: none;
  border-color: var(--color-rule-2);
  background: var(--color-paper-hover);
}

.pager-card:hover .pager-title {
  color: var(--color-ink);
}

.pager-card.next {
  text-align: right;
  align-items: flex-end;
}

.pager-card.is-empty {
  visibility: hidden;
}

.pager-label {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2xs);
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-muted);
}

.pager-title {
  font-family: var(--font-display);
  font-size: var(--text-md);
  font-weight: 500;
  color: var(--color-ink);
  transition: color var(--dur-micro) var(--ease-out);
}

.pager-sub {
  font-size: var(--text-xs);
  color: var(--color-dim);
}

/* Responsive & Mobile-First Breakpoints */
@media (max-width: 64rem) {
  .chapters-list {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 60rem) {
  .topbar-inner {
    flex-wrap: wrap;
    padding: max(var(--space-xs), env(safe-area-inset-top)) var(--space-md) var(--space-sm);
  }
  .topbar-tools {
    flex: 1 1 100%;
  }
  .search-input {
    min-height: 44px;
    padding: 0 var(--space-md) 0 var(--space-xl);
  }
  .kbd-hint {
    display: none;
  }
  .home-shell {
    padding: var(--space-lg) var(--space-md);
  }
  .footer-inner {
    grid-template-columns: minmax(0, 1fr);
    padding: var(--space-xl) var(--space-md);
    gap: var(--space-lg);
  }
  .control-btn {
    min-height: 44px;
    min-width: 44px;
    padding: 0 var(--space-md);
  }
  .chapter-trigger {
    min-width: 44px;
    min-height: 44px;
  }
  .article-link {
    min-height: 44px;
    align-items: center;
  }
  .docs-layout {
    grid-template-columns: minmax(0, 1fr);
  }
  .mobile-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-sm);
    padding: max(var(--space-xs), env(safe-area-inset-top)) var(--space-md) var(--space-xs);
    background: var(--color-paper-2);
    color: var(--color-ink);
    border-bottom: var(--rule-hair) solid var(--color-rule);
  }
  .mobile-topbar .home-link {
    min-height: 44px;
    margin-bottom: 0;
  }
  .menu-toggle {
    min-height: 44px;
    min-width: 44px;
    padding: 0 var(--space-md);
    background: var(--color-paper-3);
    border: var(--rule-hair) solid var(--color-rule);
    color: var(--color-ink);
    font-size: var(--text-xs);
    font-weight: 500;
    border-radius: var(--radius-pill);
    cursor: pointer;
    white-space: nowrap;
  }
  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    height: 100dvh;
    width: min(320px, 88vw);
    padding-bottom: max(var(--space-md), env(safe-area-inset-bottom));
    z-index: var(--z-modal);
    transform: translateX(-100%);
    transition: transform var(--dur-short) var(--ease-out);
  }
  .sidebar.is-open {
    transform: translateX(0);
  }
  .sidebar-close {
    display: inline-flex;
  }
  .sidebar-filter {
    min-height: 44px;
  }
  .side-chapter-btn,
  .side-article-link {
    min-height: 44px;
    display: flex;
    align-items: center;
  }
  .sidebar-backdrop {
    display: none;
    position: fixed;
    inset: 0;
    background: var(--color-backdrop);
    z-index: var(--z-sticky-nav);
  }
  .sidebar-backdrop.is-open {
    display: block;
  }
  .article-main {
    padding: var(--space-md) var(--space-md) calc(var(--space-3xl) + var(--space-lg) + env(safe-area-inset-bottom));
  }
  .copy-btn,
  .figure-expand-btn,
  .pdf-btn {
    min-height: 44px;
    min-width: 44px;
  }
  .pdf-viewer {
    height: calc(100dvh - 16rem);
    min-height: 360px;
    max-height: 76dvh;
  }
  .mobile-dock {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: var(--z-sticky-nav);
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    background: var(--color-paper-2);
    border-top: var(--rule-hair) solid var(--color-rule-2);
    padding-bottom: env(safe-area-inset-bottom);
    transition: transform var(--dur-short) var(--ease-out);
  }
  .mobile-dock.is-hidden {
    transform: translateY(105%);
    pointer-events: none;
  }
  .dock-btn {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-3xs);
    min-height: 52px;
    padding: var(--space-xs) var(--space-2xs);
    background: transparent;
    border: 0;
    color: var(--color-ink-2);
    font-size: var(--text-xs);
    font-weight: 500;
    text-decoration: none;
    white-space: nowrap;
    cursor: pointer;
  }
  .dock-btn:active {
    background: var(--color-paper-hover);
    color: var(--color-ink);
  }
  .dock-btn.is-disabled {
    opacity: 0.4;
    pointer-events: none;
  }
  .pager {
    grid-template-columns: 1fr;
    margin-top: var(--space-xl);
  }
  .pager-card {
    min-height: 56px;
  }
  .pager-card.next {
    text-align: left;
    align-items: flex-start;
  }
}

@media (max-width: 48rem) {
  .chapters-list {
    grid-template-columns: minmax(0, 1fr);
  }
  .footer-sources {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 40rem) {
  .topbar-inner {
    padding: max(var(--space-xs), env(safe-area-inset-top)) var(--space-sm) var(--space-sm);
  }
  .home-shell {
    padding: var(--space-md) var(--space-sm) var(--space-lg);
    gap: var(--space-lg);
  }
  .home-header {
    padding-bottom: var(--space-lg);
  }
  .home-header h1 {
    font-size: clamp(2rem, 8vw, 2.5rem);
  }
  .home-subtitle {
    font-size: var(--text-md);
  }
  .resume-box {
    flex-direction: column;
    align-items: stretch;
    padding: var(--space-md);
  }
  .chapter-card {
    padding: var(--space-md);
  }
  .article-link {
    min-height: 44px;
    padding: var(--space-xs) var(--space-sm);
  }
  .footer-inner {
    padding: var(--space-xl) var(--space-sm);
  }
  .disclaimer-card {
    padding: var(--space-md);
  }
  .article-main {
    padding: var(--space-md) var(--space-sm) calc(var(--space-3xl) + var(--space-lg) + env(safe-area-inset-bottom));
  }
  .prose {
    font-size: var(--text-md);
    line-height: 1.68;
  }
  .prose > h1:first-child {
    font-size: clamp(1.5rem, 6.2vw, 1.95rem);
    margin-bottom: var(--space-md);
  }
  .prose h2 {
    font-size: var(--text-lg);
    margin: var(--space-lg) 0 var(--space-sm);
  }
  .prose h3 {
    font-size: var(--text-md);
    margin: var(--space-md) 0 var(--space-xs);
  }
  .prose ul, .prose ol {
    padding-left: var(--space-md);
  }
  .prose th, .prose td {
    padding: var(--space-xs) var(--space-sm);
    font-size: var(--text-xs);
  }
  .prose pre {
    padding: var(--space-sm) var(--space-md);
  }
  .prose pre code {
    font-size: var(--text-xs);
  }
  .figure-scroll {
    padding: var(--space-sm);
  }
  .pdf-toolbar {
    padding: var(--space-sm);
  }
  .pdf-actions {
    width: 100%;
    justify-content: space-between;
  }
}

@media (hover: none), (pointer: coarse) {
  .kbd-hint {
    display: none;
  }
  .chapter-card:hover {
    background: var(--color-paper-2);
    border-color: var(--color-rule);
  }
  .article-link:hover {
    background: transparent;
    color: var(--color-muted);
  }
}

/* Tokenized Syntax Highlighting */
.highlight .hll { background: var(--color-paper-2); }
.highlight .c, .highlight .ch, .highlight .cm, .highlight .cp, .highlight .cpf, .highlight .c1, .highlight .cs { color: var(--syn-cm); font-style: italic; }
.highlight .k, .highlight .kc, .highlight .kd, .highlight .kn, .highlight .kp, .highlight .kr, .highlight .kt { color: var(--syn-kw); }
.highlight .s, .highlight .sa, .highlight .sb, .highlight .sc, .highlight .dl, .highlight .sd, .highlight .s2, .highlight .se, .highlight .sh, .highlight .si, .highlight .sx, .highlight .sr, .highlight .s1, .highlight .ss { color: var(--syn-str); }
.highlight .m, .highlight .mb, .highlight .mf, .highlight .mh, .highlight .mi, .highlight .il, .highlight .mo { color: var(--syn-num); }
.highlight .nf, .highlight .fm, .highlight .nb, .highlight .bp { color: var(--syn-fn); }
.highlight .nc, .highlight .nn, .highlight .no, .highlight .nd, .highlight .ni, .highlight .ne { color: var(--syn-type); }
.highlight .o, .highlight .ow, .highlight .p { color: var(--syn-op); }
.highlight .err, .highlight .gr, .highlight .gd { color: var(--syn-err); }
.highlight .gi { color: var(--syn-str); }
"""


def generate_js() -> str:
    return """// Engineering Knowledge Base — Accordion, Sidebar, Search & Copy Interactions
document.addEventListener("DOMContentLoaded", () => {
  // 1. Homepage Chapter Accordions
  const chapterCards = document.querySelectorAll(".chapter-card");
  const setCardOpen = (card, open) => {
    const btn = card.querySelector(".chapter-trigger");
    const panel = card.querySelector(".chapter-panel");
    card.classList.toggle("is-open", open);
    if (btn) btn.setAttribute("aria-expanded", String(open));
    if (panel) panel.hidden = !open;
  };

  chapterCards.forEach((card) => {
    const btn = card.querySelector(".chapter-trigger");
    const panel = card.querySelector(".chapter-panel");
    if (!btn || !panel) return;

    btn.addEventListener("click", () => {
      const open = !card.classList.contains("is-open");
      setCardOpen(card, open);
});
});

  // Open specific chapter when navigated via #chapter-N hash
  const openChapterFromHash = () => {
    const m = window.location.hash.match(/^#chapter-(\\d+)$/);
    if (!m) return;
    const target = document.getElementById(`chapter-${m[1]}`);
    if (target) {
      chapterCards.forEach((c) => setCardOpen(c, c === target));
      target.scrollIntoView({ behavior: "smooth", block: "start"});
    }
  };
  openChapterFromHash();
  window.addEventListener("hashchange", openChapterFromHash);

  // Expand / Collapse All toggle on Homepage
  const toggleAllBtn = document.getElementById("toggle-all-chapters");
  const toggleAllLabel = document.getElementById("expand-all-label");
  if (toggleAllBtn && chapterCards.length) {
    let allOpen = false;
    toggleAllBtn.addEventListener("click", () => {
      allOpen = !allOpen;
      chapterCards.forEach((card) => setCardOpen(card, allOpen));
      toggleAllBtn.setAttribute("aria-expanded", String(allOpen));
      if (toggleAllLabel) toggleAllLabel.textContent = allOpen ? "Collapse all" : "Expand all";
      else toggleAllBtn.textContent = allOpen ? "Collapse all" : "Expand all";
    });
  }

  // Keyboard shortcut '/' focuses active search input
  const homeSearch = document.getElementById("home-search");
  const sideFilter = document.getElementById("sidebar-filter");
  document.addEventListener("keydown", (e) => {
    if (e.key !== "/" || e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = (document.activeElement?.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea") return;
    const target = homeSearch || sideFilter;
    if (target) {
      e.preventDefault();
      target.focus();
    }
  });

  // Homepage live search filter
  const emptyState = document.getElementById("home-empty");
  const visibleCount = document.getElementById("visible-count");
  const baseSummary = visibleCount ? visibleCount.textContent : "";
  if (homeSearch && chapterCards.length) {
    homeSearch.addEventListener("input", () => {
      const q = homeSearch.value.trim().toLowerCase();
      let visibleChapters = 0;

      chapterCards.forEach((card) => {
        const items = card.querySelectorAll(".article-link-item");
        const chapterText = (card.dataset.chapterText || "").toLowerCase();

        if (!q) {
          card.style.display = "";
          items.forEach((li) => (li.style.display = ""));
          setCardOpen(card, false);
          visibleChapters++;
          return;
        }

        let matchedItems = 0;
        const chapterMatches = chapterText.includes(q);
        items.forEach((li) => {
          const match = chapterMatches || li.textContent.toLowerCase().includes(q);
          li.style.display = match ? "" : "none";
          if (match) matchedItems++;
        });

        const showCard = matchedItems > 0;
        card.style.display = showCard ? "" : "none";
        if (showCard) {
          setCardOpen(card, true);
          visibleChapters++;
        }
      });

      if (visibleCount) {
        visibleCount.textContent = q ? `Showing ${visibleChapters} of ${chapterCards.length} chapters` : baseSummary;
      }
      if (emptyState) {
        emptyState.style.display = visibleChapters === 0 ? "block" : "none";
      }
    });
  }

  // 2. Article Sidebar Chapter Accordions
  const sideChapters = document.querySelectorAll(".side-chapter");
  sideChapters.forEach((group) => {
    const btn = group.querySelector(".side-chapter-btn");
    const list = group.querySelector(".side-articles");
    if (!btn || !list) return;

    btn.addEventListener("click", () => {
      const open = group.classList.toggle("is-open");
      btn.setAttribute("aria-expanded", String(open));
      list.hidden = !open;
});
});

  const activeLink = document.querySelector(".side-article-link.is-active");
  if (activeLink) {
    activeLink.scrollIntoView({ block: "center"});
  }

  if (sideFilter && sideChapters.length) {
    sideFilter.addEventListener("input", () => {
      const q = sideFilter.value.trim().toLowerCase();
      sideChapters.forEach((group) => {
        const btn = group.querySelector(".side-chapter-btn");
        const list = group.querySelector(".side-articles");
        const items = group.querySelectorAll(".side-article-item");
        if (!q) {
          group.style.display = "";
          items.forEach((li) => (li.style.display = ""));
          const isCurr = group.classList.contains("is-current");
          group.classList.toggle("is-open", isCurr);
          if (btn) btn.setAttribute("aria-expanded", String(isCurr));
          if (list) list.hidden = !isCurr;
          return;
        }
        let hits = 0;
        items.forEach((li) => {
          const match = li.textContent.toLowerCase().includes(q);
          li.style.display = match ? "" : "none";
          if (match) hits++;
});
        group.style.display = hits > 0 ? "" : "none";
        if (hits > 0) {
          group.classList.add("is-open");
          if (btn) btn.setAttribute("aria-expanded", "true");
          if (list) list.hidden = false;
        }
});
});
  }

  // Mobile sidebar drawer with Close button & Escape handling
  const menuToggle = document.getElementById("mobile-menu-toggle");
  const sidebar = document.getElementById("docs-sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  const sidebarClose = document.getElementById("sidebar-close");
  if (menuToggle && sidebar && backdrop) {
    const syncSidebarInert = () => {
      const mobile = window.matchMedia("(max-width: 60rem)").matches;
      sidebar.inert = mobile && !sidebar.classList.contains("is-open");
    };
    const setMenuOpen = (open) => {
      sidebar.classList.toggle("is-open", open);
      backdrop.classList.toggle("is-open", open);
      menuToggle.setAttribute("aria-expanded", String(open));
      syncSidebarInert();
      if (open && sidebarClose) {
        sidebarClose.focus();
      } else if (!open) {
        menuToggle.focus();
      }
    };
    syncSidebarInert();
    window.addEventListener("resize", syncSidebarInert);
    menuToggle.addEventListener("click", () => {
      const next = !sidebar.classList.contains("is-open");
      setMenuOpen(next);
    });
    if (sidebarClose) sidebarClose.addEventListener("click", () => setMenuOpen(false));
    backdrop.addEventListener("click", () => setMenuOpen(false));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && sidebar.classList.contains("is-open")) {
        setMenuOpen(false);
      }
    });
  }

  // Auto-hide mobile dock while reading downward; reveal on upward scroll or near ends
  const mobileDock = document.querySelector(".mobile-dock");
  if (mobileDock) {
    let lastY = window.scrollY;
    let dockTick = false;
    window.addEventListener("scroll", () => {
      if (dockTick) return;
      dockTick = true;
      requestAnimationFrame(() => {
        dockTick = false;
        const y = window.scrollY;
        const delta = y - lastY;
        const docH = document.documentElement.scrollHeight;
        const nearEnd = y < 80 || y + window.innerHeight >= docH - 120;
        if (nearEnd || delta < -6) {
          mobileDock.classList.remove("is-hidden");
        } else if (delta > 14 && y > 120) {
          mobileDock.classList.add("is-hidden");
        }
        lastY = y;
      });
    }, { passive: true });
    mobileDock.addEventListener("focusin", () => mobileDock.classList.remove("is-hidden"));
  }

  // 2b. Mobile Table of Contents Bottom Sheet
  const tocToggle = document.getElementById("mobile-toc-toggle");
  const tocSheet = document.getElementById("toc-sheet");
  const tocBackdrop = document.getElementById("toc-backdrop");
  const tocClose = document.getElementById("toc-sheet-close");
  const tocBody = document.getElementById("toc-sheet-body");
  if (tocToggle && tocSheet && tocBackdrop && tocBody) {
    const closeToc = () => {
      tocSheet.classList.remove("is-open");
      tocBackdrop.classList.remove("is-open");
      tocToggle.setAttribute("aria-expanded", "false");
      setTimeout(() => {
        if (!tocSheet.classList.contains("is-open")) tocSheet.hidden = true;
      }, 220);
      tocToggle.focus();
    };
    const openToc = () => {
      tocSheet.hidden = false;
      tocBackdrop.classList.add("is-open");
      tocToggle.setAttribute("aria-expanded", "true");
      requestAnimationFrame(() => {
        tocSheet.classList.add("is-open");
        if (tocClose) tocClose.focus();
      });
    };

    const headings = Array.from(document.querySelectorAll(".prose h2, .prose h3"));
    if (headings.length) {
      const ul = document.createElement("ul");
      ul.className = "toc-list";
      headings.forEach((h, idx) => {
        if (!h.id) h.id = `sec-${idx + 1}`;
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.className = h.tagName === "H3" ? "toc-link is-sub" : "toc-link";
        a.href = `#${h.id}`;
        a.textContent = h.textContent.trim();
        a.addEventListener("click", (e) => {
          e.preventDefault();
          closeToc();
          h.scrollIntoView({ behavior: "smooth", block: "start" });
        });
        li.appendChild(a);
        ul.appendChild(li);
      });
      tocBody.innerHTML = "";
      tocBody.appendChild(ul);
    } else if (!document.getElementById("pdf-viewer")) {
      tocBody.innerHTML = '<div class="pdf-status">No subheadings in this article.</div>';
    }

    tocToggle.addEventListener("click", () => {
      if (tocSheet.classList.contains("is-open")) closeToc();
      else openToc();
    });
    if (tocClose) tocClose.addEventListener("click", closeToc);
    tocBackdrop.addEventListener("click", closeToc);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && tocSheet.classList.contains("is-open")) closeToc();
    });
  }

  // 3. Wrap tables for horizontal scrolling
  document.querySelectorAll(".prose table").forEach((tbl) => {
    if (!tbl.parentElement.classList.contains("table-wrap")) {
      const wrap = document.createElement("div");
      wrap.className = "table-wrap";
      tbl.parentNode.insertBefore(wrap, tbl);
      wrap.appendChild(tbl);
    }
  });

  // 4. Add Code header bar & touch-friendly Copy buttons to code blocks
  document.querySelectorAll(".prose pre").forEach((pre) => {
    const code = pre.querySelector("code");
    if (!code) return;
    let container = pre.parentElement;
    if (!container.classList.contains("highlight")) {
      container = document.createElement("div");
      container.className = "code-box";
      pre.parentNode.insertBefore(container, pre);
      container.appendChild(pre);
    }
    if (container.querySelector(".code-bar")) return;

    const clsMatch = (code.className || "").match(/language-([a-zA-Z0-9_+-]+)/);
    const langLabel = clsMatch ? clsMatch[1] : "code";

    const bar = document.createElement("div");
    bar.className = "code-bar";

    const label = document.createElement("span");
    label.className = "code-lang";
    label.textContent = langLabel;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.textContent = "Copy";
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(code.innerText);
        btn.textContent = "Copied";
        setTimeout(() => (btn.textContent = "Copy"), 1400);
      } catch {
        btn.textContent = "Failed";
      }
    });

    bar.appendChild(label);
    bar.appendChild(btn);
    container.insertBefore(bar, container.firstChild);
  });

  // 4b. Wrap Diagrams & Images with Expand + Pinch/Zoom Lightbox
  let lightboxEl = null;
  const openLightbox = (titleText, nodeClone, opener) => {
    if (lightboxEl) lightboxEl.remove();
    let scale = 1;
    let tx = 0;
    let ty = 0;

    lightboxEl = document.createElement("div");
    lightboxEl.className = "diagram-lightbox";
    lightboxEl.setAttribute("role", "dialog");
    lightboxEl.setAttribute("aria-modal", "true");
    lightboxEl.setAttribute("aria-label", titleText || "Expanded diagram");

    const bar = document.createElement("div");
    bar.className = "lightbox-bar";
    const title = document.createElement("span");
    title.className = "lightbox-title";
    title.textContent = titleText || "Diagram";

    const controls = document.createElement("div");
    controls.className = "lightbox-controls";
    const zoomOutBtn = document.createElement("button");
    zoomOutBtn.type = "button";
    zoomOutBtn.className = "lightbox-btn";
    zoomOutBtn.setAttribute("aria-label", "Zoom out");
    zoomOutBtn.textContent = "-";

    const resetBtn = document.createElement("button");
    resetBtn.type = "button";
    resetBtn.className = "lightbox-btn";
    resetBtn.textContent = "100%";

    const zoomInBtn = document.createElement("button");
    zoomInBtn.type = "button";
    zoomInBtn.className = "lightbox-btn";
    zoomInBtn.setAttribute("aria-label", "Zoom in");
    zoomInBtn.textContent = "+";

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "lightbox-btn";
    closeBtn.textContent = "Close";

    controls.append(zoomOutBtn, resetBtn, zoomInBtn, closeBtn);
    bar.append(title, controls);

    const stage = document.createElement("div");
    stage.className = "lightbox-stage";
    const content = document.createElement("div");
    content.className = "lightbox-content";
    content.appendChild(nodeClone);
    stage.appendChild(content);
    lightboxEl.append(bar, stage);
    document.body.appendChild(lightboxEl);

    const applyTransform = () => {
      content.style.transform = `translate(${tx}px, ${ty}px) scale(${scale})`;
      resetBtn.textContent = `${Math.round(scale * 100)}%`;
    };
    const setScale = (next) => {
      scale = Math.max(0.6, Math.min(4.0, next));
      if (scale <= 1) {
        tx = 0;
        ty = 0;
      }
      applyTransform();
    };
    const close = () => {
      if (lightboxEl) {
        lightboxEl.remove();
        lightboxEl = null;
      }
      document.removeEventListener("keydown", onKey);
      if (opener && opener.focus) opener.focus();
    };
    const onKey = (e) => {
      if (e.key === "Escape") close();
      else if (e.key === "+" || e.key === "=") setScale(scale + 0.35);
      else if (e.key === "-") setScale(scale - 0.35);
      else if (e.key === "0") setScale(1);
    };

    zoomOutBtn.addEventListener("click", () => setScale(scale - 0.35));
    zoomInBtn.addEventListener("click", () => setScale(scale + 0.35));
    resetBtn.addEventListener("click", () => setScale(1));
    closeBtn.addEventListener("click", close);
    document.addEventListener("keydown", onKey);

    // Touch pinch, drag pan, wheel zoom, double-tap toggle
    const pointers = new Map();
    let lastDist = 0;
    let lastCenter = null;
    let lastTap = 0;

    stage.addEventListener("pointerdown", (e) => {
      pointers.set(e.pointerId, { x: e.pointerX ?? e.clientX, y: e.pointerY ?? e.clientY });
      if (pointers.size === 1) {
        const now = Date.now();
        if (now - lastTap < 280) {
          setScale(scale > 1.2 ? 1 : 2);
        }
        lastTap = now;
        lastCenter = { x: e.clientX, y: e.clientY };
      } else if (pointers.size === 2) {
        const pts = Array.from(pointers.values());
        lastDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      }
    });
    stage.addEventListener("pointermove", (e) => {
      if (!pointers.has(e.pointerId)) return;
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 1 && lastCenter && scale > 1) {
        tx += e.clientX - lastCenter.x;
        ty += e.clientY - lastCenter.y;
        lastCenter = { x: e.clientX, y: e.clientY };
        applyTransform();
      } else if (pointers.size === 2) {
        const pts = Array.from(pointers.values());
        const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        if (lastDist > 0) setScale(scale * (dist / lastDist));
        lastDist = dist;
      }
    });
    const endPtr = (e) => {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) lastDist = 0;
      if (pointers.size === 1) {
        const rem = Array.from(pointers.values())[0];
        lastCenter = { x: rem.x, y: rem.y };
      } else if (pointers.size === 0) {
        lastCenter = null;
      }
    };
    stage.addEventListener("pointerup", endPtr);
    stage.addEventListener("pointercancel", endPtr);
    stage.addEventListener("wheel", (e) => {
      e.preventDefault();
      setScale(scale + (e.deltaY < 0 ? 0.25 : -0.25));
    }, { passive: false });

    closeBtn.focus();
  };

  window.ekbEnhanceDiagrams = () => {
    document.querySelectorAll(".prose img, .prose .mermaid").forEach((node) => {
      if (node.closest(".figure-box")) return;
      if (node.classList.contains("mermaid") && !node.querySelector("svg")) return;

      const labelText =
        node.tagName === "IMG" ? node.getAttribute("alt") || "Diagram" : "Mermaid diagram";
      const box = document.createElement("div");
      box.className = "figure-box";
      const bar = document.createElement("div");
      bar.className = "figure-bar";
      const label = document.createElement("span");
      label.className = "figure-label";
      label.textContent = labelText;
      const expandBtn = document.createElement("button");
      expandBtn.type = "button";
      expandBtn.className = "figure-expand-btn";
      expandBtn.textContent = "Expand";

      const scroll = document.createElement("div");
      scroll.className = "figure-scroll";
      node.parentNode.insertBefore(box, node);
      bar.append(label, expandBtn);
      scroll.appendChild(node);
      box.append(bar, scroll);

      const triggerOpen = () => {
        const cloneTarget =
          node.tagName === "IMG"
            ? node.cloneNode(true)
            : node.querySelector("svg").cloneNode(true);
        openLightbox(labelText, cloneTarget, expandBtn);
      };
      expandBtn.addEventListener("click", triggerOpen);
      node.addEventListener("click", triggerOpen);
    });
  };
  window.ekbEnhanceDiagrams();

  // 4c. Study Continuity (persist last article, scroll position, PDF page/zoom)
  const STORAGE_KEY = "ekb_study_v1";
  const bodyData = document.body.dataset;
  const readState = () => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    } catch {
      return null;
    }
  };
  const writeState = (patch) => {
    try {
      const prev = readState() || {};
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...prev, ...patch, ts: Date.now() }));
    } catch {
      // Ignore storage quota / private mode restrictions
    }
  };

  if (bodyData.articleSlug) {
    const saved = readState();
    const saveArticleScroll = () => {
      const docH = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      const pct = Math.min(100, Math.max(0, Math.round((window.scrollY / docH) * 100)));
      writeState({
        slug: bodyData.articleSlug,
        title: bodyData.articleTitle || document.title,
        chapterNumeral: bodyData.chapterNumeral || "",
        chapterTitle: bodyData.chapterTitle || "",
        isPdf: Boolean(document.getElementById("pdf-viewer")),
        scrollY: Math.round(window.scrollY),
        scrollPct: pct,
      });
    };

    if (saved && saved.slug === bodyData.articleSlug && saved.scrollY > 80 && !window.location.hash && !document.getElementById("pdf-viewer")) {
      requestAnimationFrame(() => window.scrollTo({ top: saved.scrollY, behavior: "instant" }));
      window.addEventListener("load", () => {
        if (window.scrollY < 40) window.scrollTo({ top: saved.scrollY, behavior: "instant" });
      }, { once: true });
    } else {
      saveArticleScroll();
    }

    let scrollSaveTimer = null;
    window.addEventListener("scroll", () => {
      if (scrollSaveTimer) return;
      scrollSaveTimer = setTimeout(() => {
        scrollSaveTimer = null;
        saveArticleScroll();
      }, 250);
    }, { passive: true });
    window.addEventListener("pagehide", saveArticleScroll);
  }

  // 5. Mobile-Optimized PDF Reader (Windowed LRU Canvas Cache + Zoom + Continuity)
  const pdfViewer = document.getElementById("pdf-viewer");
  if (pdfViewer) {
    const pdfSrc = pdfViewer.dataset.pdfSrc;
    const pdfTitle = pdfViewer.dataset.pdfTitle || "Research Paper";
    const metaEl = document.getElementById("pdf-meta");
    const baseMeta = metaEl ? metaEl.textContent : "";
    const zoomOutBtn = document.getElementById("pdf-zoom-out");
    const zoomResetBtn = document.getElementById("pdf-zoom-reset");
    const zoomInBtn = document.getElementById("pdf-zoom-in");

    const mountIframeFallback = () => {
      pdfViewer.classList.add("is-fallback");
      pdfViewer.innerHTML = "";
      const frame = document.createElement("iframe");
      frame.className = "pdf-frame";
      frame.src = `${pdfSrc}#toolbar=0&navpanes=0&scrollbar=0&view=FitH`;
      frame.title = pdfTitle;
      pdfViewer.appendChild(frame);
    };

    (async () => {
      try {
        const pdfjsLib = await import("https://cdn.jsdelivr.net/npm/pdfjs-dist@4.8.69/build/pdf.min.mjs");
        pdfjsLib.GlobalWorkerOptions.workerSrc =
          "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.8.69/build/pdf.worker.min.mjs";

        const doc = await pdfjsLib.getDocument(pdfSrc).promise;
        const page1 = await doc.getPage(1);
        const vp1 = page1.getViewport({ scale: 1 });
        const defaultRatio = `${vp1.width} / ${vp1.height}`;

        const saved = readState();
        const isResuming = saved && saved.slug === bodyData.articleSlug;
        let zoom = isResuming && saved.pdfZoom ? Math.max(0.75, Math.min(2.5, saved.pdfZoom)) : 1;
        let activePage = isResuming && saved.pdfPage ? Math.max(1, Math.min(doc.numPages, saved.pdfPage)) : 1;

        pdfViewer.style.setProperty("--pdf-zoom", String(zoom));
        if (zoomResetBtn) zoomResetBtn.textContent = `${Math.round(zoom * 100)}%`;

        pdfViewer.innerHTML = "";
        const slots = [];
        for (let p = 1; p <= doc.numPages; p++) {
          const slot = document.createElement("div");
          slot.className = "pdf-page-slot";
          slot.dataset.page = String(p);
          slot.style.aspectRatio = defaultRatio;
          pdfViewer.appendChild(slot);
          slots.push(slot);
        }

        const updateMeta = (pageNum) => {
          if (metaEl) metaEl.textContent = `${baseMeta}, page ${pageNum} of ${doc.numPages}`;
        };
        updateMeta(activePage);

        // Populate ToC bottom sheet with PDF quick page jump controls
        if (tocBody) {
          tocBody.innerHTML = "";
          const form = document.createElement("form");
          form.className = "toc-pdf-form";
          const input = document.createElement("input");
          input.type = "number";
          input.min = "1";
          input.max = String(doc.numPages);
          input.value = String(activePage);
          input.className = "toc-pdf-input";
          input.setAttribute("aria-label", "Page number");
          const goBtn = document.createElement("button");
          goBtn.type = "submit";
          goBtn.className = "control-btn";
          goBtn.textContent = `Go (1 to ${doc.numPages})`;
          form.append(input, goBtn);
          form.addEventListener("submit", (e) => {
            e.preventDefault();
            const p = Math.max(1, Math.min(doc.numPages, Number(input.value) || 1));
            slots[p - 1].scrollIntoView({ behavior: "smooth", block: "start" });
            if (tocClose) tocClose.click();
          });
          tocBody.appendChild(form);

          const quickList = document.createElement("ul");
          quickList.className = "toc-list";
          const step = Math.max(1, Math.ceil(doc.numPages / 8));
          for (let p = 1; p <= doc.numPages; p += step) {
            const li = document.createElement("li");
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "toc-link";
            btn.style.width = "100%";
            btn.style.background = "transparent";
            btn.style.border = "0";
            btn.style.textAlign = "left";
            btn.textContent = `Page ${p}`;
            btn.addEventListener("click", () => {
              slots[p - 1].scrollIntoView({ behavior: "smooth", block: "start" });
              if (tocClose) tocClose.click();
            });
            li.appendChild(btn);
            quickList.appendChild(li);
          }
          tocBody.appendChild(quickList);
        }

        // LRU cache caps GPU canvas memory on mobile phones
        const MAX_CACHED_PAGES = 7;
        const evictDistantPages = (centerPage) => {
          const rendered = slots.filter((s) => s.dataset.rendered === "1");
          if (rendered.length <= MAX_CACHED_PAGES) return;
          rendered
            .sort((a, b) => Math.abs(Number(b.dataset.page) - centerPage) - Math.abs(Number(a.dataset.page) - centerPage))
            .slice(0, rendered.length - MAX_CACHED_PAGES)
            .forEach((slot) => {
              const oldCanvas = slot.querySelector("canvas");
              if (oldCanvas) {
                oldCanvas.width = 0;
                oldCanvas.height = 0;
                oldCanvas.remove();
              }
              slot.dataset.rendered = "0";
            });
        };

        const renderPage = async (slot, force = false) => {
          if (slot.dataset.rendering === "1") return;
          if (!force && slot.dataset.rendered === "1") return;
          slot.dataset.rendering = "1";
          try {
            const p = Number(slot.dataset.page);
            const page = p === 1 ? page1 : await doc.getPage(p);
            const vpBase = page.getViewport({ scale: 1 });
            slot.style.aspectRatio = `${vpBase.width} / ${vpBase.height}`;

            const width = Math.max(280, slot.clientWidth || (pdfViewer.clientWidth - 24) * zoom);
            const isMobile = window.innerWidth < 768;
            let dpr = Math.min(window.devicePixelRatio || 1, zoom > 1.25 ? 1.5 : 2);
            let scale = (width / vpBase.width) * dpr;
            const estW = vpBase.width * scale;
            const estH = vpBase.height * scale;
            const maxPixels = isMobile ? 3800000 : 8000000;
            if (estW * estH > maxPixels) {
              scale *= Math.sqrt(maxPixels / (estW * estH));
            }
            const vp = page.getViewport({ scale });

            const canvas = document.createElement("canvas");
            canvas.className = "pdf-page-canvas";
            canvas.width = Math.floor(vp.width);
            canvas.height = Math.floor(vp.height);

            const ctx = canvas.getContext("2d");
            await page.render({ canvasContext: ctx, viewport: vp }).promise;
            slot.innerHTML = "";
            slot.appendChild(canvas);
            slot.dataset.rendered = "1";
            evictDistantPages(activePage);
          } catch {
            // Keep slot intact on render cancellation/failure
          } finally {
            slot.dataset.rendering = "0";
          }
        };

        const applyZoom = (nextZoom) => {
          zoom = Math.max(0.75, Math.min(2.5, Math.round(nextZoom * 4) / 4));
          pdfViewer.style.setProperty("--pdf-zoom", String(zoom));
          if (zoomResetBtn) zoomResetBtn.textContent = `${Math.round(zoom * 100)}%`;
          writeState({ pdfZoom: zoom, pdfPage: activePage });
          for (let offset = -1; offset <= 2; offset++) {
            const idx = activePage - 1 + offset;
            if (slots[idx]) renderPage(slots[idx], true);
          }
        };

        if (zoomOutBtn) zoomOutBtn.addEventListener("click", () => applyZoom(zoom - 0.25));
        if (zoomInBtn) zoomInBtn.addEventListener("click", () => applyZoom(zoom + 0.25));
        if (zoomResetBtn) zoomResetBtn.addEventListener("click", () => applyZoom(1));

        let lastPdfTap = 0;
        pdfViewer.addEventListener("touchend", () => {
          const now = Date.now();
          if (now - lastPdfTap < 280) applyZoom(zoom > 1.1 ? 1 : 1.5);
          lastPdfTap = now;
        }, { passive: true });

        if ("IntersectionObserver" in window) {
          const observer = new IntersectionObserver(
            (entries) => {
              entries.forEach((entry) => {
                if (entry.isIntersecting) renderPage(entry.target);
              });
            },
            { root: pdfViewer, rootMargin: "350px 0px" }
          );
          slots.forEach((slot) => observer.observe(slot));
        } else {
          for (let i = 0; i < Math.min(3, slots.length); i++) await renderPage(slots[i]);
        }

        if (activePage > 1 && slots[activePage - 1]) {
          requestAnimationFrame(() => slots[activePage - 1].scrollIntoView({ behavior: "instant", block: "start" }));
        }

        let resizeTimer = null;
        window.addEventListener("resize", () => {
          clearTimeout(resizeTimer);
          resizeTimer = setTimeout(() => {
            if (slots[activePage - 1]) renderPage(slots[activePage - 1], true);
          }, 220);
        });

        let scrollTick = false;
        pdfViewer.addEventListener("scroll", () => {
          if (scrollTick) return;
          scrollTick = true;
          requestAnimationFrame(() => {
            scrollTick = false;
            const viewerTop = pdfViewer.getBoundingClientRect().top;
            let current = 1;
            for (const slot of slots) {
              const rect = slot.getBoundingClientRect();
              if (rect.top - viewerTop <= pdfViewer.clientHeight * 0.4) {
                current = Number(slot.dataset.page);
              } else {
                break;
              }
            }
            if (current !== activePage) {
              activePage = current;
              updateMeta(activePage);
              evictDistantPages(activePage);
              writeState({
                slug: bodyData.articleSlug,
                title: bodyData.articleTitle || pdfTitle,
                chapterNumeral: bodyData.chapterNumeral || "",
                chapterTitle: bodyData.chapterTitle || "",
                isPdf: true,
                pdfPage: activePage,
                pdfZoom: zoom,
              });
            }
          });
        }, { passive: true });
      } catch {
        mountIframeFallback();
      }
    })();
  }
});
"""


def render_homepage(chapters: List[ChapterSpec], built_by_chapter: Dict[int, List[BuiltArticle]]) -> str:
    md_total = sum(1 for arts in built_by_chapter.values() for a in arts if not a.is_pdf)
    pdf_total = sum(1 for arts in built_by_chapter.values() for a in arts if a.is_pdf)

    chapter_cards_html = []
    chev_down = '<svg class="chevron" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/></svg>'
    for ch in chapters:
        arts = built_by_chapter[ch.index]
        roman = ch.numeral.replace("Chapter ", "").strip()

        links_html = []
        for a in arts:
            badge_html = f'<span class="article-time">{html.escape(a.meta_label)}</span>' if a.meta_label else ""
            links_html.append(
                f'<li class="article-link-item">'
                f'<a class="article-link" href="articles/{html.escape(a.slug)}">'
                f'<span class="article-link-main">'
                f'<span class="article-idx">{a.article_num:02d}</span>'
                f'<span class="article-name">{html.escape(a.title)}</span>'
                f'</span>'
                f'{badge_html}'
                f'</a></li>'
            )

        is_pdf_chapter = bool(arts and arts[0].is_pdf)
        unit_word = "papers" if is_pdf_chapter else "articles"
        panel_label = "Research papers" if is_pdf_chapter else "Articles"
        search_blob = f"{ch.numeral} {roman} {ch.title} {ch.subtitle}"
        chapter_cards_html.append(
            f'<article class="chapter-card" id="chapter-{ch.index}" data-chapter-index="{ch.index}" data-chapter-text="{html.escape(search_blob)}">\n'
            f'  <div class="chapter-head">\n'
            f'    <div class="chapter-head-top">\n'
            f'      <span class="chapter-numeral">{html.escape(roman)}</span>\n'
            f'      <div class="chapter-right">\n'
            f'        <span class="chapter-count">{len(arts)} {unit_word}</span>\n'
            f'        <button type="button" class="chapter-trigger" aria-expanded="false" aria-controls="chapter-panel-{ch.index}" aria-label="Toggle {html.escape(ch.numeral)} articles">\n'
            f'          {chev_down}\n'
            f'        </button>\n'
            f'      </div>\n'
            f'    </div>\n'
            f'    <div class="chapter-body-copy">\n'
            f'      <h3 class="chapter-title">{html.escape(ch.title)}</h3>\n'
            f'      <p class="chapter-desc">{html.escape(ch.subtitle)}</p>\n'
            f'    </div>\n'
            f'  </div>\n'
            f'  <div id="chapter-panel-{ch.index}" class="chapter-panel" hidden>\n'
            f'    <span class="panel-kicker">{panel_label}</span>\n'
            f'    <ul class="article-list">\n'
            f'      {"".join(links_html)}\n'
            f'    </ul>\n'
            f'  </div>\n'
            f'</article>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="description" content="Curated technical documentation covering systems programming, operating systems, networking, security, databases, system design, and AI engineering.">
  <title>Engineering Knowledge Base</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='3' fill='%23121415'/%3E%3Crect x='4' y='4' width='8' height='8' rx='1' fill='%23E2E2E3'/%3E%3C/svg%3E">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=Tinos:wght@400;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/style.css">
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand-mark" href="index.html">
        <span class="brand-swatch" aria-hidden="true"></span>
        <span>Engineering Knowledge Base</span>
      </a>
      <div class="topbar-tools">
        <div class="search-wrap">
          <svg class="search-icon" width="15" height="15" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
            <path fill-rule="evenodd" d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z" clip-rule="evenodd"/>
          </svg>
          <input id="home-search" class="search-input" type="search" placeholder="Filter chapters or articles" aria-label="Filter chapters or articles">
          <kbd class="kbd-hint" aria-hidden="true">/</kbd>
        </div>
      </div>
    </div>
  </header>

  <main id="top" class="home-shell">
    <section class="home-header" aria-label="Introduction">
      <h1>Engineering Knowledge Base</h1>
      <p class="home-subtitle">
        A curated technical reference covering systems programming, operating systems, networking, security, database internals, distributed system design, and AI engineering.
      </p>
    </section>

    <section id="resume-box" class="resume-box" aria-label="Resume reading" hidden>
      <div class="resume-info">
        <span id="resume-kicker" class="resume-kicker">Resume reading</span>
        <span id="resume-title" class="resume-title"></span>
      </div>
      <a id="resume-link" class="resume-btn" href="index.html">Continue</a>
    </section>
    <script>
      try {{
        var s = JSON.parse(localStorage.getItem("ekb_study_v1") || "null");
        if (s && s.slug && s.title) {{
          var box = document.getElementById("resume-box");
          var kicker = document.getElementById("resume-kicker");
          var titleEl = document.getElementById("resume-title");
          var linkEl = document.getElementById("resume-link");
          if (box && kicker && titleEl && linkEl) {{
            var where = s.isPdf && s.pdfPage ? ("page " + s.pdfPage) : (s.scrollPct ? (s.scrollPct + "% read") : "");
            kicker.textContent = where ? ("Resume reading, " + where) : "Resume reading";
            titleEl.textContent = (s.chapterNumeral ? (s.chapterNumeral + ": ") : "") + s.title;
            linkEl.href = "articles/" + s.slug;
            box.hidden = false;
          }}
        }}
      }} catch (_) {{}}
    </script>

    <section aria-label="Chapters directory">
      <div class="home-toolbar">
        <div class="home-title-group">
          <h2 class="curriculum-heading">Curriculum Index</h2>
          <span id="visible-count" class="home-summary">{len(chapters)} chapters, {md_total} articles, {pdf_total} papers</span>
        </div>
        <button id="toggle-all-chapters" class="control-btn" type="button" aria-expanded="false">
          <svg width="15" height="15" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M10 3a.75.75 0 01.55.24l3.25 3.5a.75.75 0 11-1.1 1.02L10 4.852 7.3 7.76a.75.75 0 01-1.1-1.02l3.25-3.5A.75.75 0 0110 3zm-3.76 9.2a.75.75 0 011.06.04l2.7 2.908 2.7-2.908a.75.75 0 111.1 1.02l-3.25 3.5a.75.75 0 01-1.1 0l-3.25-3.5a.75.75 0 01.04-1.06z" clip-rule="evenodd"/></svg>
          <span id="expand-all-label">Expand all</span>
        </button>
      </div>

      <div class="chapters-list" aria-label="Chapters">
        {"".join(chapter_cards_html)}
      </div>

      <div id="home-empty" class="empty-state">No chapters or articles match your filter.</div>
    </section>
  </main>

  <footer class="site-footer" aria-labelledby="disclaimer-heading">
    <div class="footer-inner">
      <div class="footer-left">
        <h2 id="disclaimer-heading">About these study materials</h2>
        <p>This site is a personal engineering notebook kept for educational study and fair use. It pulls from four sources:</p>
        <ul class="footer-sources">
          <li>My own personal study notes</li>
          <li>Publicly available research papers, with some hosted locally as PDFs</li>
          <li>Study guides and notes shared by friends and peers</li>
          <li>Excerpts from textbooks and online technical articles</li>
        </ul>
      </div>
      <div class="disclaimer-card">
        <p>
          All copyright and intellectual property rights belong to the original authors and publishers. If you are an author or rights holder and want your work removed, contact me at
          <a href="mailto:i.ombharati@gmail.com">i.ombharati@gmail.com</a> and I will take it down right away.
        </p>
      </div>
    </div>
  </footer>
  <script src="assets/app.js"></script>
</body>
</html>
"""


def render_article_page(
    article: BuiltArticle,
    chapters: List[ChapterSpec],
    built_by_chapter: Dict[int, List[BuiltArticle]],
    prev_art: Optional[BuiltArticle],
    next_art: Optional[BuiltArticle],
) -> str:
    sidebar_groups = []
    for ch in chapters:
        arts = built_by_chapter[ch.index]
        is_current = ch.index == article.chapter_index
        open_cls = " is-open is-current" if is_current else ""
        expanded = "true" if is_current else "false"
        hidden_attr = "" if is_current else " hidden"

        items_html = []
        for a in arts:
            active_cls = " is-active" if a.slug == article.slug else ""
            aria_curr = ' aria-current="page"' if a.slug == article.slug else ""
            items_html.append(
                f'<li class="side-article-item">'
                f'<a class="side-article-link{active_cls}" href="{html.escape(a.slug)}"{aria_curr}>'
                f'{a.article_num:02d}. {html.escape(a.title)}'
                f'</a></li>'
            )

        sidebar_groups.append(
            f'<div class="side-chapter{open_cls}">\n'
            f'  <button type="button" class="side-chapter-btn" aria-expanded="{expanded}">\n'
            f'    <span>{html.escape(ch.numeral)}: {html.escape(ch.title)}</span>\n'
            f'    <svg class="side-chevron" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/></svg>\n'
            f'  </button>\n'
            f'  <ul class="side-articles"{hidden_attr}>\n'
            f'    {"".join(items_html)}\n'
            f'  </ul>\n'
            f'</div>'
        )

    chev_left = '<svg width="14" height="14" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M12.79 5.23a.75.75 0 01-.02 1.06L8.832 10l3.938 3.71a.75.75 0 11-1.04 1.08l-4.5-4.25a.75.75 0 010-1.08l4.5-4.25a.75.75 0 011.06.02z" clip-rule="evenodd"/></svg>'
    chev_right = '<svg width="14" height="14" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M7.21 14.77a.75.75 0 01.02-1.06L11.168 10 7.23 6.29a.75.75 0 111.04-1.08l4.5 4.25a.75.75 0 010 1.08l-4.5 4.25a.75.75 0 01-1.06-.02z" clip-rule="evenodd"/></svg>'

    if prev_art:
        prev_html = (
            f'<a class="pager-card prev" href="{html.escape(prev_art.slug)}">\n'
            f'  <span class="pager-label">{chev_left}<span>Previous article</span></span>\n'
            f'  <span class="pager-title">{html.escape(prev_art.title)}</span>\n'
            f'  <span class="pager-sub">{html.escape(prev_art.chapter_numeral)}: {html.escape(prev_art.chapter_title)}</span>\n'
            f'</a>'
        )
    else:
        prev_html = '<div class="pager-card is-empty" aria-hidden="true"></div>'

    if next_art:
        next_html = (
            f'<a class="pager-card next" href="{html.escape(next_art.slug)}">\n'
            f'  <span class="pager-label"><span>Next article</span>{chev_right}</span>\n'
            f'  <span class="pager-title">{html.escape(next_art.title)}</span>\n'
            f'  <span class="pager-sub">{html.escape(next_art.chapter_numeral)}: {html.escape(next_art.chapter_title)}</span>\n'
            f'</a>'
        )
    else:
        next_html = '<div class="pager-card is-empty" aria-hidden="true"></div>'

    has_mermaid = 'class="mermaid"' in article.html_body
    has_math = 'class="arithmatex"' in article.html_body

    extra_head = ""
    extra_scripts = ""
    if has_math:
        extra_head += '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">\n'
        extra_scripts += """
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body, {delimiters: [{left: '\\\\(', right: '\\\\)', display: false}, {left: '\\\\[', right: '\\\\]', display: true}]});"></script>"""
    if has_mermaid:
        extra_scripts += """
  <script type="module">
    try {
      const { default: mermaid } = await import('https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs');
      mermaid.initialize({
        startOnLoad: false,
        theme: 'base',
        themeVariables: {
          darkMode: true,
          background: '#0d0d0d',
          primaryColor: '#1a1a1a',
          primaryTextColor: '#f4f4f4',
          primaryBorderColor: '#454545',
          lineColor: '#a1a1aa',
          secondaryColor: '#161616',
          tertiaryColor: '#121212',
          fontFamily: 'Inter, sans-serif',
          fontSize: '14px'
        }
      });
      await mermaid.run({ querySelector: '.mermaid' });
      if (window.ekbEnhanceDiagrams) window.ekbEnhanceDiagrams();
    } catch (_) {}
  </script>"""

    dock_prev = (
        f'<a class="dock-btn" href="{html.escape(prev_art.slug)}" aria-label="Previous article">'
        f'{chev_left}<span>Prev</span></a>'
        if prev_art
        else '<button type="button" class="dock-btn is-disabled" disabled aria-label="No previous article"><span>Prev</span></button>'
    )
    dock_next = (
        f'<a class="dock-btn" href="{html.escape(next_art.slug)}" aria-label="Next article">'
        f'{chev_right}<span>Next</span></a>'
        if next_art
        else '<button type="button" class="dock-btn is-disabled" disabled aria-label="No next article"><span>Next</span></button>'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="description" content="{html.escape(article.title)} | {html.escape(article.chapter_numeral)}: {html.escape(article.chapter_title)}">
  <title>{html.escape(article.title)} | Engineering Knowledge Base</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='3' fill='%23121415'/%3E%3Crect x='4' y='4' width='8' height='8' rx='1' fill='%23E2E2E3'/%3E%3C/svg%3E">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=Tinos:wght@400;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="../assets/style.css">
  {extra_head}
</head>
<body data-article-slug="{html.escape(article.slug)}" data-article-title="{html.escape(article.title)}" data-chapter-numeral="{html.escape(article.chapter_numeral)}" data-chapter-title="{html.escape(article.chapter_title)}">
  <div class="mobile-topbar">
    <a class="home-link" href="../index.html">{chev_left}<span>All chapters</span></a>
    <span class="chapter-count">{html.escape(article.chapter_numeral)}</span>
  </div>
  <div id="sidebar-backdrop" class="sidebar-backdrop"></div>
  <div id="toc-backdrop" class="toc-sheet-backdrop"></div>

  <div class="docs-layout">
    <aside id="docs-sidebar" class="sidebar" aria-label="Documentation navigation">
      <div class="sidebar-header">
        <div class="sidebar-top-row">
          <a class="home-link" href="../index.html" style="margin:0;">{chev_left}<span>All chapters</span></a>
          <button id="sidebar-close" class="sidebar-close" type="button" aria-label="Close chapters drawer">Close</button>
        </div>
        <div class="sidebar-brand">Engineering Knowledge Base</div>
        <input id="sidebar-filter" class="sidebar-filter" type="search" placeholder="Filter articles" aria-label="Filter sidebar articles">
      </div>
      <nav class="sidebar-nav" aria-label="Chapters">
        {"".join(sidebar_groups)}
      </nav>
    </aside>

    <main class="article-main">
      <div class="article-container">
        <div class="article-meta-bar">
          <div class="breadcrumb">
            <a href="../index.html">Home</a>
            <span class="breadcrumb-sep">/</span>
            <a href="../index.html#chapter-{article.chapter_index}">{html.escape(article.chapter_numeral)}: {html.escape(article.chapter_title)}</a>
          </div>
        </div>

        <article class="prose">
          {article.html_body}
        </article>

        <nav class="pager" aria-label="Article navigation">
          {prev_html}
          {next_html}
        </nav>
      </div>
    </main>
  </div>

  <section id="toc-sheet" class="toc-sheet" role="dialog" aria-modal="true" aria-labelledby="toc-sheet-title" hidden>
    <div class="toc-sheet-head">
      <h2 id="toc-sheet-title" class="toc-sheet-title">Contents</h2>
      <button id="toc-sheet-close" class="toc-sheet-close" type="button" aria-label="Close contents">Close</button>
    </div>
    <div id="toc-sheet-body" class="toc-sheet-body"></div>
  </section>

  <nav class="mobile-dock" aria-label="Mobile navigation">
    {dock_prev}
    <button id="mobile-menu-toggle" class="dock-btn" type="button" aria-controls="docs-sidebar" aria-expanded="false"><span>Chapters</span></button>
    <button id="mobile-toc-toggle" class="dock-btn" type="button" aria-controls="toc-sheet" aria-expanded="false"><span>Contents</span></button>
    {dock_next}
  </nav>

  <script src="../assets/app.js"></script>{extra_scripts}
</body>
</html>
"""


def main():
    if os.path.exists(CONTENT_ROOT):
        shutil.rmtree(CONTENT_ROOT)
    if os.path.exists(SITE_ROOT):
        shutil.rmtree(SITE_ROOT)

    os.makedirs(CONTENT_ROOT, exist_ok=True)
    os.makedirs(SITE_ARTICLES, exist_ok=True)
    os.makedirs(SITE_ASSETS, exist_ok=True)
    os.makedirs(SITE_PAPERS, exist_ok=True)
    os.makedirs(CONTENT_ASSETS, exist_ok=True)

    chapters = build_curriculum()
    lookup = build_wikilink_lookup(chapters)

    built_by_chapter: Dict[int, List[BuiltArticle]] = {}
    all_built: List[BuiltArticle] = []

    for ch in chapters:
        ch_dir = os.path.join(CONTENT_ROOT, ch.folder)
        os.makedirs(ch_dir, exist_ok=True)
        built_by_chapter[ch.index] = []

        for art_idx, spec in enumerate(ch.articles, 1):
            src_abs = os.path.join(SOURCE_ROOT, spec.source_rel)
            if not os.path.exists(src_abs):
                raise FileNotFoundError(f"Missing source file: {src_abs}")

            if spec.is_pdf:
                dest_content_pdf = os.path.join(ch_dir, spec.dest_filename)
                dest_site_pdf = os.path.join(SITE_PAPERS, spec.dest_filename)
                shutil.copy2(src_abs, dest_content_pdf)
                shutil.copy2(src_abs, dest_site_pdf)

                size_bytes = os.path.getsize(src_abs)
                if size_bytes >= 1024 * 1024:
                    size_label = f"{size_bytes / (1024 * 1024):.1f}\u00a0mb"
                else:
                    size_label = f"{max(1, round(size_bytes / 1024))}\u00a0kb"

                title = spec.title_override or os.path.splitext(spec.dest_filename)[0]
                stem_slug = slugify(os.path.splitext(spec.dest_filename)[0])
                slug = f"ch{ch.index:02d}-{stem_slug}.html"
                pdf_href = f"../papers/{urllib.parse.quote(spec.dest_filename)}"

                html_body = (
                    f'<h1>{html.escape(title)}</h1>\n'
                    f'<div class="pdf-toolbar">\n'
                    f'  <span id="pdf-meta" class="pdf-meta">Research paper, pdf, {html.escape(size_label)}</span>\n'
                    f'  <div class="pdf-actions">\n'
                    f'    <div class="pdf-zoom-group" role="group" aria-label="Zoom controls">\n'
                    f'      <button id="pdf-zoom-out" class="pdf-btn" type="button" aria-label="Zoom out">-</button>\n'
                    f'      <button id="pdf-zoom-reset" class="pdf-btn" type="button" aria-label="Reset zoom">100%</button>\n'
                    f'      <button id="pdf-zoom-in" class="pdf-btn" type="button" aria-label="Zoom in">+</button>\n'
                    f'    </div>\n'
                    f'    <a class="pdf-btn" href="{pdf_href}" target="_blank" rel="noopener">Open PDF</a>\n'
                    f'    <a class="pdf-btn" href="{pdf_href}" download="{html.escape(spec.dest_filename)}">Download PDF</a>\n'
                    f'  </div>\n'
                    f'</div>\n'
                    f'<div id="pdf-viewer" class="pdf-viewer" data-pdf-src="{pdf_href}" data-pdf-title="{html.escape(title)}" tabindex="0" aria-label="PDF document reader">\n'
                    f'  <div class="pdf-status">Loading paper...</div>\n'
                    f'</div>'
                )

                built = BuiltArticle(
                    chapter_index=ch.index,
                    chapter_numeral=ch.numeral,
                    chapter_title=ch.title,
                    article_num=art_idx,
                    slug=slug,
                    title=title,
                    word_count=0,
                    read_minutes=1,
                    html_body=html_body,
                    content_rel_path=f"{ch.folder}/{spec.dest_filename}",
                    source_rel_path=spec.source_rel,
                    is_pdf=True,
                    meta_label=f"{size_label} pdf",
                )
            else:
                with open(src_abs, "r", encoding="utf-8", errors="replace") as f:
                    raw = f.read()

                content_md, site_md = clean_markdown(raw, spec, ch, lookup)
                title = extract_title(site_md, spec)

                dest_abs = os.path.join(ch_dir, spec.dest_filename)
                with open(dest_abs, "w", encoding="utf-8") as f:
                    f.write(content_md)

                md_renderer = make_markdown_renderer()
                html_body = md_renderer.convert(site_md)

                # Add native lazy decoding & explicit width/height attributes for zero CLS
                def _enrich_img(m):
                    attrs = m.group(1)
                    src_m = re.search(r'src="([^"]+)"', attrs)
                    if src_m:
                        src_val = urllib.parse.unquote(src_m.group(1))
                        if src_val.startswith("../assets/"):
                            abs_img = os.path.normpath(os.path.join(SITE_ROOT, src_val[3:]))
                            if os.path.exists(abs_img) and "height=" not in attrs:
                                try:
                                    from PIL import Image
                                    with Image.open(abs_img) as im:
                                        iw, ih = im.size
                                    w_m = re.search(r'width="(\d+)"', attrs)
                                    if w_m:
                                        w_val = int(w_m.group(1))
                                        h_val = max(1, round(ih * (w_val / max(1, iw))))
                                        attrs += f' height="{h_val}"'
                                    else:
                                        attrs += f' width="{iw}" height="{ih}"'
                                except Exception:
                                    pass
                    if "loading=" not in attrs:
                        attrs += ' loading="lazy"'
                    if "decoding=" not in attrs:
                        attrs += ' decoding="async"'
                    return f"<img{attrs}>"

                html_body = re.sub(r"<img\b([^>]*)>", _enrich_img, html_body)
                html_body = re.sub(
                    r"<table\b[^>]*>.*?</table>",
                    lambda m: f'<div class="table-wrap">{m.group(0)}</div>',
                    html_body,
                    flags=re.S,
                )

                slug = f"ch{ch.index:02d}-{os.path.splitext(spec.dest_filename)[0]}.html"

                built = BuiltArticle(
                    chapter_index=ch.index,
                    chapter_numeral=ch.numeral,
                    chapter_title=ch.title,
                    article_num=art_idx,
                    slug=slug,
                    title=title,
                    word_count=0,
                    read_minutes=0,
                    html_body=html_body,
                    content_rel_path=f"{ch.folder}/{spec.dest_filename}",
                    source_rel_path=spec.source_rel,
                    is_pdf=False,
                    meta_label="",
                )
            built_by_chapter[ch.index].append(built)
            all_built.append(built)

    # Write static CSS (tokens, base, style) & JS
    with open(os.path.join(SITE_ASSETS, "tokens.css"), "w", encoding="utf-8") as f:
        f.write(generate_tokens_css())
    with open(os.path.join(SITE_ASSETS, "base.css"), "w", encoding="utf-8") as f:
        f.write(generate_base_css())
    with open(os.path.join(SITE_ASSETS, "style.css"), "w", encoding="utf-8") as f:
        f.write(generate_css())
    with open(os.path.join(SITE_ASSETS, "app.js"), "w", encoding="utf-8") as f:
        f.write(generate_js())

    # Write Homepage
    with open(os.path.join(SITE_ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_homepage(chapters, built_by_chapter))

    # Write Article pages with Prev / Next links
    for i, art in enumerate(all_built):
        prev_art = all_built[i - 1] if i > 0 else None
        next_art = all_built[i + 1] if i + 1 < len(all_built) else None
        page_html = render_article_page(art, chapters, built_by_chapter, prev_art, next_art)
        with open(os.path.join(SITE_ARTICLES, art.slug), "w", encoding="utf-8") as f:
            f.write(page_html)

    print(f"Built {len(chapters)} chapters and {len(all_built)} articles into {SITE_ROOT}")


if __name__ == "__main__":
    main()
