/* The gateway's own behaviour: the demos' carousel, the knowledge base's switch and a door's
   install. The page reads without it; this adds the moving picture's control and the tabs. */

/* A door's Install opens the install with that server chosen, so the commands below match it. */
for (const a of document.querySelectorAll(".door a[data-srv]")) a.addEventListener("click", () => {
  const r = document.getElementById(a.dataset.srv);
  if (r) r.checked = true;
});

/* The hero's carousel: each slide stays its clip's own length, a crossfade joins it to the
   next, and a pointer, the focus or a reduced-motion setting stops it. The bar says the active
   clip's time, and a stop is named, so a bar that holds still reads as a pause and never as a
   fault. */
(() => {
  const root = document.querySelector("[data-carousel]");
  if (!root) return;
  const slides = [...root.querySelectorAll("[data-slide]")];
  const picks = [...root.querySelectorAll("[data-pick]")];
  const prev = root.querySelector("[data-carousel-prev]");
  const next = root.querySelector("[data-carousel-next]");
  const play = root.querySelector("[data-carousel-play]");
  const playLabel = root.querySelector("[data-carousel-play-label]");
  const progress = root.querySelector("[data-carousel-progress]");
  const fill = progress.querySelector("span");
  const count = root.querySelector("[data-carousel-count]");
  const time = root.querySelector("[data-carousel-time]");
  const stage = root.querySelector(".carousel-stage");
  const sound = root.querySelector("[data-carousel-sound]");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const saveData = !!(navigator.connection && navigator.connection.saveData);
  let at = 0, paused = false, hovered = false, focused = false, visible = true;
  let elapsed = 0, last = 0, shown = "";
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
  const halted = () => paused || hovered || focused || reduce.matches || !visible;
  const videoIn = slide => slide.querySelector(".crt video");
  const activeVideo = () => videoIn(slides[at]);
  /* Reduced motion and Save-Data both take the still: no clip is fetched and nothing plays by
     itself, so the sound control has nothing to open. */
  const stillOnly = () => reduce.matches || saveData;

  /* The bar, the seconds it stands for, and the stop said out loud, all from the same elapsed
     time, so the label can never count a number the bar is not showing. */
  function paint() {
    const max = total();
    const p = Math.min(100, 100 * elapsed / max);
    progress.setAttribute("aria-valuenow", String(Math.round(p)));
    fill.style.width = p + "%";
    root.classList.toggle("is-paused", halted());
    let said = "";
    if (!reduce.matches) {
      const s = Math.max(0, Math.ceil((max - elapsed) / 1000));
      said = halted() ? "Paused, " + s + " s left" : "Next demo in " + s + " s";
    }
    if (said !== shown) {
      shown = said;
      time.textContent = said;
      progress.setAttribute("aria-valuetext", said || "Auto-advance off");
    }
  }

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

  /* The sound control on the picture: an icon that carries the clip's state through
     aria-pressed and names the action it offers, with no word of its own on the page. It has
     nothing to open on a slide with no video or while a still is due. */
  function paintSound() {
    const video = activeVideo();
    const usable = !!video && !stillOnly();
    if (video && !usable) video.muted = true;
    const on = usable && !video.muted;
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

  /* The stage is the active slide's own height, so the deck sits directly under the words and no
     slide leaves a band of empty stage under it. The height eases on the crossfade's duration;
     a slide that grows after it is shown (a font, a late still) is followed by the observer. */
  function fitStage() {
    stage.style.height = Math.ceil(slides[at].getBoundingClientRect().height) + "px";
  }

  function show(j) {
    const was = at;
    at = (j + slides.length) % slides.length;
    slides.forEach((s, k) => {
      s.classList.toggle("is-active", k === at);
      s.setAttribute("aria-hidden", k === at ? "false" : "true");
    });
    picks.forEach((b, k) => b.setAttribute("aria-current", k === at ? "true" : "false"));
    count.textContent = String(at + 1).padStart(2, "0");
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
    fitStage();
    elapsed = 0;
    last = performance.now();
    paint();
  }

  function label() {
    play.setAttribute("aria-label", paused ? "Resume the carousel" : "Pause the carousel");
    playLabel.textContent = paused ? "Resume" : "Pause";
  }

  function tick(t) {
    if (halted()) last = t;
    else {
      if (!last) last = t;
      elapsed += t - last;
      last = t;
      if (elapsed >= total()) show(at + 1);
    }
    paint();
    requestAnimationFrame(tick);
  }

  let reduced = reduce.matches;
  function reduceChanged() {
    const on = reduce.matches;
    play.hidden = on;
    progress.hidden = on;
    time.hidden = on;
    if (on) toStill(slides[at]);
    else if (reduced) startClip(slides[at]);
    reduced = on;
    paintSound();
    elapsed = 0;
    paint();
  }

  prev.addEventListener("click", () => show(at - 1));
  next.addEventListener("click", () => show(at + 1));
  play.addEventListener("click", () => {
    paused = !paused;
    if (!paused) { hovered = false; focused = false; }
    label();
  });
  picks.forEach((b, k) => b.addEventListener("click", () => show(k)));
  sound.addEventListener("click", () => {
    const video = activeVideo();
    if (!video || sound.disabled) return;
    soundOn = video.muted;
    playWithChoice(video);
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
    if (e.key === "ArrowRight") { e.preventDefault(); show(at + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); show(at - 1); }
  });
  /* A reader who has scrolled past the hero is not watching it change, and a slide that changes
     under them moves the page they are reading: the clock stops while no part of the carousel is
     in the viewport and resumes where it stopped when the reader comes back. */
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(entries => {
      visible = entries[entries.length - 1].isIntersecting;
      paint();
    }, { threshold: 0 }).observe(root);
  }
  if ("ResizeObserver" in window) {
    const ro = new ResizeObserver(fitStage);
    slides.forEach(s => ro.observe(s));
  }
  window.addEventListener("resize", fitStage);
  window.addEventListener("load", fitStage);
  if (document.fonts) document.fonts.ready.then(fitStage);
  reduce.addEventListener("change", reduceChanged);
  reduceChanged();
  fitStage();
  show(0);
  requestAnimationFrame(tick);
})();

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
