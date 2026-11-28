import { esc } from "../ui.js";

export function intro(kicker, title, detail) {
  return `<header class="press-intro"><p>${esc(kicker)}</p><h1>${esc(title)}</h1><div>${esc(detail)}</div></header>`;
}

export function plateTag(plate) {
  if (!plate) return "";
  return `<figure class="plate-tag"><div class="registration-mark" aria-hidden="true"></div>
    <figcaption><strong>${esc(plate.code)}</strong><span>${esc(plate.rack)}</span></figcaption>
    <h2>${esc(plate.title)}</h2>
    <p>${plate.width_mm} × ${plate.height_mm} mm ｜ 测量 R${plate.measurement_revision}</p>
  </figure>`;
}

export function chooser(title, kind, rows, selected) {
  return `<label class="press-chooser">${esc(title)}<select data-choose="${kind}">${rows.map(row =>
    `<option value="${esc(row.code)}"${row.code === selected?.code ? " selected" : ""}>${esc(row.code)} · ${esc(row.title)}</option>`
  ).join("")}</select></label>`;
}

export const feedback = '<p role="status" class="press-status" data-feedback hidden></p>';

export function show(root, message) {
  const status = root.querySelector("[data-feedback]");
  status.textContent = message;
  status.hidden = !message;
}

export function action(root, button, work) {
  return async event => {
    event.preventDefault();
    button.disabled = true;
    try { await work(); }
    catch (error) { show(root, error.message); }
    finally { button.disabled = false; }
  };
}

export const values = form => Object.fromEntries(new FormData(form));
