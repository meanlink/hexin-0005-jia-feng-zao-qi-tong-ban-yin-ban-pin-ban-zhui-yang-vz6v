import { can, esc } from "../ui.js";
import { pressApi } from "./api.js";
import { plot, reachability, sampleReadout } from "./geometry.js";
import { action, chooser, feedback, intro, plateTag, show } from "./layout.js";
import { keep, pick, selectedImprint } from "./state.js";

function selectedAction(row, editable) {
  return editable && row?.label >= 0 && row.label !== null
    ? '<a class="button" href="/#binding">带此样前往拼版</a>'
    : '<p class="paper-note">先更新密度，离群点留在留样簿。</p>';
}

export async function density(root) {
  const plates = await pressApi.plates();
  const active = pick("plate", plates, "C-14");
  const {plate, samples} = await pressApi.samples(active.code);
  const picked = selectedImprint(samples);
  const editable = can("operator", "admin");
  root.classList.add("press-work");
  root.innerHTML = intro("压印对比", "密度描线", "同一铜版的压深、横移、排针偏差在物理公差下聚类。")
    + `<div class="press-layout"><section>
      <div class="press-toolbar">${chooser("选版比对", "plate", plates, active)}
      ${editable ? '<button id="compute-density">计算密度簇</button>' : ""}</div>
      <h2>压痕平面</h2>${plot(samples, picked)}${reachability(samples)}
      <ul class="imprint-tabs" aria-label="改选留样">${samples.map(row =>
        `<li><button type="button" data-pick="${esc(row.code)}">${esc(row.code)}</button></li>`).join("")}</ul>
      ${feedback}</section><aside class="press-pane">${plateTag(plate)}
      <div data-readout>${sampleReadout(picked)}${selectedAction(picked, editable)}</div>
    </aside></div>`;
  const select = root.querySelector("[data-choose]");
  select.onchange = async event => {
    keep("plate", event.target.value);
    keep("imprint", "");
    try { await density(root); }
    catch (error) { show(root, error.message); }
  };
  const updatePick = code => {
    keep("imprint", code);
    const sample = samples.find(row => row.code === code);
    root.querySelector("[data-readout]").innerHTML = sampleReadout(sample) + selectedAction(sample, editable);
    root.querySelectorAll(".density-dot").forEach(dot => {
      if (dot.dataset.sample === code) dot.setAttribute("aria-current", "true");
      else dot.removeAttribute("aria-current");
    });
  };
  for (const button of root.querySelectorAll("[data-sample], [data-pick]")) {
    button.onclick = () => updatePick(button.dataset.sample ?? button.dataset.pick);
  }
  const run = root.querySelector("#compute-density");
  if (run) run.onclick = action(root, run, async () => {
    show(root, "正在寻找局部密度……");
    const result = await pressApi.group(plate.code);
    await density(root);
    show(root, result.stale ? "留样已更新，请重新计算。" : `R${result.revision} 辨识出 ${result.groups} 簇，发现 ${result.noise} 枚离群压痕。`);
  });
}
