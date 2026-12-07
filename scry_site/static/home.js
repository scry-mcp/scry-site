/* The gateway's own behaviour: the demos' carousel, the knowledge base's switch and a door's
   install. The page reads without it; this adds the moving picture's control and the tabs. */

/* A door's Install opens the install with that server chosen, so the commands below match it. */
for (const a of document.querySelectorAll(".door a[data-srv]")) a.addEventListener("click", () => {
  const r = document.getElementById(a.dataset.srv);
  if (r) r.checked = true;
});

/* The hero's carousel: each slide stays its clip's own length and a crossfade joins it to the
   next. A pointer, the focus or a reduced-motion setting holds it, and a reader who picks a demo
   keeps it. */
(() => {
  const root = document.querySelector("[data-carousel]");
  if (!root) return;
  const slides = [...root.querySelectorAll("[data-slide]")];
  const picks = [...root.querySelectorAll("[data-pick]")];
  const prev = root.querySelector("[data-carousel-prev]");
  const next = root.querySelector("[data-carousel-next]");
  const strip = root.querySelector(".carousel-picker");
  const sound = root.querySelector("[data-carousel-sound]");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const saveData = !!(navigator.connection && navigator.connection.saveData);
  let at = 0, chosen = false, hovered = false, focused = false, visible = true;
  let elapsed = 0, last = 0;
  /* The reader's choice for the sound, not the clip's: once turned on it follows every clip that
     plays, and only the reader turns it off. The page still opens muted, which is what lets the
     clips start by themselves. */
  let soundOn = false;

  /* A slide lasts its clip and nothing after it: the video's own duration once its metadata is
     known, else the animated WebP's total of frames, which the builder writes on the slide. */
  function total() {
    const video = videoIn(slides[at]);
    const own = video && Number.isFinite(video.duration) ? video.duration * 1000 : 0;
    return own || Number(slides[at].dataset.clipms) || 0;
  }
  const halted = () => chosen || hovered || focused || reduce.matches || !visible;
  const videoIn = slide => slide.querySelector(".crt video");
  const activeVideo = () => videoIn(slides[at]);
  /* Reduced motion and Save-Data both take the still: no clip is fetched and nothing plays by
     itself, so the sound control has nothing to open. */
  const stillOnly = () => reduce.matches || saveData;

  /* An animated picture runs from the moment it is in the document, so a clip loaded out of
     sight is already mid-loop when its slide is shown. Each activation builds a fresh <img>
     from the still one's attributes: the new element starts the animation again at its first
     frame, the bytes come from the cache, and the old pixels stay on screen until the new
     image has loaded, so nothing is painted blank. A slide that leaves returns to its still,
     so no clip advances where nobody watches it. */
  const stillOf = slide => {
    const source = slide.querySelector(".crt picture > source");
    return source ? source.getAttribute("srcset").trim().split(/\s+/)[0] : "";
  };
  const clipOf = slide => {
    const el = slide.querySelector(".crt video, .crt img");
    return el ? el.getAttribute("data-src") : "";
  };

  /* A slide that leaves stops: its video drops its source back to the poster, and its animated
     WebP returns to the still, so nothing runs on where nobody watches it. */
  function toStill(slide) {
    const video = videoIn(slide);
    if (video) {
      video.pause();
      video.muted = true;
      if (video.hasAttribute("src")) {
        video.removeAttribute("src");
        video.load();
      }
      return;
    }
    const img = slide.querySelector(".crt img");
    const still = stillOf(slide);
    if (img && still && img.getAttribute("src") !== still) img.src = still;
  }

  /* The clip plays with the sound the reader chose: a slide that arrives while the sound is on
     starts unmuted. A browser that will not start a new clip with sound plays it muted and the
     control says that clip is silent, so the reader can turn it on again; nothing is changed
     behind the control's back. */
  function playWithChoice(video) {
    video.muted = !soundOn;
    const started = video.play();
    if (started && started.catch) started.catch(() => {
      if (!video.muted) {
        video.muted = true;
        const again = video.play();
        if (again && again.catch) again.catch(() => {});
        paintSound();
      }
    });
  }

  function startClip(slide) {
    const video = videoIn(slide);
    if (video) {
      if (stillOnly()) { toStill(slide); return; }
      const url = video.getAttribute("data-src");
      if (video.getAttribute("src") !== url) video.src = url;
      playWithChoice(video);
      return;
    }
    if (stillOnly()) { toStill(slide); return; }
    const old = slide.querySelector(".crt img");
    const url = old && old.getAttribute("data-src");
    if (!url) return;
    const fresh = document.createElement("img");
    for (const attr of old.attributes) {
      if (attr.name !== "src") fresh.setAttribute(attr.name, attr.value);
    }
    const swap = () => { if (old.parentNode) old.replaceWith(fresh); };
    fresh.addEventListener("load", swap, { once: true });
    fresh.addEventListener("error", swap, { once: true });
    fresh.src = url;
  }

  /* The sound control on the picture: one switch for every demo. An icon that carries the
     reader's choice through aria-pressed and names the action it offers, with no word of its
     own on the page. A slide with no video leaves it enabled, so the choice can be made there
     and is heard on the next clip with sound; it is off only while a still is due. */
  function paintSound() {
    const video = activeVideo();
    const usable = !stillOnly();
    if (video && !usable) video.muted = true;
    const on = usable && (video ? !video.muted : soundOn);
    sound.disabled = !usable;
    sound.setAttribute("aria-pressed", on ? "true" : "false");
    const label = usable
      ? (on ? "Turn the sound off" : "Turn the sound on")
      : (video ? "This clip is a still" : "This clip has no sound");
    sound.setAttribute("aria-label", label);
    sound.title = label;
  }

  /* The next slide's bytes are fetched ahead and never rendered: a prefetch starts no
     animation, and the slides that are not shown keep their still. */
  const fetched = new Set();
  function preload(j) {
    if (stillOnly()) return;
    const url = clipOf(slides[j]);
    if (!url || fetched.has(url)) return;
    fetched.add(url);
    const link = document.createElement("link");
    link.rel = "prefetch";
    link.href = url;
    document.head.append(link);
  }

  function show(j) {
    const was = at;
    at = (j + slides.length) % slides.length;
    slides.forEach((s, k) => {
      s.classList.toggle("is-active", k === at);
      s.setAttribute("aria-hidden", k === at ? "false" : "true");
    });
    picks.forEach((b, k) => {
      b.setAttribute("aria-current", k === at ? "true" : "false");
      b.setAttribute("aria-pressed", k === at ? "true" : "false");
    });
    reveal(picks[at]);
    const leaving = videoIn(slides[was]);
    if (leaving) leaving.muted = true;
    startClip(slides[at]);
    paintSound();
    preload((at + 1) % slides.length);
    if (was !== at) {
      /* The slide on its way out keeps its picture through the crossfade, then rests on its
         still; one that has come back by then keeps its clip. */
      setTimeout(() => {
        if (!slides[was].classList.contains("is-active")) toStill(slides[was]);
      }, 600);
    }
    elapsed = 0;
    last = performance.now();
  }

  /* The strip scrolls by itself to the active tab; the page never moves for it. */
  function reveal(tab) {
    const left = tab.parentElement.offsetLeft - (strip.clientWidth - tab.offsetWidth) / 2;
    strip.scrollTo({ left, behavior: reduce.matches ? "auto" : "smooth" });
  }

  function tick(t) {
    if (halted()) last = t;
    else {
      if (!last) last = t;
      elapsed += t - last;
      last = t;
      if (elapsed >= total()) show(at + 1);
    }
    requestAnimationFrame(tick);
  }

  let reduced = reduce.matches;
  function reduceChanged() {
    const on = reduce.matches;
    if (on) toStill(slides[at]);
    else if (reduced) startClip(slides[at]);
    reduced = on;
    paintSound();
    elapsed = 0;
  }

  const pick = k => { chosen = true; show(k); };
  prev.addEventListener("click", () => pick(at - 1));
  next.addEventListener("click", () => pick(at + 1));
  picks.forEach((b, k) => b.addEventListener("click", () => pick(k)));
  sound.addEventListener("click", () => {
    if (sound.disabled) return;
    const video = activeVideo();
    soundOn = video ? video.muted : !soundOn;
    if (video) playWithChoice(video);
    paintSound();
  });
  root.addEventListener("mouseenter", () => { hovered = true; });
  root.addEventListener("mouseleave", () => { hovered = false; });
  root.addEventListener("focusin", e => {
    if (e.target instanceof Element && e.target.matches(":focus-visible")) focused = true;
  });
  root.addEventListener("focusout", () => { focused = false; });
  root.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowRight") { e.preventDefault(); pick(at + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); pick(at - 1); }
  });
  /* A reader who has scrolled past the hero is not watching it change, and a slide that changes
     under them moves the page they are reading: the clock stops while no part of the carousel is
     in the viewport and resumes where it stopped when the reader comes back. */
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(entries => {
      visible = entries[entries.length - 1].isIntersecting;
    }, { threshold: 0 }).observe(root);
  }
  reduce.addEventListener("change", reduceChanged);
  reduceChanged();
  show(0);
  requestAnimationFrame(tick);
})();

/* The demos' shelves: arrows beside each server's tag, there only when its row holds more than
   fits. Without the script the row scrolls with its own bar. */
for (const column of document.querySelectorAll(".demo-servers > div")) {
  const list = column.querySelector(".shots"), title = column.querySelector("h3");
  const head = document.createElement("div"), nav = document.createElement("div");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  head.className = "shelf-head";
  nav.className = "shelf-nav";
  title.replaceWith(head);
  head.append(title, nav);
  column.classList.add("shelf");
  const arrows = [["\u25C0\uFE0E", "Earlier demos", -1], ["\u25B6\uFE0E", "Later demos", 1]]
    .map(([mark, label, way]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "c-btn";
      b.textContent = mark;
      b.setAttribute("aria-label", label);
      b.addEventListener("click", () => list.scrollBy(
        { left: way * list.clientWidth * 0.8, behavior: calm.matches ? "auto" : "smooth" }));
      nav.append(b);
      return b;
    });
  const paint = () => {
    nav.hidden = list.scrollWidth <= list.clientWidth + 1;
    arrows[0].disabled = list.scrollLeft <= 1;
    arrows[1].disabled = list.scrollLeft + list.clientWidth >= list.scrollWidth - 1;
  };
  list.addEventListener("scroll", paint, { passive: true });
  if ("ResizeObserver" in window) new ResizeObserver(paint).observe(list);
  paint();
}

/* The knowledge base's switch: one server's entry at a time, arrows between the tabs. */
(() => {
  const list = document.querySelector('[role="tablist"]');
  if (!list) return;
  const tabs = [...list.querySelectorAll('[role="tab"]')];
  const panels = tabs.map(t => document.getElementById(t.getAttribute("aria-controls")));
  function select(k, move) {
    tabs.forEach((t, j) => {
      const on = j === k;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      panels[j].hidden = !on;
    });
    if (move) tabs[k].focus();
  }
  tabs.forEach((t, k) => {
    t.addEventListener("click", () => select(k, false));
    t.addEventListener("keydown", e => {
      if (e.key === "ArrowRight" || e.key === "ArrowDown") {
        e.preventDefault(); select((k + 1) % tabs.length, true);
      } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
        e.preventDefault(); select((k - 1 + tabs.length) % tabs.length, true);
      } else if (e.key === "Home") {
        e.preventDefault(); select(0, true);
      } else if (e.key === "End") {
        e.preventDefault(); select(tabs.length - 1, true);
      }
    });
  });
})();
