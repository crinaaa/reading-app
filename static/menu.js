// The Books menu in the header. Hovering is done in style.css; this handles
// clicks, taps and the keyboard.
(function () {
  const menus = [...document.querySelectorAll("[data-menu]")];

  function set(menu, open) {
    menu.classList.toggle("is-open", open);
    menu.querySelector(".menu-toggle").setAttribute("aria-expanded", open);
  }

  menus.forEach(function (menu) {
    menu.querySelector(".menu-toggle").addEventListener("click", function () {
      const open = !menu.classList.contains("is-open");
      menus.forEach((other) => set(other, other === menu && open));
    });
    // Moving on with Tab closes the menu behind you.
    menu.addEventListener("focusout", function (event) {
      if (event.relatedTarget && !menu.contains(event.relatedTarget)) set(menu, false);
    });
  });

  document.addEventListener("click", function (event) {
    menus.forEach((menu) => { if (!menu.contains(event.target)) set(menu, false); });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    menus.filter((menu) => menu.classList.contains("is-open")).forEach(function (menu) {
      set(menu, false);
      menu.querySelector(".menu-toggle").focus();
    });
  });
})();
