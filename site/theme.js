"use strict";

// The portfolio reads the same stored value, so the choice holds across both pages.
const page = document.documentElement;
const toggle = document.getElementById("theme");
const other = () => (page.dataset.theme === "dark" ? "light" : "dark");
const label = () => {
  toggle.textContent = other() === "dark" ? "Dark" : "Light";
  toggle.setAttribute("aria-label", `Switch to ${other()} theme`);
};

toggle.addEventListener("click", () => {
  page.dataset.theme = other();
  localStorage.setItem("theme", page.dataset.theme);
  label();
  document.dispatchEvent(new Event("themechange"));
});
label();
toggle.hidden = false;
