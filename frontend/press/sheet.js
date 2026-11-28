import { esc } from "../ui.js";
import { groupName, paperNames } from "./labels.js";

export function folio(entry, removable = false) {
  const stale = entry.revision !== entry.measurement_revision;
  return `<article class="folio">
    <div class="folio-block">
      <span>${esc(entry.plate_code)}</span>
      <strong>${esc(entry.title)}</strong>
      <small>${entry.width_mm} × ${entry.height_mm} mm</small>
    </div>
    <div class="folio-description">
      <p><strong>${esc(entry.sample_code)}</strong> · ${groupName(entry.label)} · ${paperNames[entry.paper]}</p>
      <p>${entry.depth_um} μm · 横移 ${entry.lateral_mm} mm · 排针 ${entry.pin_mm} mm</p>
      <p>${esc(entry.rack)} · 证据 R${entry.revision}</p>
      <p>${esc(entry.note)}</p>
      ${removable && stale ? '<p class="folio-warning">取样有更新，需重排代表。</p>' : ""}
      ${removable ? `<button data-remove="${esc(entry.plate_code)}" type="button">撤下本版</button>` : ""}
    </div></article>`;
}
