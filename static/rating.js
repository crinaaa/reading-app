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
