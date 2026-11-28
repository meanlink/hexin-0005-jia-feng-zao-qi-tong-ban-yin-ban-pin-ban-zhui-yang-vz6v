import { esc } from "../ui.js";
import { pressApi } from "./api.js";
import { chooser, feedback, intro, show } from "./layout.js";
import { folio } from "./sheet.js";
import { keep, pick } from "./state.js";

export async function handover(root) {
  const released = (await pressApi.books()).filter(book => book.state === "issued");
  const chosen = pick("book", released, "B-22");
  root.classList.add("press-work", "print-view");
  const heading = intro("印版取用交接", "签发册", "从簇内压痕找回同版定位与纸张，核对取样版次后再装版。");
  if (!chosen) {
    root.innerHTML = heading + '<h2>待交接</h2><p>先到 <a href="/#binding">拼版台</a> 签发拼版册。</p>';
    return;
  }
  const {binder, entries} = await pressApi.handover(chosen.code);
  root.innerHTML = heading + `<div class="press-layout print-layout"><section>
    <header class="book-cover"><span>${esc(binder.code)}</span><h2>${esc(binder.title)}</h2>
    <p>${esc(binder.shift_date)} ｜ ${entries.length} 版</p></header>
    ${entries.map(entry => folio(entry)).join("")}
    </section><aside class="press-pane no-print">
    <h2>出册凭签</h2>${chooser("切换已签发册", "book", released, chosen)}
    <p>签发员：${esc(binder.issued_by)}</p>
    <p>签发时间：${esc(new Date(binder.issued_at).toLocaleString("zh-CN", {timeZone:"Asia/Shanghai"}))}</p>
    <button id="print-sheet">打印交接册</button>${feedback}</aside></div>`;
  root.querySelector("[data-choose]").onchange = async event => {
    keep("book", event.target.value);
    try { await handover(root); }
    catch (error) { show(root, error.message); }
  };
  root.querySelector("#print-sheet").onclick = () => window.print();
}
