// The calendar behind the flame. The page already holds every day with a diary
// entry (see reading_stats in diary/models.py), so changing month is instant.
(function () {
  const diary = document.currentScript.dataset.diary;
  const data = JSON.parse(document.getElementById("streak-data").textContent);
  const button = document.querySelector(".flame-button");
  const panel = document.getElementById("streak-calendar");

  // Dates are "2026-12-25" texts, which sort and compare correctly as they are.
  const thisMonth = data.today.slice(0, 7);
  const firstMonth = (Object.keys(data.written).sort()[0] || data.today).slice(0, 7);
  let shown = thisMonth;

  function move(month, step) {
    const [y, m] = month.split("-").map(Number);
    const moved = new Date(Date.UTC(y, m - 1 + step, 1));
    return moved.toISOString().slice(0, 7);
  }

  function make(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function arrow(label, step, limit) {
    const b = make("button", "cal-move");
    b.type = "button";
    b.setAttribute("aria-label", label);
    b.innerHTML = `<svg viewBox="0 0 8 12" aria-hidden="true"><path d="${step < 0 ? "M6.500 1L1.500 6L6.500 11" : "M1.500 1L6.500 6L1.500 11"}"/></svg>`;
    b.disabled = shown === limit;
    b.addEventListener("click", function () {
      shown = move(shown, step);
      draw();
      // draw() replaced the arrows, so put the focus back for the keyboard.
      const again = panel.querySelector(`[aria-label="${label}"]`);
      (again.disabled ? panel.querySelector(".cal-move:not(:disabled)") : again)?.focus();
    });
    return b;
  }

  function draw() {
    const [y, m] = shown.split("-").map(Number);
    const first = new Date(Date.UTC(y, m - 1, 1));
    const length = new Date(Date.UTC(y, m, 0)).getUTCDate();
    const name = first.toLocaleDateString("en", { month: "long", year: "numeric", timeZone: "UTC" });

    const head = make("div", "cal-title");
    const title = make("strong", "", name);
    title.setAttribute("aria-live", "polite");
    head.append(arrow("Previous month", -1, firstMonth), title, arrow("Next month", 1, thisMonth));

    const grid = make("div", "cal-grid");
    for (const day of ["M", "T", "W", "T", "F", "S", "S"]) grid.append(make("span", "cal-head", day));
    for (let blank = (first.getUTCDay() + 6) % 7; blank > 0; blank--) grid.append(make("span"));

    let count = 0;
    for (let day = 1; day <= length; day++) {
      const date = `${shown}-${String(day).padStart(2, "0")}`;
      const pages = data.written[date];
      let cell;
      if (pages) {
        count++;
        cell = make("a", "wrote", day);
        cell.href = `${diary}?year=${y}&month=${m}&day=${day}#archive`;
        cell.title = `${pages} page${pages === 1 ? "" : "s"}. Read this entry`;
        // Only the streak that's still going glows.
        if (data.start && date >= data.start) cell.classList.add("in-streak");
      } else {
        cell = make("span", "", day);
      }
      if (date === data.today) cell.classList.add("is-today");
      grid.append(cell);
    }
    const note = make("p", "muted", count
      ? `You wrote on ${count} day${count === 1 ? "" : "s"} this month.`
      : "Nothing written this month.");
    panel.replaceChildren(head, grid, note);
  }

  function toggle(open) {
    if (open) { shown = thisMonth; draw(); }
    panel.hidden = !open;
    button.setAttribute("aria-expanded", open);
  }

  button.addEventListener("click", () => toggle(panel.hidden));
  // composedPath, because draw() may already have removed the arrow you clicked.
  document.addEventListener("click", function (event) {
    if (!panel.hidden && !event.composedPath().includes(button.parentElement)) toggle(false);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !panel.hidden) { toggle(false); button.focus(); }
  });
})();
