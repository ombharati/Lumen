// Engineering Knowledge Base — Accordion, Sidebar, Search & Copy Interactions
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
    const m = window.location.hash.match(/^#chapter-(\d+)$/);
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
