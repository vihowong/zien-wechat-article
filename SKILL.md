---
name: zien-wechat-article
description: 撰写、编辑、排版载恩商务（ZIEN）在微信公众号、知乎、百家号、今日头条的文章，产出与账号风格一致的标题候选、封面与配图，并按六套版式轮换排版，以提升点击率与读完率为目标。用于写稿改稿、起标题、做封面、图文配图、排版、留存优化，以及发布前自检与多平台分发。海报、社媒图与短视频请改用 zien-visual-system。
metadata:
  version: "1.9.0"
  updated: "2026-12-10"
  maintainer: "载恩国际商务（ZIEN）"
  brand_color: "#FFD400"
---

# 载恩商务公众号文章 ZIEN WeChat Article

账号：载恩商务（微信号 ZAIENNN）。发布渠道：微信公众号、知乎、百家号、今日头条。本技能覆盖"一篇文章从选题到能发出去"的全过程：**定版式 → 撰写（含留存写作法）→ 配图 → 封面 → 标题候选包 → 按风格排版 → 自检 → 交付**。

**交付格式**：**发布稿完整版一律以 Markdown 交付**（用户 2026-09 指定）——发布信息、正文、图片引用、结尾模块都写在同一份 `.md` 里，拿到即可发布。格式规范与多平台差异见 [references/platforms.md](references/platforms.md)。公众号要粘贴时，用 `scripts/md_to_wechat_html.py` 把同一份 Markdown 转成带内联样式的 HTML。

## 三个增长目标（每次交付都要对着看）

技能里的每条规范都对准同一件事：**让文章被点开、被读完、被记住。**三类动作对应三个指标，交付前逐项确认。

| 指标 | 靠什么拉起来 | 在哪落地 |
| --- | --- | --- |
| 点击率 | **标题候选包 6–8 个**（覆盖 ≥4 种读者动机，带推荐分与平台变体）＋ 封面家族按篇轮换 ＋ 摘要带钩子 | 主流程 8 / 9 / 12；[references/titles-and-covers.md](references/titles-and-covers.md) |
| 读完率 | 开篇三句的钩子 ＋ 每 250–350 字一个停顿点 ＋ 每节末尾的推进钩子 ＋ **六套排版风格按篇轮换** | 主流程 2 / 5 / 10；[references/writing.md](references/writing.md)、[references/layout-styles.md](references/layout-styles.md) |
| 留存与复访 | 结语三段收尾（结论 / 动作 / 互动）＋ 一份可带走的清单或结论卡 ＋ 系列化命名 ＋ 往期推荐按"读者下一步会问什么"排序 | 主流程 5 / 12；[references/writing.md](references/writing.md) |

三个指标之外的事一律不做：不追热点造话题、不写标题党、不用诱导性文案。**拉点击的手段必须与正文一致**——这是这套技能的底线，也是平台判定"低创作度"的红线。

## 品牌语言契约（不可变层）

这一层是载恩的品牌资产。**优化技能时可以改结构、改模板、改语料，但不能改下面这些值**；确需变更时由品牌方统一定稿，并同步 `zien-visual-system`（海报、社媒图、短视频必须与本文同色同字号）。

| 维度 | 锁定值 | 锁定的理由 |
| --- | --- | --- |
| 品牌黄（唯一锁定的品牌常量） | `#FFD400`（满底）／`#F7E486 → #F2C94C`（金色罩）。**任何画面都必须有它在场（3–10%，一处），且不能用别的黄替代** | 与 zien-visual-system 的品牌黄同值（两个技能已统一）；2026-10-12 起为唯一常量 |
| 强调色 | 品牌蓝 `#021EAA`（默认）。用于小标题（一/二/三级）、句内强调、往期箭头 | 四平台唯一的识别色；**不再是唯一选项**，可从本篇配对的主色另选，品牌黄仍在场即可 |
| 正文字号 | `14.5px`（行高 1.8、字距 0.02em、段距 20px） | 2026-09 定稿：比账号历史 14px 略大，比平台基准 17px 小 |
| 深色文字 | 墨蓝 `#0B1C36` **或**本篇配对的底色（封面 / 深底）／`#1A1A1A`（正文） | 墨蓝 2026-10-12 起降级为深色选项之一，不再是唯一深底 |
| 小字灰 | `#6B7280`，只用于图注、来源、免责声明 | 4.8:1 达标；历史用的 `#B2B2B2` 只有 2.12:1 |
| 警示红 | `#FF2941`，只做边框或底色，不做文字色 | 3.72:1，够不上正文 4.5:1 门槛 |
| 链接色 | 平台默认 `#576B95`，不要用品牌蓝 | 让读者分得清"重点"和"可点" |
| 封面尺寸 | 1276×544（2.35:1）＋ 543×544（1:1），两张都要，方图单独排版 | 方图靠裁图会丢掉中文标题 |
| **色彩基调（本版核心）** | **一篇选一组撞色配对**：从 [references/pairing-library.md](references/pairing-library.md) 的 **59 组**里挑一组，**底色用该组的 B、主色用 A**；品牌黄 `#FFD400` 另行放在一处 | 2026-10-15 起替换旧的 59 组配对——一组配对天生就是「底色 + 主色」，不用再自己判角色 |
| 版式轮换 | 六套版式（L1–L6）按篇轮换，相邻两篇不重复；正文 14.5px、色值、图片比例在六套里完全一致 | 换的是形状不是识别度——版式可以一版一换，字号不能一版一变 |
| 正文配图 | 1.9:1、居中、圆角 8px、每 250–350 字一张 | 跨平台一致性由图片承担 |
| 结尾三件套 | 免责声明 → 往期推荐（5–6 条）→ 平台引导 | 缺任何一项，老读者的入口就断了 |
| 交付格式 | 发布稿完整版 Markdown；公众号另出内联样式 HTML | 用户 2026-09 指定 |
| 项目路径 | `~/workspace/文章/<栏目>/<YYYY-MM-DD>_<主题关键词>/` | 2026-12-10 由 `F:\文章` 改为实际路径（审计 M22／C3） |

**可以随内容演进的部分**：文章类型的结构模板、封面与配图的色彩基调搭配、**六套版式与图形语言（[references/layout-styles.md](references/layout-styles.md)）**、配图种类、参考来源、标题公式与标题候选。**字号、品牌黄 `#FFD400`、图片比例、封面尺寸永远在这层之外**——版式可以一版一换，字号不能一版一变。

**画面色彩的尺度**（2026-10-15 修订）：**一篇选一组撞色配对**，按"篇"换，不按"张"换。

- **唯一锁定的品牌常量是品牌黄 `#FFD400`**：每张封面、每张配图里都要有它，面积 3–10%，集中在一处视觉重心。跌破 3% 下限的修法优先级：先加粗边框／加高黄带／加大结论签，不加新黄色元素；低于 3% 须在 QA 写明数值与接受理由；M 码篇 2.96%、11-30 篇 2.89% 是个案接受先例，不得自动沿用到新篇，每篇单独定夺。
- **配色来自 59 组配对**：每组已经是「底色 B + 主色 A」，直接取用。实测规则（ΔH ≥100°、ΔV ≥0.30、面积近乎 1:1、一高一低饱和）见 [pairing-library.md](references/pairing-library.md) 第二、三节。
- **封面**：先按题材定关系（强结论/风险 → 互补色；信息图 → 中差色；安静 → 同类色），再从表里选一组；相邻两篇的配对不重复。
- **配图**：一篇只用**同一组配对**，整组统一；分量比封面降一档（封面用 B 铺满，配图用 B 做小面积色块 + 纸白底）。
- **有色角色最多 3 个**：底色 B + 主色 A + 品牌黄。**不要再加第四个彩色**。

要守住的是品牌黄的在场与品牌色的辨识度，不是"底色只能是墨蓝"。深底、浅底、渐变底、色块分层、大留白对比、实拍叠色都可以用，但同一篇里不要来回跳。

判断标准很简单：改的是"讲什么、怎么讲"，属于可演进层；改的是"看到什么颜色、什么字号、什么尺寸"，属于契约层，要先问品牌方。

## 快速开始

新对话接手一篇稿子时按这个顺序走，不要跳步：

1. **建项目**：`python scripts/new_project.py <主题关键词>`，默认建在 `~/workspace/文章/` 下。
2. **定排版风格**：`python scripts/pick_layout.py` 看最近几篇用过哪套，按题材从 [references/layout-styles.md](references/layout-styles.md) 选一套（L1–L6）写进元信息。
3. **定工作标题**：先写 1 个只用来组织内容的"工作标题"；正式的候选包成稿后再出（见第 6 步）。
4. **写正文**：读 [references/writing.md](references/writing.md) 选结构模板，并过一遍留存写作法；Markdown 排版稿的格式见 [references/platforms.md](references/platforms.md)。
5. **出图**：读 [references/images.md](references/images.md) 定配图种类与节奏，封面按 titles-and-covers 出大小两张。
6. **出标题候选包**：正文定稿后按 [references/titles-and-covers.md](references/titles-and-covers.md) 出 6–8 个候选，存成 `标题候选.md`，跑 `python scripts/check_titles.py 标题候选.md`，选定首选回填元信息。
7. **自检与交付**：`python scripts/md_to_wechat_html.py 发布稿.md 公众号粘贴版.html --layout L3` 生成粘贴版，`python scripts/audit_article.py 公众号粘贴版.html` 修到没有 FAIL；交付 `发布稿.md` ＋ `标题候选.md`。

素材没到齐时先把结构和图片位定下来，数字位置先留空——不要为了凑字数编数据。

## 平台内容规则：不要写成低创作度内容

公众号的推荐机制鼓励有信息增量的内容。下面四类会被判定为低创作度、不适合推荐，每一篇交付前都要逐条对照。

| 平台判定 | 具体表现 | 我们的硬性做法 |
| --- | --- | --- |
| 同质化内容 | 频繁发布高度相似内容，缺乏信息增量 | 同一选题 30 天内不重复；每篇至少带 1 个上篇没有的新数据、新规则节点或新判断；系列化是升级，不是复制 |
| 搬运、抄袭、洗稿 | 大篇幅引用他人创作内容，或重复发布同一内容 | 外部资料只当线索。改写必须换结构、换表达；交付前跑 `scripts/check_originality.py` |
| 信息量不足 | 无法为用户提供有效价值 | 每篇至少 3 个可核验的数字或规则节点，全部标注来源与日期；没有出处的数据宁可删掉 |
| 低价值 AIGC 内容 | 直接生成、批量制造低信息量内容 | AI 只做辅助：查证、改写、排版、出图。选题判断、结构设计、结论观点由人给出 |

**"改写"与"洗稿"的分界线**：洗稿是保留别人的结构与信息顺序、只换词；改写是留下事实、换掉组织方式与切入角度。判断方法是把两篇放在一起看——读者会不会觉得这是同一篇的两个版本。如果会，就是后者。

原创度自检：

```bash
python scripts/check_originality.py 发布稿.md 原文.txt
python scripts/check_originality.py 发布稿.md https://example.com/article
```

16 字窗口下的实质重合片段 0–3 处才算 PASS；4–8 处要回去把那几段整段重写；9 处以上说明还贴着原文。专有名词与固定译名（如"责任方（Responsible Party）"）不计入。

## 项目存放规则（硬性）

**所有文章项目一律放在 `~/workspace/文章/` 下，一个项目一个独立文件夹，不要落在 Codex 工作目录里**（2026-12-10 由 `F:\文章` 改为实际路径，审计 M22／C3）。

分两层，先栏目再项目：

- **第一层 · 栏目**：文章属于哪个专栏。现在有 `载恩国际公众号`（账号文章）、`AI技能专栏`（AI 技能类选题）。新建时不确定就归到 `载恩国际公众号`。
- **第二层 · 项目**：`YYYY-MM-DD_主题关键词`，例如 `2026-09-26_香港全球最低税`。日期在前便于按时间排序；主题关键词用中文短语、不带空格与标点、20 字以内，便于日后搜索。
- 用 `python scripts/new_project.py <主题关键词>` 建目录（栏目默认 `载恩国际公众号`，其他栏目加 `--column`），会自动生成下面这套结构：

```text
~/workspace/文章/
└── 载恩国际公众号\                          ← 第一层：栏目
    └── 2026-09-26_香港全球最低税\            ← 第二层：项目
        ├── 发布稿.md            ← 主交付：发布信息 + 正文 + 图片引用 + 结尾模块
        ├── 标题候选.md           ← 6–8 个候选标题 + 动机 / 字数 / 适合平台 / 推荐分（不发布）
        ├── 公众号粘贴版.html     ← 由发布稿.md 生成，浏览器打开即可整段复制
        ├── 发布稿.docx           ← 可选，给内部批阅用
        ├── 封面\                ← 1276×544 与 543×544 两张
        ├── 配图\                ← 正文示意图，统一 1.9:1
        ├── 素材\                ← 原始文档、参考图、用户提供的资料
        └── _工作文件\            ← 中间产物（渲染预览、QA 页面图），可随时删
```

- 图片引用用项目内相对路径（如 `配图/配图2_HKFRS框架三件套.png`），这样 Markdown 与 HTML 在项目文件夹里都能直接打开。
- 交付时给用户的路径一律指向 `~/workspace/文章/<项目文件夹>/`，不要指向 Codex 临时目录。

内容规范来自对本账号 **61 篇文章**（2021-06 → 2025-03）的逐元素实测：标题、正文样式、配图与 63 张封面。下面的数字都是实测值，不是通用建议。完整语料清单与依据见 [references/account-corpus.md](references/account-corpus.md)。

## 五条底线

1. **不粘贴外部样式。** 正文只允许用本技能的规格。从网页、腾讯文档或其他公众号复制的内容，先清成纯文本再套规格。账号 2021–2022 年的文章本来没有这个问题（段距 25px、无残留），2023 年起 75%、2024 年起 100% 的文章都带上了 `mp-quote` 字族 + `letter-spacing: 0.034em` 的内联残留。**要恢复的是这个账号自己早期的干净标准。**
2. **数字不发明。** 金额、利率、期限、机构名、时间一律取自用户素材或公开来源，并写明来源与日期；涉及规定统一写"以最新规定为准"。
3. **画面与文案不出现联系方式。** 电话、微信、二维码、账号不上封面、不进正文、不写进图注与标签；需要留资时用站内动作（关注、评论、收藏）。
4. **标题系统同源。** 文章标题、封面中文主标题、分享摘要来自同一句话：封面主标题是文章标题的缩略（≤14 字），摘要 ≤80 字。
5. **结尾三件套不可缺**：免责声明 → 往期推荐（5–6 条，每篇更新）→ 平台引导（公众号用名片组件，知乎/百家号/头条用站内关注或相关文章引导）。

## 颜色与字号怎么落地

契约里的颜色与字号**不由作者手工保证**，靠三个环节一起兜住：

1. Markdown 里不写颜色，只写 `**加粗**` 与结构标题；
2. `scripts/md_to_wechat_html.py` 按规格注入色值与字号；
3. `scripts/audit_article.py` 检查渲染后的实际文字颜色与字号，出现规范外的值报 WARN 或 FAIL。

这三条只在支持内联样式的平台（公众号）生效；知乎、百家号、今日头条的正文样式由平台渲染，**跨平台的一致性由图片承担**——示意图、封面、配图里的颜色与字号都按契约出。

## 主流程

1. **定位**：判断文章类型（账户开户 / 银行机构 / 支付工具 / 税务合规 / 公司文件 / 清单对比），选对应结构模板。先确认这个选题近 30 天没发过，查基线文件 `~/articles/_已做主题-载恩.md`，并写下本篇要提供的 3 个新增信息点。
2. **定排版风格**：`python scripts/pick_layout.py` 查最近几篇用过的版式，按题材从 [references/layout-styles.md](references/layout-styles.md) 选一套（L1–L6）写进元信息；相邻两篇不用同一套。
3. **工作标题**：先写 1 个"工作标题"用来组织内容，正式候选包留到成稿后（第 9 步）。
4. **大纲**：用 [references/writing.md](references/writing.md) 的结构模板，先定 3–6 个小标题，再填内容；小标题尽量写成读者会问的问题。（字数计量口径见第 5 步。）
5. **撰文**：段落 50–60 字、单段 ≤4 行（手机）、每 250–350 字一张图或一个结论卡；开篇三句用钩子；术语首次出现给英文缩写。字数按“`## 导语`起至`## 免责声明`前、CJK 字符数”计量，QA 须载明计数边界（199A 篇 QA 载明 4,420 与实测 4,176 差 244，就是边界未说明的教训，不追改旧数）。留存写作法与完稿自检见 [references/writing.md](references/writing.md)。
6. **原创度自检**（有参考原文时）：`python scripts/check_originality.py 发布稿.md 原文.txt`，结论为 PASS 再往下走；WARN 就把列出的段落整段重写。对照对象是外部原文；本项目核实简报不作对照源（12-07 篇对照本项目简报 FAIL 23 处，是法定表述无法改写，披露后通过）。
7. **配图**：先跑 `python assets/stock/pick_stock.py --report` 看还剩多少新图，用 `--plan --n 6` 挑一套**没用过**的素材；记账方法为台账 slug 并集＋各期 gen 脚本双重交叉核对＋直接写入 `usage.json`（`pick_stock --commit` 只记它自己 `--plan` 选出的图，与实际用图不符：11-30 篇 plan 选 6 张、实际 7 张；12-07 篇 plan 选 7 张、留 0 张）；再从 [references/pairing-library.md](references/pairing-library.md) 定色卡与起手式，按 [references/visual-design.md](references/visual-design.md) 出「图片 + 底色 + 文本」三层配图。库里没有的题材用 `python assets/stock/expand_stock.py --query "<英文主题>" --role "<业务线>"` 现抓，现抓 → 入库 → 记账（现抓脚本见项目 `_工作文件`／按 `expand_stock.py` 流程；`fetch_pexels.py` 不在技能里）。配图上的数字逐项复核，不照抄发布稿，QA 须载明复核结果（小红书 2 版均 20 项复核 PASS）。图种、比例、图注见 [references/images.md](references/images.md)。
8. **封面**：大图与小图各出一张，**方图必须单独排版**。图文合成用 `assets/cover-photo-2x1.html`（1276×544）与 `assets/cover-photo-1x1.html`（543×544），纯底色/实拍用 `assets/cover-2x1.html` 与 `assets/cover-1x1.html`；四个版式与文案规范见 [references/visual-design.md](references/visual-design.md) 与 [references/titles-and-covers.md](references/titles-and-covers.md)。换配色时先算理论对比度再渲、两黄 B 通道分开计数（品牌黄 B≤30、主色黄 B 50–85；旧口径 R≥240、G≥185、B≤70 会把主色黄 B=69 也算进品牌黄，已作废）、元数据同步更新（发布稿元信息、粘贴版 HTML 开头注释须与终版配对一致；12-09 换 P33→P15 后元信息仍是旧 P33 是教训）、旧版存档 `_工作文件/p33/` 式、粘贴版重生成＋逐行比对＋重验。
9. **标题候选包**：正文定稿后按 [references/titles-and-covers.md](references/titles-and-covers.md) 出 6–8 个候选（覆盖 ≥4 种动机，各带字数、适合平台、推荐分），存 `标题候选.md`，跑 `python scripts/check_titles.py 标题候选.md`；选定首选后回填元信息与封面主标题。
10. **排版**：按选定风格生成：`python scripts/md_to_wechat_html.py 发布稿.md 公众号粘贴版.html --layout L3`；规格、结构件与六套版式见 [references/typesetting.md](references/typesetting.md) 与 [references/layout-styles.md](references/layout-styles.md)。
11. **自检**：`python scripts/audit_article.py 公众号粘贴版.html`，有 FAIL 时修到达标；再过一遍 [references/writing.md](references/writing.md) 的完稿自检 8 条。
12. **交付**：按 [references/platforms.md](references/platforms.md) 导出**发布稿完整版 Markdown** ＋ `标题候选.md`；公众号粘贴版由脚本按选定风格生成。每篇交付 zip（命名：日期＋文章名，`unzip -t` 验证），归档须写明 zip 内版本（P15 终版／v2）与解包比对记录；`~/workspace/your_files/` 下符号链接与实体文件两种形态须注明链接目标或统一为实体文件。换配色／换版式后元数据同步更新（发布稿元信息、粘贴版 HTML 开头注释须与终版配对一致）。

## 品牌速查

| 项目 | 值 |
| --- | --- |
| 品牌蓝（默认强调色：小标题 / 句内强调 / 往期箭头） | `#021EAA`；2026-10-12 起不再是唯一强调色，可从本篇配对的主色另选 |
| 正文色 | `rgba(0,0,0,.9)` 或 `#1A1A1A` |
| 警示红（只做风险提示，不做装饰） | `#FF2941`，且只用于边框/底色，不用于小字正文 |
| 品牌黄（唯一锁定的品牌常量） | `#FFD400` / `#F7E486`（金色罩）；**每张画面都要有它，3–10%，一处** |
| 深色文字（封面 / 深底） | 墨蓝 `#0B1C36` 或本篇配对的底色，或 `#1A1A1A` |
| 小字灰（图注 / 免责声明） | `#6B7280`（4.8:1）；不要再用更浅的 `#B2B2B2` 或 `#9AA0A6` |
| 链接色 | 保持平台默认 `#576B95`，不要用品牌蓝 |
| 正文字体 | 平台默认（PingFang SC / 系统黑体栈），不指定特殊字体 |
| 正文规格 | **14.5px** / 行高 1.8 / 字距 0.02em / 段距 20px / 两端对齐 |
| 排版风格 | 六套轮换（L1 经典报告 / L2 编号清单 / L3 杂志编者按 / L4 问答解读 / L5 深底章节 / L6 要点前置）；相邻两篇不重复，字号色值不变 |
| 封面尺寸 | 大图 1276×544（2.35:1）＋ 方图 543×544（1:1），两张都要 |
| 封面配色（按篇一组） | 从 59 组配对里按题材选一组（强结论→互补色、信息图→中差色、安静→同类色）；相邻两篇不重复。59 组清单见 [pairing-library.md](references/pairing-library.md) |
| 图文合成版式（2026-10-14 新增） | 封面四式 `mode-panel`（默认）/ `mode-band` / `mode-scrim` / `mode-duotone`；方图三式；正文配图三式。见 [visual-design.md](references/visual-design.md) |
| 可商用素材库 | `assets/stock/img/`（持续扩充，张数见 `manifest.json`）；Pexels License ＋ CC0 ＋ CC BY，**免署名、无传染性**；授权 `assets/stock/CREDITS.md`，实测 `assets/stock/manifest.json`，运维手册 `assets/stock/README.md` |
| 素材不重复 | `assets/stock/usage.json` 使用台账 ＋ `pick_stock.py` 选图器：只挑没被往期用过的图，一期一记账 |
| 素材扩充 | `expand_stock.py`（任意主题联网检索，无需密钥）／`fetch_api.py`（Pexels·Pixabay 免费密钥，批量）／`fetch_stock.py`（人工精选批次）；库内去重用 64 位感知哈希（`DUP_TOL=6`） |
| 正文配图基调 | **一篇只用一个基调**，且与封面同一组配对、分量降一档；有色角色最多 3 个（1 主 + 1 次 + 品牌黄）。不做轮转 |
| 正文配图 | 统一 1.9:1、居中、圆角 8px、每 250–350 字一张 |
| 单篇图片体积预算 | 合计 ≤3MB（历史文章 13.14MB，是反例）；计图片本身（封面＋配图 PNG/JPG），不计 base64 内联后粘贴版 HTML 的膨胀（199A 粘贴版单文件 3,767,731 B）；199A 篇图片本身 3,390,592 B（配图 2,794,984 B＋封面 595,608 B，约 3.23MB）超预算，记为已披露的既往超限，不追改 |
| 发布渠道 | 公众号（样式生效）／知乎／百家号／今日头条（样式由平台渲染，图片统一） |
| 交付格式 | Markdown 排版稿（默认）；公众号粘贴版另出内联样式 HTML |

## 交付前必过

- `scripts/audit_article.py` 无 FAIL：正文字号 14.5px、无 `line-height: normal`、段距统一、图片比例一致、文字颜色出自品牌色域（深底块上的白字/黄字按实际底色核算）、结尾三件套齐全。
- **标题候选包**：≥6 个候选、覆盖 ≥4 种读者动机、各带字数与适合平台、按评分表给出首选；`scripts/check_titles.py` 过一遍；首选标题与封面主标题、摘要同源。
- **排版风格轮换**：本篇风格与上一篇不同、与最近 2 篇不重复、30 天内不超过 2 次（`scripts/pick_layout.py` 确认）；元信息里写明风格 ID。
- **留存自检**：开篇钩子、每节末尾的推进钩子、一份可带走的清单或结论卡、结语三段收尾——[references/writing.md](references/writing.md) 的完稿自检 8 条全过。
- 有参考原文的稿子，`scripts/check_originality.py` 结论为 PASS（16 字窗口实质重合 ≤3 处）。
- 信息增量：本篇至少 3 个可核验的新增信息点，各自标了来源与日期；与 30 天内的旧文没有重复选题。
- 画面色彩：封面与配图同一组配对，**品牌黄 `#FFD400` 在每张画面里都在场且只在一处（3–10%）**；有色角色 ≤3 个；整组配图只有一个基调。低于 3% 须在 QA 写明数值与接受理由；修法优先级（加粗边框／加高黄带／加大结论签，不加新黄色元素）见品牌契约一节。
- **图文合成可读性**（2026-10-14 新增）：文字区的实测对比度 **≥4.5:1**（大字 ≥3:1）；**文字不压照片的高频纹理**（文字带与照片主体不重叠）；文字距边缘 ≥4.7%（横图）/ ≥6%（方图）；一张封面只用一张照片。素材从 `assets/stock/` 里选，不要用库外图片。通过依据是渲染后像素对比度实测法（窗口采样 p98／p5＋逐张目视）；`audit_article.py` 的理论值只作初筛。
- **配图数字逐项复核**：配图上的数字逐项复核，不照抄发布稿，QA 须载明复核结果。
- **配图与正文匹配度分级**：每张配图在 QA 逐张写明贴题较紧／松／意象关联，松的须披露。
- **照片内道具日期／文字半切检查**：照片内的日历年份、表头年份、半截英文须逐张目视，避不开时弱化为纹理＋披露。
- **换配色后复核**：换配色时先算理论对比度再渲、两黄 B 通道分开计数（品牌黄 B≤30、主色黄 B 50–85）、元数据同步更新、旧版存档、粘贴版重生成＋逐行比对＋重验（见主流程第 8 步）。
- **素材不与往期重复**（2026-10-14 新增）：`python assets/stock/pick_stock.py --report` 确认本期用的图都是没用过的；记账用台账 slug 并集＋各期 gen 脚本双重交叉核对＋直接写入 `usage.json`（`pick_stock --commit` 只记它自己 `--plan` 选出的图，与实际用图不符，见主流程第 7 步）。封面用 `out_size[0] ≥ 1280` 的图，配图 `≥1024`。
- **品牌黄只在一处定义**（2026-10-14 新增）：`python assets/stock/check_brand_tokens.py --strict` 必须 0 违规。
  品牌黄是全技能唯一锁定的品牌常量，两个封面模板只允许在 `:root { --yellow: #FFD400; }` 里声明一次；
  出现第二处字面量就意味着"换品牌黄会漏改"。同一条审计也已加到 zien-visual-system。
- 封面两张图都已渲染成 PNG；**1:1 方图单独排版并保留中文标题**（历史文章 1 的方图是把大图裁一刀得到的，中文标题被裁掉了）。
- 文案合规：无极限词、无承诺性表述、无联系方式，数据有来源。
- Markdown 排版稿已交付，且与公众号 HTML 版同源（同一份 md 生成，不手改两份）。

## 路由

| 要做的事 | 读哪个 |
| --- | --- |
| 起标题与标题候选包、写封面文案、做封面图 | [references/titles-and-covers.md](references/titles-and-covers.md) |
| 定结构、写正文、写导语与摘要、维护往期 | [references/writing.md](references/writing.md) |
| 配图、图注、生成图提示词、动图与体积 | [references/images.md](references/images.md) |
| 正文排版规格、平台底座事实、历史问题清单 | [references/typesetting.md](references/typesetting.md) |
| Markdown 排版稿格式、四平台差异与一稿多发顺序 | [references/platforms.md](references/platforms.md) |
| 选排版风格、轮换规则、结论卡与结构件语法 | [references/layout-styles.md](references/layout-styles.md) |
| 安静区纪律、底色边界、强调色占比 | [references/visual-design.md](references/visual-design.md) 第九节 |
| **选配色**：59 组撞色配对、实测规则、按角色配色法 | [references/pairing-library.md](references/pairing-library.md) |
| **做图文封面/配图**：图片+底色+文本三层、Z 型动线、对比度门槛、字号阶梯、叠色归一 | [references/visual-design.md](references/visual-design.md) |
| **挑可商用素材 / 选本期用图** | [assets/stock/README.md](assets/stock/README.md)、`assets/stock/CREDITS.md`、`assets/stock/manifest.json` |
| 61 篇语料清单、封面与配图谱系、逐年漂移数据 | [references/account-corpus.md](references/account-corpus.md) |
| 起稿骨架 | `assets/article-template.html`、`assets/cover-2x1.html`、`assets/cover-1x1.html` |
| 图文合成骨架 | `assets/cover-photo-2x1.html`、`assets/cover-photo-1x1.html`、`assets/content-photo.html`、`assets/diagram-template.html` |
| 可商用素材 | `assets/stock/img/`（全部可商用）＋ `CREDITS.md`（授权）＋ `manifest.json`（实测）＋ `contact-sheet.jpg`（总览）＋ `README.md`（运维手册） |
| 参考资料图 | `assets/reference-covers.jpg`（63 张封面）、`assets/reference-content-images.jpg`（55 张正文配图） |
| 工具 | `scripts/audit_article.py`（排版体检）、`scripts/md_to_wechat_html.py`（Markdown→公众号粘贴版，`--layout` 选六套版式）、`scripts/pick_layout.py`（排版风格轮换建议）、`scripts/check_titles.py`（标题候选体检）、`scripts/layout_preview.py`（六套版式预览）、`scripts/check_originality.py`（原创度检测）、`scripts/render_html.py`（HTML→PNG）、`scripts/crawl_account.py`（抓语料）、`scripts/summarize_corpus.py`（全站统计+封面拼图） |

## 与新技能协同（全局规则，用户 2026-10-08 指定）

`zien-wechat-article` 是载恩唯一的品牌资产：**品牌决策**（颜色 / 字号 / 尺寸 / 结构 / 结尾三件套 / 项目路径）一律以本文件的品牌语言契约为准。新装的技能只提供**能力**（灵感 / 初稿 / 引擎 / 风格 / 评审），不做品牌决策；两者冲突时按下面优先级裁决。

优先级（从高到低）：用户本次明确指定 ＞ 品牌语言契约 ＞ 用户提供的素材 ＞ 各技能默认 ＞ 助手推断。

| 技能 | 在载恩工作流里的角色 |
| --- | --- |
| `zien-wechat-article`（本技能） | 总控：写作、排版、封面、配图、自检、交付 |
| `zien-visual-system` | 海报、社媒图、短视频的视觉执行层 |
| `wechat-skill-radar` | GitHub 热门 Skill 选题专栏（独立流程，不混入品牌行业文章） |
| `humanizer` | 成稿去 AI 痕迹；一切写作、文案成稿前必过 |

已删除停用的技能（impeccable、guoshen、sweety-image-art-direction、article-visual-director、Phil 系等）视为永久移除，不再启用、不再引用，除非用户明确要求恢复。
