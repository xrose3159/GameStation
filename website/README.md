# GameStation project website

采用游戏主题视觉、分别介绍 Benchmark 与 Harness 的独立静态项目网站。英文正文，已列出八位作者、五个机构、共同第一作者和共同通讯作者。不需要 Node.js、数据库或构建步骤。

## 本地预览

解压后，直接用浏览器打开 `index.html`。排行榜、筛选和轨迹交互均可离线使用，页面不依赖第三方脚本、字体或 CDN。

也可以在此目录运行：

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

然后访问 <http://127.0.0.1:8765/>，结束时按 Ctrl+C。

## 部署到 GitHub Pages

1. 创建 GitHub 仓库，将**本目录中的文件**放到仓库根目录，确保 `index.html` 位于根目录，并保留隐藏目录 `.github/` 与文件 `.nojekyll`。论文 PDF 超过 GitHub 网页单文件上传限制，建议用 Git 或 GitHub Desktop 提交整个目录。
2. 在仓库 **Settings → Pages → Build and deployment → Source** 中选择 **GitHub Actions**。
3. 将文件提交到 `main` 分支；如果已提交，在 **Actions → Deploy GitHub Pages → Run workflow** 手动运行。
4. 运行成功后，Pages 设置页和部署任务会给出网址，通常为 `https://用户名.github.io/仓库名/`。

工作流位于 `.github/workflows/deploy.yml`。默认分支不是 `main` 时，修改其中的 `branches`。本网站使用相对路径，支持项目仓库子路径。项目仓库为 https://github.com/xrose3159/GameStation ，网站源文件位于仓库 `website/` 目录，仓库发布工作流为 `.github/workflows/pages.yml`。该工作流将 `website/` 发布到 https://xrose3159.github.io/GameStation/ 。此独立部署包仍可按上面的根目录方式使用。

部署方法依据 [GitHub 官方文档](https://docs.github.com/en/get-started/start-your-journey/deploying-your-website-automatically)。

## 修改内容

| 文件 | 用途 |
| --- | --- |
| `index.html` | 页面结构、正文和资源链接 |
| `styles.css` | 字体、色彩、排版和移动端样式 |
| `app.js` | 排行榜、任务筛选和截图放大 |
| `case-player.js` | 案例选择、逐帧播放、步骤跳转和分享链接 |
| `episodes.js` | 九款游戏、18 条轨迹的展示索引 |
| `data/episodes/` | 按需加载的轨迹数据和可下载 JSON |
| `config.js` | 作者纯文本覆盖选项与未来代码仓库地址 |
| `data/benchmark.json` | 可下载的任务、成绩和案例数据 |
| `data.js` | 浏览器使用的数据副本，支持直接打开 HTML |
| `assets/paper.pdf` | 合并正文和附录后的完整论文 |
| `assets/cases/` | 论文案例中选取的 48 帧截图 |
| `assets/episodes/` | 新案例的全部 10,643 帧截图 |
| `assets/gamestation-overview.webp` | 当前论文总览图，对应源文件 GameStation1.pdf |

顶部 Code 按钮已显示 GitHub 图标；尚无仓库地址时标记为不可用。准备好仓库后，在 `config.js` 中填写 `repositoryUrl` 即可启用。Paper 仍打开本地论文 PDF，Data 仍下载 JSON，分别使用 arXiv 与 Hugging Face 图标。

作者、机构和共同贡献标记在 `index.html` 的 `author-block` 中维护。`config.js` 的 `authors` 默认为空，以保留这段带上标的排版。Logo 使用 `assets/gamestation-logo.png`，也作为浏览器图标。

修改 JSON 数据后，用下面命令同步浏览器数据：

```sh
python3 - <<'PY'
import json
from pathlib import Path
data = json.loads(Path('data/benchmark.json').read_text())
Path('data.js').write_text('window.GAMESTATION = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
PY
```

## 内容与数据范围

- 数据和图片来自提供的 GameStation 论文源文件：130 个任务、9 款游戏、4 个能力维度、12 个模型、NAL/GSH 两种设置。
- 排行榜提供 TP / TC 切换、按列排序及 NAL/GSH 成绩对比。它展示论文报告结果，不会自动接收新提交。
- 任务目录支持能力、游戏、关键词筛选与分页；JSON 中保留动作、游戏时间、墙钟时间预算。
- 案例区使用 `gamestation-cases-20261202` 提供的 18 条记录，覆盖九款游戏，每款两条。保留全部 10,643 帧，可播放、调速、拖动时间轴、跳转工具步骤、放大截图和下载 JSON。轨迹按需加载。
- 播放的是导出的连续截图，不是实时视频。记忆与检查等无新截图的步骤仍可查看，页面明确标注沿用的画面；模型原话、工具输入与响应来自导出记录，其中输入或响应可能已被源文件截断。
- 首页展示九款游戏的慢速循环 WebP 动图，桌面为三列网格；点击可跳转到对应案例。预览约每 0.5 秒换帧（Baba 为 0.7 秒），遵循减少动态效果偏好，离开视口后停止。
- 修改案例数据时，同时更新对应的 `data/episodes/ID.json` 和 `ID.js`（后者给 `window.GAMESTATION_EPISODES[ID]` 赋值），并更新 `episodes.js` 与 `data/episodes/index.json` 的索引。
- 图表中的差值由显示的一位小数计算。VISTA 对照效率倍率来自论文未四舍五入的汇总值，代表进展相对输出 token 的效率，不是执行速度。
- PDF 已同步为当前的正文、参考文献、附录合并版本，使用正式作者署名。

网站代码与部署文件已包含在本包中；benchmark 运行框架的源码不在本包内。

案例分数统一为论文定义的 TP（0–100），完成状态采用论文 TC 判据。展示的是各条轨迹的单次运行结果，不是论文表格的三次均值。赛车使用路线覆盖率；osu!mania 使用完整谱面准确率。逐步原始记录保留在下载 JSON 中。

首页五个数据框来自论文：130 个任务、9 款游戏、4 个能力维度，以及评测轨迹中位 298 次、最多 3,541 次决策。动画位于 `assets/previews/`，保留原始画面，仅放慢播放时间。

页面顺序：Benchmark → Harness → Evaluation results → Case studies。排行榜、NAL/GSH 对比、VISTA 对照及性能/输出成本图集中在评测区。无独立 TC/TP 解释卡片。

页面保留论文图 1–5，支持打开原始 PDF 或完整分辨率图片。四幅论文案例图展示区已移除，九款游戏的 18 条交互录制继续保留。原始配图资源仍存于 `assets/paper-figures/`，来源清单为 `data/paper-figures.json`。

注意：论文原图 1 将组合执行与感知运动控制的任务数写反。网页任务数据保持 30 / 28；图注指出原图问题，未修改论文源图。

案例选择器使用九张带游戏标识的卡片。八款游戏的封面来自官方 Steam 商店，osu! 标识来自官方站点；素材来源记录在 `assets/game-marks/sources.json`。游戏名称、商标及宣传素材属于各自权利人。网站不依赖远程素材加载。

`theme.css` 管理主题、配图和卡片样式，`harness.js` 管理机制选项卡与键盘切换。两者及新增静态素材均包含在 GitHub Pages 工作流中。

页面已移除联系邮箱与底部作者署名，保留首页作者及机构信息。

Benchmark 概览精简为五项数字后直接展示游戏分类图，移除重复的四组文字介绍卡片及图下重复标题。

资源按钮图标位于 `assets/resource-icons/`：GitHub 与 arXiv 图标取自 Simple Icons，Hugging Face 图标取自其官方网站。页面已移除底部资源链接和录制数量说明。

页面底部新增 Community 区域，包含空白 BibTeX 预留框及贡献说明；不含微信或二维码；社区联系邮箱为 xiaoranshang@mail.ustc.edu.cn。引用内容之后填写在 `index.html` 的 `#bibtex` 元素内。

任务浏览区改为能力筛选、游戏列表和任务卡片，支持搜索、分页、任务 ID 与完整时间预算查看。`quests.css` 管理任务面板与像素图标样式。图标来自 [Pixelarticons](https://pixelarticons.com/) 免费开源集合 2.4.2，由 Gerrit Halfmann 创作；原始 SVG、来源及 MIT 许可保存在 `assets/pixel-icons/`，部署时不依赖外部图标服务。
