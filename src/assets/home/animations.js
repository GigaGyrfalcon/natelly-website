const player = document.querySelector(".shorts-player");
const frame = player.querySelector(".video-frame");
const youtube = player.querySelector(".video-actions a");
const copy = player.querySelector(".video-actions button");
const title = player.querySelector("h3");

// Keep ordinary YouTube links available without JS and for opening a new tab.
document.querySelector(".shorts-gallery").addEventListener("click", (event) => {
  const poster = event.target.closest(".shorts-poster");
  if (!poster || !player.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  title.textContent = poster.dataset.title;
  youtube.href = poster.href;
  copy.textContent = "Copy link";
  player.classList.toggle("portrait", poster.dataset.short === "true");
  player.showModal();

  const iframe = document.createElement("iframe");
  iframe.title = title.textContent;
  iframe.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen; web-share";
  iframe.referrerPolicy = "strict-origin-when-cross-origin";
  iframe.src = `https://www.youtube-nocookie.com/embed/${poster.dataset.video}?autoplay=1&playsinline=1&rel=0`;
  frame.replaceChildren(iframe);
});

player.addEventListener("close", () => frame.replaceChildren());
player.addEventListener("click", (event) => {
  if (event.target === player) player.close();
});

copy.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(youtube.href);
    copy.textContent = "Link copied!";
  } catch {
    window.prompt("Copy this video link", youtube.href);
  }
});
