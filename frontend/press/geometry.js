import { esc } from "../ui.js";
import { groupName, paperNames } from "./labels.js";

function coordinate(value, low, high, reversed = false) {
  const normalized = high === low ? 0.5 : (value - low) / (high - low);
  return 9 + 82 * (reversed ? 1 - normalized : normalized);
}

export function plot(samples, selected) {
  if (!samples.length) return '<p class="empty">先到留样采集登记至少三枚压痕。</p>';
  const lateral = samples.map(row => row.lateral_mm);
  const depths = samples.map(row => row.depth_um);
  const x = row => coordinate(row.lateral_mm, Math.min(...lateral), Math.max(...lateral));
  const y = row => coordinate(row.depth_um, Math.min(...depths), Math.max(...depths), true);
  const points = samples.map(row => {
    const key = row.label === null ? "pending" : row.label < 0 ? "noise" : "in-group g" + row.label % 4;
    const picked = row.code === selected?.code ? ' aria-current="true"' : "";
    return `<button class="density-dot ${key}" data-sample="${esc(row.code)}"${picked} type="button"
      style="--x:${x(row).toFixed(3)}%;--y:${y(row).toFixed(3)}%"
      title="${esc(row.code)} · ${groupName(row.label)}" aria-label="${esc(row.code)} · ${groupName(row.label)}"></button>`;
  });
  return `<figure class="plot-shell"><div class="plot-axis">压痕深度 μm ↑</div>
    <div class="density-plot" aria-label="压深与横移散点图">${points.join("")}</div>
    <figcaption class="plot-axis">横移 mm → ｜ 点的颜色来自三个实测维度的簇标签，× 表示离群。</figcaption>
  </figure>`;
}

export function reachability(samples) {
  const ordered = samples.filter(row => row.order_index !== null).sort((a, b) => a.order_index - b.order_index);
  if (!ordered.length) return "";
  return `<div class="reach-strip" aria-label="OPTICS 可达距离顺序">${ordered.map(row => {
    const percent = row.reach === null ? 100 : Math.max(3, row.reach / .8 * 100);
    return `<div><span title="${esc(row.code)}：${row.reach ?? "簇根"}" style="--reach:${percent}%"></span></div>`;
  }).join("")}</div><p class="reach-caption">从左到右为 OPTICS 访问顺序。高柱为远距离或新分组根。</p>`;
}

export function sampleReadout(row) {
  if (!row) return "<p>没有可比对的留样。</p>";
  return `<dl id="sample-readout">
    <div><dt>压痕编号</dt><dd>${esc(row.code)}</dd></div>
    <div><dt>簇判定</dt><dd>${groupName(row.label)}</dd></div>
    <div><dt>纸样</dt><dd>${paperNames[row.paper]}</dd></div>
    <div><dt>排针偏差</dt><dd>${row.pin_mm} mm</dd></div>
  </dl>`;
}
