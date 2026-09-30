# zien-wechat-article

载恩商务（ZIEN）的公众号文章技能。把一篇文章从选题做到能发出去：**撰写 → 原创度自检 → 排版 → 配图 → 封面 → 自检 → 交付**。

一次成稿，四平台分发：微信公众号（正文样式生效）、知乎、百家号、今日头条（同稿分发，样式由平台渲染，跨平台的一致性由图片承担）。

规范不是通用建议，而是对账号 **61 篇文章**（2021-06 → 2025-03）的逐元素实测结果：标题句式、正文样式、63 张封面、55 张正文配图，逐年漂移的数据都在 [references/account-corpus.md](references/account-corpus.md) 里。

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
| 强调色 | 品牌蓝 `#021EAA`，全篇唯一（小标题 / 句内强调 / 往期箭头） |
| 品牌黄 | `#E8D91B`（满底）／`#F7E486 → #F2C94C`（金色罩） |
| 正文字号 | `14.5px`，行高 1.8、字距 0.02em、段距 20px |
| 深色文字 | 墨蓝 `#0B1C36`（封面）／`#1A1A1A`（正文） |
| 小字灰 | `#6B7280`，只用于图注、来源、免责声明 |
| 警示红 | `#FF2941`，只做边框或底色，不做文字色 |
| 封面尺寸 | 1276×544（2.35:1）＋ 543×544（1:1），方图单独排版 |
| 正文配图 | 1.9:1、居中、圆角 8px，每 250–350 字一张 |
| 色彩基调 | 按篇换基调，不按张换：封面每篇选一个，配图整组统一（纸白报告 / 墨蓝权威 / 品牌蓝主调）；色值只能出自品牌色域 |
| 结尾三件套 | 免责声明 → 往期推荐（5–6 条）→ 平台引导 |
| 交付格式 | 发布稿完整版 Markdown；公众号另出内联样式 HTML |
| 项目路径 | `F:\文章\<栏目>\<YYYY-MM-DD>_<主题关键词>\`，一个项目一个文件夹 |

海报、社媒图与短视频请用 `zien-visual-system`，两套技能共用同一组品牌色。

## 目录结构

```text
zien-wechat-article/
├── SKILL.md                     入口：品牌契约、项目规则、五条底线、主流程、路由表
├── references/
│   ├── titles-and-covers.md     标题公式、封面六族、封面文案与安全区
│   ├── writing.md               六类文章结构、导语、段落、结尾三件套
│   ├── images.md                配图节奏、六类图种、规格、动图与体积、提示词模板
│   ├── typesetting.md           排版规格表、平台底座事实、历史问题清单
│   ├── platforms.md             Markdown 交付格式、四平台差异、一稿多发顺序
│   └── account-corpus.md        61 篇语料清单、封面与配图谱系、逐年漂移数据
├── scripts/
│   ├── new_project.py           建项目目录（默认 F:\文章）
│   ├── md_to_wechat_html.py     Markdown 排版稿 → 公众号内联样式 HTML
│   ├── audit_article.py         排版体检（字号 / 段距 / 图片比例 / 结尾三件套）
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
# 1. 建项目
python scripts/new_project.py 香港财务报告准则HKFRS

# 2. 写完后把 Markdown 排版稿转成公众号粘贴版
python scripts/md_to_wechat_html.py 发布稿.md 公众号粘贴版.html

# 3. 体检（也可以直接传已发布文章的链接）
python scripts/audit_article.py 公众号粘贴版.html

# 4. 有参考原文时，先做原创度检测
python scripts/check_originality.py 发布稿.md 原文.txt

# 5. 出封面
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
