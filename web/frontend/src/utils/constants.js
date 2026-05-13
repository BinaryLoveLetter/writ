export const GENRE_LIST = [
  { value: "urban", label: "都市", keywords: ["都市", "商战", "系统", "逆袭"] },
  { value: "ceo", label: "霸道总裁", keywords: ["总裁", "豪门", "契约"] },
  {
    value: "romance",
    label: "言情",
    keywords: ["爱情", "甜宠", "虐恋", "宫斗"],
  },
  {
    value: "fantasy",
    label: "玄幻",
    keywords: ["修仙", "灵气", "丹药", "宗门", "渡劫"],
  },
  {
    value: "historical",
    label: "历史",
    keywords: ["穿越", "朝堂", "战争", "帝王"],
  },
  {
    value: "sci_fi",
    label: "科幻",
    keywords: ["星际", "机甲", "人工智能", "赛博"],
  },
  {
    value: "horror",
    label: "恐怖",
    keywords: ["鬼怪", "灵异", "悬疑", "惊悚"],
  },
  { value: "wuxia", label: "武侠", keywords: ["江湖", "武功", "侠客", "门派"] },
  {
    value: "xianxia",
    label: "仙侠",
    keywords: ["飞剑", "仙人", "道法", "天劫"],
  },
  {
    value: "cyberpunk",
    label: "赛博朋克",
    keywords: ["黑客", "义体", "公司", "虚拟"],
  },
  {
    value: "apocalypse",
    label: "末世废土",
    keywords: ["丧尸", "废土", "生存", "变异"],
  },
  {
    value: "system",
    label: "系统流",
    keywords: ["系统", "任务", "升级", "奖励"],
  },
  {
    value: "rebirth",
    label: "重生",
    keywords: ["重生", "回溯", "先知", "改命"],
  },
];

export function getGenreLabel(value) {
  return GENRE_LIST.find((g) => g.value === value)?.label || value;
}

export function getGenreValues(genreStr) {
  if (!genreStr) return [];
  return genreStr
    .split(",")
    .map((g) => g.trim())
    .filter((g) => g);
}

export function getGenreLabels(genreStr) {
  const values = getGenreValues(genreStr);
  return values.map((v) => getGenreLabel(v));
}

export function formatRelativeTime(dateStr) {
  if (!dateStr) return "";
  const date = new Date(dateStr);
  if (isNaN(date.getTime())) return "";
  const now = new Date();
  const diff = now - date;
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);
  if (minutes < 1) return "刚刚";
  if (minutes < 60) return `${minutes}分钟前`;
  if (hours < 24) return `${hours}小时前`;
  if (days < 30) return `${days}天前`;
  return date.toLocaleDateString("zh-CN");
}

export function formatDate(dateStr) {
  if (!dateStr) return "";
  const date = new Date(dateStr);
  if (isNaN(date.getTime())) return "";
  return date.toLocaleDateString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
