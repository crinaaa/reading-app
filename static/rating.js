// Shows gold stars next to the rating slider while it moves.
// Without JavaScript the slider still works, just without the preview.
const slider = document.querySelector("#id_stars");

if (slider) {
  const preview = document.createElement("p");
  preview.className = "rating-preview";
  preview.innerHTML = '<span class="stars" aria-hidden="true"><span></span></span> <output for="id_stars"></output>';
  slider.before(preview);

  const update = () => {
    const stars = Number(slider.value);
    preview.querySelector(".stars span").style.width = `${stars * 20}%`;
    const text = stars === 0 ? "No rating" : `${stars} out of 5`;
    preview.querySelector("output").textContent = text;
    slider.setAttribute("aria-valuetext", text);
  };
  slider.addEventListener("input", update);
  update();
}

// Long descriptions start folded, with a button to open them.
// Without JavaScript they are simply shown in full.
const description = document.querySelector("#description");
const readMore = document.querySelector(".read-more");

if (description && readMore && description.scrollHeight > 420) {
  description.classList.add("folded");
  readMore.hidden = false;
  readMore.addEventListener("click", () => {
    const open = description.classList.toggle("folded") === false;
    readMore.textContent = open ? "Show less" : "Read more";
    readMore.setAttribute("aria-expanded", open);
  });
}
