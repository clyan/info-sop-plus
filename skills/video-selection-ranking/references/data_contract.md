# 输入数据契约与复用指南

## 一、输入数据要求

源表需为 `.xlsx`，含一张数据表，第 1 行为表头。脚本按**列字母**定位字段，默认映射如下（换表时改 `scripts/rank.py` 顶部的 `COL` 配置）：

| 列 | 字段 | 用途 |
|---|---|---|
| A | 素材MD5示意(预览)(翻译后) | 视频直链，做成"观看视频"超链接 |
| C | 商品统一类目V2 | 按四级类目筛选 |
| D | DPA商品名称 | 商品/卖点标题，展示用 |
| G | 商品消费链路 | 分组依据（直播/小店/CID） |
| H | 视频号名称 | 展示用 |
| I | ctr(%) | 参考列，**不参与评分** |
| J | 浅层cvr(%) | 评分指标 |
| K | 3s快滑率(%) | 评分指标（反向） |
| L | 视频3秒完播率(%) | 评分指标 |
| M | 平均播放时长 | 评分指标 |

## 二、产物结构

`ranks.json`：`meta`（各链路样本数/权重/是否剔除 CVR）、`boards`（各链路排名数据）、`category`、`source`、`generated_at`、`total_with_link`、`total_uniq`。

排行榜 Excel 四张表：`直播榜` / `小店榜` / `CID榜` / `指标口径`。每行含排名、综合分、源表行号、视频号、商品、四项指标、CTR 参考、可点击"观看视频"。

## 三、执行步骤

以下命令从任意目录执行均可，用 `<skill目录>` 指代 `skills/video-selection-ranking/`（跨平台路径，Windows 用 `py -3` 代替 `python`）：

```bash
# 推荐：一键构建（rank 分析 + 引擎构建）
python <skill目录>/scripts/build_ranking.py "<源表.xlsx>" "洗发水" "洗发水类目视频排行榜.xlsx"

# 分步：步骤1 源表 → ranks.json（只读源表）
python <skill目录>/scripts/rank.py "<源表.xlsx>" "洗发水" ranks.json
# 步骤2：把 ranks.json 放到 <skill目录>/assets/ranks.json 后
node <buildxlsx.mjs 绝对路径> <skill目录>/assets/ranking_spec.mjs "洗发水类目视频排行榜.xlsx"
```

`build_ranking.py` 会自动把 ranks.json 放到 `assets/ranks.json`（spec 模板固定读这个位置），再调用引擎。若手动单独调用 spec，须先自行放置 ranks.json，否则因 `assets/ranks.json` 不存在而失败（该目录默认只有 `ranks_example.json`）。

## 四、复用指南

**换类目**：第 2 个参数改关键词即可。如 `"头皮护理"`、`"染发"`（匹配 C 列类目后缀）。

**换权重**：改 `scripts/rank.py` 顶部 `WEIGHTS` 字典，四项之和须为 1。例：更看重转化 → `{'end':0.2,'cvr':0.5,'hs':0.2,'dur':0.1}`。

**换源表字段位置**：改顶部 `COL` 字典的列字母；脚本会校验表头关键词并打印警告。

**纳入更多链路**：改 `CHAIN_ORDER`；新增链路默认走完整权重，若要剔除其 CVR，加入 `CVR_EXCLUDED_CHAINS`。

**环境依赖**：本机无 `openpyxl` 时，脚本用 Python 标准库 `zipfile` + `xml.etree` 直接解析 xlsx（已验证可行）。步骤 2 依赖建表引擎 `buildxlsx.mjs`（来自 workbuddy-sheetagent 插件）；`build_ranking.py` 优先读环境变量 `BUILDXLSX_ENGINE`，否则在 `Path.home()/.workbuddy/plugins/cache/...` 下自动搜索（Win/Mac/Linux 同构），均找不到时明确报错，不降级产出残缺文件。

**中文路径注意**：spec 模板用 `fileURLToPath(new URL('.', import.meta.url))` 定位 `ranks.json`。不要改成 `URL.pathname`——在含中文/空格的目录下它会返回 URL 编码路径，导致 `readFileSync` 打不开文件（已踩过并修复）。
