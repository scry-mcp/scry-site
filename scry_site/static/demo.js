/* A demo page's sound: its clip as a muted video in the animated picture's place, the control that
   opens it, and the moments lit by the video's own clock. Without this script, under reduced
   motion or with Save-Data the page keeps its picture and shows no control. */
(() => {
  const top = document.querySelector(".demo-top");
  const sound = top && top.querySelector(".sound-btn");
  if (!sound || matchMedia("(prefers-reduced-motion: reduce)").matches ||
      (navigator.connection && navigator.connection.saveData)) return;
  const picture = top.querySelector(".crt picture");
  const video = document.createElement("video");
  video.muted = video.loop = video.autoplay = video.playsInline = true;
  video.poster = "screen.png";
  video.src = "loop.webm";
  video.setAttribute("aria-label", picture.querySelector("img").alt);
  picture.replaceWith(video);
  sound.hidden = false;

  const sync = () => {
    for (const a of top.getAnimations({ subtree: true })) {
      if (!/^(take|mark)-/.test(a.animationName)) continue;
      a.currentTime = video.currentTime * 1000;
      if (video.paused) a.pause(); else a.play();
    }
  };
  video.addEventListener("playing", () => { top.classList.add("live"); sync(); });
  for (const e of ["pause", "waiting", "seeked", "timeupdate"]) video.addEventListener(e, sync);

  video.addEventListener("volumechange", () => {
    const label = video.muted ? "Turn the sound on" : "Turn the sound off";
    sound.setAttribute("aria-pressed", String(!video.muted));
    sound.setAttribute("aria-label", label);
    sound.title = label;
  });
  const play = () => video.play().catch(() => {});
  sound.addEventListener("click", () => { video.muted = !video.muted; play(); });
  play();
})();
