import { sampling } from "./press/sampling.js";
import { density } from "./press/density.js";
import { binding } from "./press/binding.js";
import { handover } from "./press/handover.js";

export default {
  title: "甲缝 · 铜版拼版追样",
  subtitle: "棘墨版画合作社 · 留样与交接",
  pages: [
    {id: "sampling", title: "留样采集", render: sampling},
    {id: "density", title: "密度描线", render: density},
    {id: "binding", title: "拼版台", render: binding},
    {id: "handover", title: "签发册", render: handover},
  ],
};
