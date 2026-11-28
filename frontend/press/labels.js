export const paperNames = {cotton: "棉纸", rag: "破布浆纸"};
export const binderStates = {draft: "拼版中", issued: "已出册"};
export const groupName = label => label === null ? "待辨识" : label < 0 ? "离群压痕" : "簇 " + (label + 1);
