# 素材系统（assets/stock）

这个目录是载恩配图与封面的**唯一素材来源**。三件事由它保证：

1. **可商用**——每张图的授权都记录在案，且都不需要署名、没有传染性；
2. **不重复**——每张图有 64 位感知哈希，近似重复的图永远进不来；
3. **每期不同**——`usage.json` 记录每期用过哪些图，选图器从没用过的图里挑。

## 目录

```text
assets/stock/
  img/                成品图（1400px 长边、JPEG q79）——模板只用这里的图
  manifest.json       每张图的实测数据：安静区、对比度、底色建议、dHash
  sources.json        每张图的授权与出处
  usage.json          使用台账：哪一期用了哪些图
  CREDITS.md          按业务线分组的授权清单（人看）
  contact-sheet.jpg   全库总览，黄框标出脚本推荐的文字侧
  cover-previews.jpg / square-previews.jpg / content-previews.jpg  版式预览
  stocklib.py         共用库：授权策略、dHash 去重、抓取、测量
  expand_stock.py     任意主题联网检索抓取（无需密钥）
  fetch_stock.py      人工精选批次（Pexels CDN 直链）
  fetch_api.py        批量抓取（需 Pexels / Pixabay 免费密钥）
  analyze_stock.py    全库测量 + 重建 manifest / CREDITS / contact sheet
  pick_stock.py       选图器 + 使用台账
  rebuild_sources.py  从抓取日志恢复授权记录（断点续跑用）
  check_brand_tokens.py  品牌色审计：找出绕过令牌、写死的品牌色字面量
```

## 品牌黄只允许定义一次（2026-10-14）

品牌黄 `#FFD400` 是全技能**唯一锁定的品牌常量**。两个封面模板现在只在
`:root { --yellow: #FFD400; }` 里声明一次，其余 13 处 CSS 值全部走 `var(--yellow)`——
这是审计查出来的：之前它们各自写死了 7 处 / 6 处，换品牌黄必然漏改。

```bash
python assets/stock/check_brand_tokens.py            # 报告
python assets/stock/check_brand_tokens.py --strict   # 品牌黄有违规时退出码 1
```

审计分两级：

| 级别 | 内容 | `--strict` 是否失败 |
| --- | --- | --- |
| **必须修** | 品牌黄 `#FFD400` 的字面量 | **是**（唯一锁定常量，必须只定义一处） |
| 已知待办 | 品牌蓝 `#021EAA` / 墨蓝 `#0B1C36` / 正文 `#1A1A1A` / 警示红 `#FF2941` | 否（报告但不阻塞） |

两个刻意的例外（不要"修"它们）：

- `assets/article-template.html` —— 公众号正文模板**必须写内联样式**（公众号会剥掉 `<style>`），
  走 CSS 变量会直接失效，所以它的色值字面量是刻意的。
- `scripts/audit_article.py` —— 它的**职责就是拿字面量白名单比对**，换成变量就没意义了。

## 每期怎么用（五步）

```bash
cd assets/stock

# 1) 看还剩多少新图
python pick_stock.py --report

# 2) 让选图器挑一套（默认 6 张、含 1 张封面），只看不记账
python pick_stock.py --plan --n 6

# 3) 定了就记账
python pick_stock.py --commit --issue 2026-10-20_香港公司注册 --n 6

# 4) 出图：把选中的 slug 填进模板
#    --photo: url('stock/img/<slug>.jpg')   --base: 用该图的底色建议
python ../../scripts/render_html.py ../cover-photo-2x1.html out.png --width 1276 --height 544
```

第 5 步：下次写文章时 `--report` 会显示"还能撑几期"。少于 3 期就先补货。

**记账方法（2026-12-10 修订，审计 M15／C11）**：定稿后用台账 slug 并集＋各期 gen 脚本双重交叉核对＋直接写入 `usage.json` 记账。`pick_stock --commit` 只记它自己 `--plan` 选出的图，与实际用图不符（11-30 篇 plan 选 6 张、实际 7 张；12-07 篇 plan 选 7 张、留 0 张），不要只靠它记账。

选图器打分的依据是设计规则，不是随机：

| 加分项 | 为什么 |
| --- | --- |
| `scrim_alpha_needed` 为空 | 不需要遮罩＝文字直接能压，画面更干净 |
| `contrast_raw` 高 | 文字对比度余量大 |
| 构图方向匹配 | 封面要横构图，不能拿竖图硬裁 |
| `pairing_matches[0].cost` 低 | 这张图和某组配对最配，底色不用另找 |
| 同一业务线最多 2 张 | 一期里别全是一样的场景 |

## 扩充素材：三条路，按需选

### 1）任意主题，无需密钥（随时可用）

```bash
python expand_stock.py --query "customs declaration shipping documents" \
                       --role "贸易 / 报关" --slug customs-docs --count 3
python expand_stock.py --list        # 44 个预置主题
python expand_stock.py --run         # 跑完预置主题
```

走 Openverse（跨站索引 Flickr / Wikimedia / WordPress 图库），自动做授权过滤、宽度过滤、去重、入库。

抓取会**每个主题结束就写一次 `sources.json`**，所以中断不会丢记录。若仍有图片缺授权记录
（例如被强杀），用日志恢复：

```bash
python rebuild_sources.py --log <抓取日志路径> --dry-run   # 先看能恢复什么
python rebuild_sources.py --log <抓取日志路径>             # 写回 sources.json
```

**加快大批量抓取**：可以开两个进程分段跑（各自写自己的日志），跑完用
`rebuild_sources.py` 依次吃两份日志补齐授权记录；两份日志之间的重复图会被
`analyze_stock.py` 的全库比对揪出来，删掉后进的那张即可。

```bash
python expand_stock.py --run --from 1  --to 22 > log-a.txt
python expand_stock.py --run --from 23 --to 44 > log-b.txt
```

### 2）批量，需要免费密钥（推荐补货时用）

```bash
python fetch_api.py --status         # 看有没有配密钥
setx PEXELS_API_KEY "你的key"        # https://www.pexels.com/api/  免费 5000 次/小时
python fetch_api.py --run --per-topic 6
```

### 3）人工精选批次

在 `fetch_stock.py` 的 `SET` 里加一行（`slug, 用途, 授权, 来源, [url...]`）再跑 `python fetch_stock.py --run`。
Pexels 的检索页禁止脚本访问，但 CDN 直链开放，所以先用网页检索找到数字 id，再拼直链。

### 加完图之后

```bash
python analyze_stock.py     # 重测全库，重建 manifest / CREDITS / contact-sheet
```

## 授权策略

| 授权 | 允许 | 需要署名 | 传染性 | 库里张数 |
| --- | --- | --- | --- | --- |
| **ISO Republic（CC0）** | ✓ 商用 | 不需要 | 无 | 41 |
| **Pexels License** | ✓ 商用 | 不需要 | 无 | 31 |
| Pixabay License | ✓ 商用 | 不需要 | 无 | 0 |
| CC0 / Public Domain（Wikimedia·Flickr 等） | ✓ 商用 | 不需要 | 无 | 41 ＋ PDM 2 |
| CC BY | ✓ 商用 | **需要**（图注里带一行出处） | 无 | 43 |
| **CC BY-SA** | ✗ **禁用** | — | **有** | 0 |
| CC BY-NC / ND | ✗ 禁用 | — | — | 0 |

**为什么连 CC BY-SA 这种"自由"授权也禁用**：在照片上叠字、调色属于**演绎作品**，
CC BY-SA 要求演绎作品也以 CC BY-SA 发布——等于要求载恩的封面放弃版权。
这跟品牌资产直接冲突，所以再好看也不用。

**CC BY 的使用规矩**：可以用，但**图注里必须带一行出处**（`图片来源：<作者> / CC BY`）。
`pick_stock.py` 会给这类图打 `** 需在图注署名（CC BY）**` 标记，并在打分时降权——
所以默认挑出来的一套通常全是免署名的，只有免署名图不够时才会带上一两张 CC BY。

## 素材源实测结论

| 源 | 能不能自动化抓 | 最高分辨率 | 结论 |
| --- | --- | --- | --- |
| **ISO Republic** | ✓ `?s=` 搜索可爬 | **~2000px** | **首选**。CC0、免署名、分辨率够做满幅封面 |
| Wikimedia Commons | ✓ 官方 API | 4000px+ | 香港地标／基建／码头／机场很好用；现代商务题材偏少（多为历史档案） |
| Openverse | ✓ API（有限流） | 多为 **1024px** | 覆盖面最广的授权索引；匿名 `page_size` 上限 20，突发会被 Cloudflare 拦 |
| Pexels | 只能靠 id 拼 CDN 直链 | 1800px | 画质最好，但**检索页 403**，且 **API 已停止接受新申请** |
| Pixabay | 只能靠 id 拼 CDN 直链 | 1280px | CDN 可用；检索页 403；API 需密钥 |
| Unsplash | ✗ | — | 站点挂了 Anubis 反爬，页面与 napi 全 401；`source.unsplash.com` 已停（503）。只有 `images.unsplash.com` 图床能取，但拿不到图 id |
| Kaboompics | ✗ | — | 首页与画廊都 403 |
| StockSnap | ✗ | — | 曾返回 200，随后 SSL 直接断连，不稳定 |

## 分辨率分级

实测发现授权干净的图池有一个硬限制：

- Openverse 里绝大多数图**长边只有 1024px**（那是 Flickr / Wikimedia 的标准"large"派生尺寸，不是原图）；
- 只有 Wikimedia Commons 的原图会到 4000px+；
- Pexels CDN 直链可以拿到 1800px。

所以库里按用途分级，而不是按尺寸一刀切：

| 用途 | 需要的宽度 | 说明 |
| --- | --- | --- |
| 封面 1276×544 | ≥1280 | 低于这个数放大发虚 |
| 正文配图 1080×568 | ≥1024 | 照片只占画面一部分，1024 够用 |

`manifest.json` 的 `out_size` 就是实际宽度，选图时对一下。

## 去重怎么做的

`stocklib.dhash()` 把每张图压成 64 位差值哈希（对缩放、重压缩、轻微裁切都稳定）。
`DUP_TOL = 6`，也就是 Hamming 距离 ≤6 视为同一张。两道关卡：

1. **入库时**：抓取脚本对新图算哈希，跟全库比，重复的直接删除不入库；
2. **体检时**：`analyze_stock.py` 再全库两两比对，把漏网的 `duplicate_of` 标出来。

## 已知限制（实测，别踩）

抓取脚本已按这些限制做了处理（限流退避、查询降级、相关性过滤、来源自动回退），
但换新源时要知道边界在哪：

| 源 | 情况 |
| --- | --- |
| Unsplash | 站点挂了 Anubis 反爬，页面与 napi 全 401；`source.unsplash.com` 已停（503）。**不可用** |
| Pexels | 检索页 403，且 **API 已停止接受新申请**；只能靠人工检索到的数字 id 拼 CDN 直链 |
| Pixabay | 检索页 403；CDN 直链可用（需先拿到 id）；API 需密钥 |
| ISO Republic | 可用；但 WordPress 搜索是严格 AND，多词查询常返回 0 —— 脚本会自动降级到 2 词／最长词再试 |
| Openverse | 匿名 `page_size` ≤20（超了报 401），突发请求被 Cloudflare 拦（429，返回 HTML 挑战页）；已内置退避与 11 秒节流 |
| StockSnap | 曾可访问，随后 SSL 直接断连；**不稳定** |
| Wikimedia Commons | 稳定，但现代商务题材偏少（结果多为历史档案）；香港地标/基建/码头/机场很好用 |
| Kaboompics | 首页与画廊都 403；**不可用** |

**相关性要人工过一眼**：关键词检索会带回语义跑偏的图（例如用 `accounting` 搜到
「IBM 403 Accounting Machine」这种历史计算机）。`contact-sheet.jpg` 就是为此准备的——
出图前扫一遍总览，把跑偏的图从 `img/` 删掉并重跑 `analyze_stock.py` 即可。

## 色彩体系：43 组撞色配对（2026-10-15）

素材库的配色建议不再来自旧的 60 套色卡，而是来自 **59 组撞色配对**
（`assets/inspiration/pairings.json`，规则见 `references/pairing-library.md`）。

每张图的 `manifest.json` 里多了一个字段：

| 字段 | 含义 |
| --- | --- |
| `pairing_matches[0].no` | 最贴的配对编号（P1–P43） |
| `pairing_matches[0].base` | **底色**——直接填进模板的 `--base` |
| `pairing_matches[0].main` | **主色**——主视觉卡 / 图形主体用它 |
| `pairing_matches[0].kind` | 关系类型：互补色 / 对比色 / 中差色 / 邻近色 / 同类色 |
| `pairing_matches[0].d_hue` | 色相差（实测中位 112°，强撞色都在 100° 以上） |
| `pairing_matches[0].cost` | 越低越贴（脚本把图的 dominant colours 与该配对两色逐色比过） |

**用法**：整批内容只选一组配对（取第一张的建议即可），底色 = `base`、主色 = `main`；
品牌黄 `#FFD400` 另外单独放一处，面积 3–10%。

重新计算：`cd assets/stock && python analyze_stock.py`
