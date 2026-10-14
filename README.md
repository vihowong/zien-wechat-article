# zien-wechat-article

载恩商务（ZIEN）的公众号文章技能。把一篇文章从选题做到能发出去：**定排版风格 → 撰写（含留存写作法）→ 原创度自检 → 配图 → 封面 → 标题候选包 → 按风格排版 → 自检 → 交付**。

一次成稿，四平台分发：微信公众号（正文样式生效）、知乎、百家号、今日头条（同稿分发，样式由平台渲染，跨平台的一致性由图片承担）。

规范不是通用建议，而是对账号 **61 篇文章**（2021-06 → 2025-03）的逐元素实测结果：标题句式、正文样式、63 张封面、55 张正文配图，逐年漂移的数据都在 [references/account-corpus.md](references/account-corpus.md) 里。

## 三个增长目标

技能里的每条规范都对准同一件事：**让文章被点开、被读完、被记住。**

| 指标 | 靠什么拉起来 | 在哪落地 |
| --- | --- | --- |
| 点击率 | **标题候选包 6–8 个**（覆盖 ≥4 种读者动机，带推荐分与平台变体）＋ 封面家族按篇轮换 ＋ 摘要带钩子 | `scripts/check_titles.py`、[references/titles-and-covers.md](references/titles-and-covers.md) |
| 读完率 | 开篇三句的钩子 ＋ 每 250–350 字一个停顿点 ＋ 每节末尾的推进钩子 ＋ **六套排版风格按篇轮换** | [references/writing.md](references/writing.md)、[references/layout-styles.md](references/layout-styles.md) |
| 留存与复访 | 结语三段收尾（结论 / 动作 / 互动）＋ 一份可带走的清单或结论卡 ＋ 系列化命名 ＋ 往期推荐按"下一步会问什么"排序 | [references/writing.md](references/writing.md) |

拉点击的手段必须与正文一致：不追热点造话题、不写标题党、不用诱导性文案。

## 六套排版风格

版式按篇轮换，字号与色值不动（正文 14.5px、强调色 `#021EAA`、段距 20px 在六套里完全一致）：

| ID | 名称 | 适合题材 |
| --- | --- | --- |
| L1 | 经典报告 | 默认；账户、机构、流程类长文 |
| L2 | 编号清单 | 清单、材料、多步流程 |
| L3 | 杂志编者按 | 研究、准则、税制 |
| L4 | 问答解读 | 问题解析、FAQ、误区澄清 |
| L5 | 深底章节 | 风险、监管、税制、强结论 |
| L6 | 要点前置 | 指南、决策类长文 |

轮换规则（相邻两篇不重复、同一套至少隔 2 篇、30 天内不超过 2 次）与结构件语法（`::: 结论` 等）见 [references/layout-styles.md](references/layout-styles.md)；`scripts/pick_layout.py` 会读历史项目给建议。

## 安装

克隆到 Codex 的技能目录即可：

```bash
git clone https://github.com/vihowong/zien-wechat-article.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/zien-wechat-article"
```

Windows 默认路径：`C:\Users\<你>\.codex\skills\zien-wechat-article`。

装好后在对话里用 `$zien-wechat-article` 调用。

## 品牌语言契约（不可变层）

这是本技能作为品牌资产的核心，改结构可以，改这些值不行。

| 维度 | 锁定值 |
| --- | --- |
| **品牌黄（唯一锁定的品牌常量）** | `#E8D91B`（满底）／`#F7E486 → #F2C94C`（金色罩）。**任何画面都要有它在场，3–10%，一处** |
| 强调色 | 品牌蓝 `#021EAA`（默认）；2026-10-12 起不再唯一，可从本篇色卡另选 |
| 正文字号 | `14.5px`，行高 1.8、字距 0.02em、段距 20px |
| 深色文字 | 墨蓝 `#0B1C36` **或色卡深端锚点**（封面）／`#1A1A1A`（正文） |
| 小字灰 | `#6B7280`，只用于图注、来源、免责声明 |
| 警示红 | `#FF2941`，只做边框或底色，不做文字色 |
| 封面尺寸 | 1276×544（2.35:1）＋ 543×544（1:1），方图单独排版 |
| 正文配图 | 1.9:1、居中、圆角 8px，每 250–350 字一张 |
| 色彩基调 | **底色基调多选**（2026-10-12 起墨蓝解禁）：从 [references/palette-library.md](references/palette-library.md) 的 60 套色卡里按篇选一套，封面与配图同卡不同分量；有色角色 ≤3 个（1 主 + 1 次 + 品牌黄） |
| 结尾三件套 | 免责声明 → 往期推荐（5–6 条）→ 平台引导 |
| 交付格式 | 发布稿完整版 Markdown；公众号另出内联样式 HTML |
| 项目路径 | `F:\文章\<栏目>\<YYYY-MM-DD>_<主题关键词>\`，一个项目一个文件夹 |

海报、社媒图与短视频请用 `zien-visual-system`，两套技能共用同一组品牌色。

## 目录结构

```text
zien-wechat-article/
├── SKILL.md                     入口：品牌契约、项目规则、五条底线、主流程、路由表
├── references/
│   ├── titles-and-covers.md     标题公式、标题候选包与评分、封面六族、封面文案与安全区
│   ├── writing.md               六类文章结构、留存写作法、导语、段落、结尾三件套、完稿自检
│   ├── layout-styles.md         六套排版风格、轮换规则、结论卡与结构件语法
│   ├── images.md                配图节奏、六类图种、规格、动图与体积、提示词模板
│   ├── typesetting.md           排版规格表、平台底座事实、历史问题清单
│   ├── platforms.md             Markdown 交付格式、四平台差异、一稿多发顺序
│   └── account-corpus.md        61 篇语料清单、封面与配图谱系、逐年漂移数据
├── scripts/
│   ├── new_project.py           建项目目录（默认 F:\文章）
│   ├── md_to_wechat_html.py     Markdown 排版稿 → 公众号内联样式 HTML（--layout 选六套版式）
│   ├── pick_layout.py           读历史项目，给排版风格轮换建议
│   ├── check_titles.py          标题候选体检（长度 / 主题词 / 极限词 / 动机 / 平台 / 推荐分）
│   ├── layout_preview.py        六套排版风格对照预览
│   ├── audit_article.py         排版体检（字号 / 段距 / 图片比例 / 颜色 / 结尾三件套 / 风格标记）
│   ├── check_originality.py     原创度检测（发布稿 vs 参考原文的连续重合字串）
│   ├── render_html.py           HTML → PNG（封面、示意图、版式预览）
│   ├── crawl_account.py         抓取账号语料
│   └── summarize_corpus.py      全站统计与封面拼图
└── assets/                      封面模板、文章模板、logo、参考图
```

## 依赖

```bash
python -m pip install -r requirements.txt
```

- `lxml`、`Pillow`：`audit_article.py`、`crawl_account.py`、`summarize_corpus.py` 需要。
- `playwright`：可选。`render_html.py` 优先用系统里的 Chrome / Edge，都没有时才用它兜底。

## 典型用法

```bash
# 1. 建项目（同时生成 标题候选.md 模板）
python scripts/new_project.py 香港财务报告准则HKFRS

# 2. 选排版风格：看历史用过哪套，按题材拿建议
python scripts/pick_layout.py --type 税制

# 3. 正文定稿后出标题候选包，跑体检（长度 / 主题词 / 极限词 / 推荐分）
python scripts/check_titles.py 标题候选.md --article 发布稿.md

# 4. 把 Markdown 排版稿转成公众号粘贴版（按选定风格）
python scripts/md_to_wechat_html.py 发布稿.md 公众号粘贴版.html --layout L3

# 5. 体检（字号、段距、颜色、图片比例、结尾三件套、风格标记；也可直接传文章链接）
python scripts/audit_article.py 公众号粘贴版.html

# 6. 六套版式的对照预览（只在选风格时看）
python scripts/layout_preview.py

# 7. 有参考原文时，先做原创度检测
python scripts/check_originality.py 发布稿.md 原文.txt

# 8. 出封面
python scripts/render_html.py assets/cover-2x1.html 封面/大图.png --width 1276 --height 544
python scripts/render_html.py assets/cover-1x1.html 封面/方图.png --width 543 --height 544
```

## 平台内容规则

公众号把下面四类判为低创作度、不适合推荐，技能里对应了硬性做法：

| 平台判定 | 技能里的做法 |
| --- | --- |
| 同质化内容 | 同一选题 30 天内不重复，每篇至少带 1 个新数据或新判断 |
| 搬运、抄袭、洗稿 | 外部资料只当线索；交付前跑 `check_originality.py`，16 字窗口实质重合 ≤3 处才算 PASS |
| 信息量不足 | 每篇至少 3 个可核验的数字或规则节点，标注来源与日期 |
| 低价值 AIGC 内容 | AI 只做查证、改写、排版、出图；选题、结构、观点由人给出 |

改写与洗稿的分界线：洗稿保留别人的结构与信息顺序、只换词；改写留下事实、换掉组织方式与切入角度。

## 版权

见 [LICENSE](LICENSE)。本仓库是载恩国际商务（ZIEN）的品牌资产，包含品牌视觉规范、账号语料统计与配套脚本。
