# AI 无关 · 钩子复刻结构化协议与双模型接力模板（HookReplicationSpec v1.0）

> **设计目标**：让「分析原视频脚本的 AI（模型 A）」与「编译提示词 / 生成钩子视频的 AI（模型 B）」**完全解耦、双向 AI 无关**。  
> 无论前端分析用的是哪家大模型，后端生成使用的是哪款视频模型（豆包、即梦、可灵、Veo、Sora、Runway、通义万相等），**只要围绕本协议的「结构化提示词」交接**，模型 B 即使从未看过原视频，也能稳定复刻出视觉一致（"长得差不多"）的钩子片段，并同步交付给剪辑可直接拼接的脚本。

---

## 一、双模型解耦流水线（全链路 AI 无关）

```text
[输入] 原视频 / 加密关键帧 / 口播时间戳 / 本品资产卡（品名·包装实拍图·卖点·合规口径）
   │
   ▼  模型 A（任意多模态分析 AI）
   │  使用「元提示词 A」逆向拆解
   ├──► 核心交付 1：hook_spec.json（本协议定义的结构化复刻数据包，100% AI 无关）
   └──► 核心交付 2：从 JSON 导出的剪辑衔接 Excel（钩子片段裁剪表 + 配音/花字/贴片 + 正文脚本衔接点）
   │
   ▼  模型 B（任意提示词编译 AI 或直接给视频生成模型）
   │  读取 hook_spec.json（无需再看原片），使用「元提示词 B」编译
   └──► 逐镜头输出首帧提示词与图生视频提示词，按实际素材补充参考输入
```

- `30_素材库/品牌资产/` — **通用资产库**（产品实拍图、我方代言人图与授权口径、`00_品牌视觉卡.md`、剪辑通用贴片），所有视频共用
- `30_素材库/视频项目/<V|C><NNN>_<商品>_<链路>/40_提示词/` — **单条视频/单个链接专用目录**：
  - `hook_spec.json` — 结构化复刻数据包（跨模型传输与二次编译的唯一事实源；只放槽位字段，不落成文 prompt）
  - `hook_prompt.md` — 结构化分栏提示词 + 首帧与图生视频提示词（成文可执行词的唯一载体；每镜 Step1/Step2 独立成块，不另导独立 `.txt` 副本）
  - `钩子剪辑衔接单.xlsx` — 从 `hook_spec.json` 导出的剪辑交付文件
  - `hook_firstframe.png` / `hook_grid.png` / `hook_firstframe_clean.png` — 该条视频的原片首帧、高频联系表与换好本品/代言人后的锁定首帧图

---

## 二、结构化数据包规范（`hook_spec.json` Schema v1.0）

> 每个字段都用于锁定「为什么原片长得那样、怎么换成本品而不假、不同模型怎么稳定还原、剪辑怎么接」，缺一不可。

```json
{
  "schema_version": "1.0",
  "meta": {
    "project_id": "V005",
    "category": "防脱洗发水",
    "category_tags": ["hair_anti_loss"],
    "channel_key": "live",
    "platform": "视频号",
    "hook_type": "视觉冲击 | 利益直给 | 恐惧冲突 | 反常识 | 权威科普 | 反向筛选 | 拟人剧情",
    "hook_duration_sec": 5,
    "duration_boundary_basis": "口播语义完整句落点为主，第一次场景大切换校验为辅",
    "aspect_ratio": "9:16",
    "visual_style_mode": "手机原生UGC实拍 | 半棚拍口播 | 实拍+写实CG混剪 | 纯AI拟人荒诞",
    "ai_realism_target": "保留真实皮肤纹理与生活杂物，严禁韩系磨皮/塑料AI精修感",
    "target_generator": "generic"
  },
  "brand_product_anchor": {
    "product_name": "三个魔发匠防脱洗发水",
    "competitor_detected_internal_only": "仅用于识别原片需抹除/替换的对象，严禁写入生成提示词",
    "packaging_visual_dna": "米黄色/奶茶色磨砂圆肩按压瓶，白色按压泵头；挤出金黄琥珀色半透明粘稠精华乳液；揉搓产生细密绵实白色泡沫（不要求AI生成瓶身小字，文字由换品首帧图或剪辑后期贴合；未给素材时填 [待补:本品瓶身外观与液体描述]）",
    "product_forms": {
      "display_bottle": "台面/陈列展示用本品瓶，严格按 packaging_visual_dna 还原",
      "handheld_prop": "手持动作道具瓶/小容器；形态需人工确认（是泵头瓶缩小版，还是独立小试剂瓶道具），未确认前填 [待补:手持道具形态]，不让模型自行补瓶型"
    },
    "spokesperson_name": "田亮（以实际品牌视觉卡为准；未定填 [待补:我方代言人姓名]）",
    "spokesperson_visual_dna": "我方代言人外貌特征、常见穿搭与形象描述（见 30_素材库/品牌资产/00_品牌视觉卡.md；未给时填 [待补:我方代言人外貌穿搭]）",
    "spokesperson_ai_allowed": false,
    "spokesperson_ai_note": "true=合同授权允许AI生成代言人动作并传入[REF_SPOKESPERSON]；false=合同未授权或平台拦截明星脸，主镜改用素人平替/实拍切片，代言人仅以贴片或实拍切入",
    "core_selling_points_visual": [
      "金黄精华流动性与拉丝粘稠感",
      "绵密泡沫包裹黑发与头皮",
      "洗后发根蓬松、黑长直顺滑光泽"
    ],
    "compliance_redlines": [
      "禁止出现医疗白大褂/三甲医院招牌（无授权必拒审）",
      "禁止出现恐怖密集头螨、流脓溃烂头皮或过度裸露洗浴画面（仅限肩颈以上）",
      "禁止在AI画面内直接生成「生发/根治/第一/100%」等文字",
      "视频号叠加免责声明与产品角标全部剥离到剪辑后期，不进AI提示词"
    ]
  },
  "asset_bindings": {
    "status": "ready | partial_pending",
    "product_ref": {
      "slot": "[REF_PRODUCT]",
      "status": "bound | pending_placeholder",
      "file_path": "30_素材库/品牌资产/10_产品图/...（未给图时填 null）",
      "fallback_text_anchor": "未给图时保留的品牌视觉描述或 [待补:本品实拍瓶身图]"
    },
    "spokesperson_ref": {
      "slot": "[REF_SPOKESPERSON]",
      "status": "not_needed | bound | pending_placeholder",
      "file_path": null,
      "fallback_text_anchor": "若原片含代言人且我方素材未给齐，暂留 [待补:我方代言人图或确认改素人]"
    }
  },
  "visual_dna": {
    "camera_and_optics": {
      "device_feel": "智能手机后置随拍 / 前置自拍 / 固定支架实拍",
      "focal_length_eq": "28mm广角微畸变 | 35mm日常人眼 | 50mm半身 | 85mm特写",
      "depth_of_field": "浅景深背景虚化 | 中等景深环境可辨",
      "shake_level": "轻微手持呼吸微晃 | 三脚架绝对稳定"
    },
    "lighting_and_color": {
      "key_light": "光源位置与性质（如：浴室冷白顶灯直射 / 客厅左侧自然窗光 / 阳光树影斑驳）",
      "color_temp": "暖黄生活光 3500K | 日光自然白 5500K | 冷白实验室/浴室光 6200K",
      "color_contrast": "高对比实拍 / 日常低饱和真实影调",
      "skin_and_hair_texture": "可见真实毛孔、轻度头皮油光与发丝碎发，禁止光滑塑料磨皮"
    },
    "environment_anchor": {
      "setting": "具体空间（如：普通家庭浴室洗手台 / 居家餐桌 / 阳光街边人行道）",
      "surfaces": "台面与墙面材质颜色（如：米白哑光瓷砖、原木色桌面）",
      "clutter_props": "增加真实感的生活化小物件（如：洗漱杯、毛巾、金属水龙头、水渍）"
    },
    "subjects": [
      {
        "subject_id": "sub_01",
        "role": "女主 | 男主 | 拟人角色 | 手部特写模特",
        "gender_age": "如：28-32岁中国女性",
        "face_and_expression": "脸型轮廓、妆感（素颜/淡妆）、核心情绪变化",
        "hair_and_scalp_dna": "【防脱关键】发色、长度、发量状态（如：黑长直柔顺亮泽 / 头顶发缝偏宽微泛油光 / 湿发贴头皮带水珠）",
        "wardrobe": "具体服装颜色、领型、材质（如：黑色短袖T恤斜挎黑包 / 灰色针织衫）",
        "held_props": "手持道具（如：本品洗发水瓶 / 手机支架 / 梳子）",
        "copyright_risk_flag": false,
        "spokesperson_policy": "not_applicable | strip_overlay_to_editor | replace_with_our_spokesperson | replace_with_lookalike_and_editor_cut",
        "copyright_risk_note": "若原片首帧主人物是竞品代言人/公众人物，copyright_risk_flag 必置 true 绝不沿用原脸：有授权且不过风控时选 replace_with_our_spokesperson（用[REF_SPOKESPERSON]替换），未授权AI改脸或平台拦截时选 replace_with_lookalike_and_editor_cut（主镜素人平替+剪辑接入我方代言人实拍/贴片）；仅角标出现时选 strip_overlay_to_editor"
      }
    ]
  },
  "post_production_strip": {
    "description": "以下元素原片里有，但 AI 生图/生视频阶段必须100%剥离，全部交由剪辑后期添加",
    "top_disclaimer_bar": "如：视频仅作为广告创意 / 非医疗 / 使用效果因人而异 / AI辅助生成",
    "bottom_brand_overlay": "如：底部代言人小头像 + 产品信息条 + 右下角产品PNG抠图",
    "burned_in_subtitles": "屏幕中下白字黑边动态字幕 / 黄色重点花字",
    "pip_windows": "画中画小窗（如医生/专家口播框）"
  },
  "shots": [
    {
      "shot_id": "S01",
      "orig_time_range": "00:00.0-00:01.8",
      "orig_duration_sec": 1.8,
      "ai_gen_duration_sec": 4,
      "editor_use_range": "00:00.4-00:02.0",
      "editor_media_path": "50_生成视频/S01.mp4（待确认时填 null）",
      "editor_visual_note": "剪辑要保留的画面动作",
      "editor_speed": "1.15x",
      "generation_mode": "I2V_原图去字换品首帧 | I2V_文生干净首帧 | I2V_承接上镜尾帧 | MultiModal_多参考输入 | T2V_纯文生兜底",
      "handoff_frame_status": "ready | pending（仅承接上镜尾帧时填：ready=上段成片已出并抽好尾帧；pending=尾帧未就位，本轮兜底用原片帧首帧，不算真承接）",
      "shot_size": "全景 | 中景 | 近景 | 特写 | 微距特写",
      "camera_angle": "平视 | 俯拍45度 | 低角度微仰 | 过肩视角",
      "camera_movement": "【仅选1个主运镜】固定机位微晃 | 缓慢推进(Dolly In) | 缓慢拉远(Dolly Out) | 水平跟拍(Tracking) | 环绕(Orbit)",
      "cut_trigger": "切镜动因（如：挥手动作最高点硬切下一镜产品特写）",
      "first_frame_spec": {
        "source_frame_ref": "hook_frames/h_001.png（若无则写无）",
        "grid_composition": "九宫格站位与占屏比（如：人物居画面正中偏下，占屏高60%，上方留40%天空背景）",
        "subject_pose_and_gaze": "起手瞬间的身体朝向、手部动作位置、视线方向",
        "edit_operations_to_clean_frame": "抹除底部代言人条/字幕/顶部免责字；若含产品瓶则替换为本品米黄色磨砂按压瓶"
      },
      "motion_timeline": [
        {
          "t_range": "0.0s-1.2s",
          "phase": "起手",
          "physical_action": "具体肢体/手部/物体起始动作",
          "micro_expression": "面部微表情变化",
          "hair_or_liquid_physics": "头发飘动/液体流动/泡沫蔓延/水滴物理细节"
        },
        {
          "t_range": "1.2s-2.8s",
          "phase": "峰值",
          "physical_action": "动作幅度最大或情绪/卖点爆发瞬间",
          "micro_expression": "...",
          "hair_or_liquid_physics": "..."
        },
        {
          "t_range": "2.8s-4.0s",
          "phase": "定格",
          "physical_action": "动作收敛定格或留出剪辑切换余量",
          "micro_expression": "...",
          "hair_or_liquid_physics": "..."
        }
      ],
      "state_transitions": "纯视觉镜头写死状态切换时点：如气泡出现/水汽升起/角色颜色金→橙红发生在第几秒；相邻镜头的环境状态不得互相串场；无状态变化填 null",
      "in_scene_text": null,
      "audio_and_dialogue": {
        "audio_mode": "静音纯画面+后期配音 | 剧情口型参考+后期对口型 | 音频节奏驱动 | 纯视觉无口播",
        "speaker_id": "画外音_女 | sub_01 | 拟人角色 | null",
        "dialogue_text": "若有口播填本品口径台词原文；无口播填 null",
        "char_count": 11,
        "max_safe_chars_at_5cps": 20,
        "voice_style": "干脆利落、带劝告/反问语气、信息流1.15x快节奏（无口播填 null）"
      },
      "negative_constraints": [
        "画面叠加字幕",
        "底部人物角标与广告牌",
        "顶部免责文字条",
        "多手指畸形",
        "瓶身文字乱码",
        "塑料磨皮假脸",
        "张嘴说话口型、嘴唇开合念词（Mode A 静音镜头必加）"
      ]
    }
  ],
  "editor_handoff": {
    "hook_to_body_splice_rule": "第X秒由[AI钩子末镜]硬切入[实拍正文段02]，建议声音先行（J-cut 提前0.3秒进入下一句痛点口播）",
    "subtitle_and_overlay_plan": [
      {
        "t_range": "00:00.0-00:02.0",
        "subtitle_text": "女人不把头洗干净是没有气质的",
        "highlight_words": ["洗干净", "气质"],
        "合规花字替换": "无（合规词）",
        "overlay_assets": "顶部免责小字条 + 底部代言人/国妆特字条 + 右下角产品贴图"
      }
    ],
    "voiceover_summary": "若有口播则列出本品口径逐句口播文本及角色/语速说明；纯视觉无口播时填 null（不提供 BGM 与音效）"
  }
}
```

---

### meta 字段补充说明

- `category_tags[]`：类目标签字典见 `../references/category/README.md`（`hair_anti_loss` / `hair_dandruff` / `hair_oil_control` / `hair_herbal` / `hair_dye` / `oral_care` / `generic_personal_care`）；一条商品可命中多个，Stage 2 按标签挂对应类目 overlay。
- `channel_key`：`live` / `shop` / `cid`，字典见 `../references/channel/README.md`；决定链路节奏与口播口径。
- `category`：自由文本类目名（如「防脱洗发水」），仅作人读备注；机器归类以 `category_tags` 为准。
- `audio_and_dialogue.char_count`：本镜台词/画外音实际字数；`max_safe_chars_at_5cps`：按 `5字/秒 × ai_gen_duration_sec` 估算的本镜字数上限（4s 镜 ≈ 20、5s 镜 ≈ 25），Mode A 静音镜人物不念词、该上限仅约束后期画外音的单镜承载量；超字必须拆句或改 Mode A，不得压进同一镜。

## 三、可直接复制给任意 AI 的三段元提示词（全模型无关 · 支持缺料先出稿 + 后续回填）

> - 当「分析脚本的模型」和「生成提示词 / 生成视频的模型」是两个不同的 AI 时，分别复制 **元提示词 A** 和 **元提示词 B**；
> - **当生成前还没拿到产品图/代言人图时**，照常跑 A→B 先出带 `[待补:...]` 占位符的骨架稿；等素材放好后，无需重看原片，直接用 **元提示词 C** 一键回填定稿（也可以自己按占位符人工补填）。

### 元提示词 A · 给【分析拆解模型（模型 A）】使用

```markdown
你是一位专攻【信息流带货短视频】的金牌编导兼分镜导演；本次商品类目与链路以输入信息和 `category_tags` / `channel_key` 为准。
现在请分析我提供给你的【参考视频/逐帧联系表/口播转写】以及【本品物料信息】，产出两份模型无关的标准交付物：
1. 给下游提示词AI或视频生成模型读取的**结构化复刻数据包（HookReplicationSpec JSON）**；
2. 直接交给剪辑团队使用的**钩子衔接与后期包装交付单**。

【你必须遵守的 8 条工作铁律】
1. **真实画面为准**：只依据参考视频或抽帧图片中肉眼可见的真实画面拆解，绝不凭口播猜测画面。
2. **钩子边界判定**：以「口播语义完整留人句说完的那一秒」为主依据，第一次大场景切镜校验为辅；若为纯视觉无口播钩子，取核心视觉动作完成定格的那一秒（一般 2–4s）。不要反问我。
3. **剥离后期叠加层**：原片里的屏幕动态字幕、花字、顶部免责声明条、底部代言人/产品角标、画中画小窗，一律列入 `post_production_strip` 交给剪辑后期加，**绝对不能写进 AI 画面提示词里**；但剧情道具本身上的手写字（如白板症状词）须保留在 `in_scene_text`。
4. **7 维视觉 DNA 锁定（保证复刻"长得差不多"）**：必须写清摄影设备感（如手机原生 UGC 随拍 vs 实拍+CG）、等效焦段、景深、光源方向与色温、环境材质与生活化杂物、人物五官穿搭、以及**品类核心视觉状态**（发丝/头皮/膏体/泡沫/牙齿等，按 `category_tags` 取对应类目 overlay 的质感词库）；明确禁止韩系磨皮与塑料 AI 假脸。
5. **单镜头 ≤ 5 秒切分**：如果原钩子前几秒包含多次场景切换（快闪混剪），必须按每一次镜头切换拆成独立的 `S01 / S02 / S03...`，每条 `ai_gen_duration_sec` 设为 4 或 5 秒，并标明剪辑实际截取的 `editor_use_range` 和倍速。
6. **两步法复刻与代言人替换铁律**：
   - 默认首选 `I2V_原图去字换品首帧`（先生成干净无字且换好本品的首帧图，再图生视频）。
   - **首帧含代言人/明星脸时必须替换，绝不沿用竞品脸**：① 若仅是角落/底部头像贴片 → `strip_overlay_to_editor`（抹除贴片交剪辑贴我方代言人）；② 若主人物是竞品代言人 → `copyright_risk_flag` 置 `true`：当品牌卡 `spokesperson_ai_allowed=true` 且有可用参考照时选 `replace_with_our_spokesperson`（引用 `[REF_SPOKESPERSON]` 换为我方代言人），若未授权 AI 改造或模型拦截明星脸则选 `replace_with_lookalike_and_editor_cut`（用符合镜头角色的普通演员生成主镜，再由剪辑贴/切入我方代言人实拍素材）。
7. **本品直出与合规红线**：画面中的竞品包装和台词中的竞品名，直接替换为我提供的【本品名称与包装视觉描述】，不留竞品名。区分两种瓶型：台面陈列瓶按包装 DNA 还原；**手持动作道具瓶形态未确认前填 `[待补:手持道具形态]`，不让模型自行补瓶型**。通用禁令：白大褂医生、医院招牌、医疗疗效特效、肩颈以下裸露画面；类目专属病灶/功效禁令见对应 `category/<key>.md` 合规红线节，按 `category_tags` 执行。
8. **音画分离与极简音频口径**：**不提供 BGM 也不编造音效**；有口播就按本品口径提供逐句口播并标明 `audio_mode`（画外音优先选「静音纯画面+后期配音」，剧情人物开口说话时按 `5字/秒` 核算 `char_count` 并区分说话人），纯视觉无口播钩子直接标「无口播」。
9. **缺料预留占位（绝不瞎编也不卡流程）**：若生成时我方产品图、瓶身描述或代言人信息暂未提供，**不要停下来等待，也绝不编造虚假包装细节**；在 `asset_bindings` 标记 `partial_pending`，并在提示词对应位置保留统一占位符（如 `[待补:本品包装描述/实拍图]`、`[待补:我方代言人参考图或确认改素人]`），同时在交付物顶部列出「待补素材清单」，方便后续人工或 AI 补填。

【输入信息】
- 本品名称：<填写，默认：三个魔发匠防脱洗发水>
- 本品包装视觉锚点 & 我方代言人视觉描述/AI授权口径：<读取 30_素材库/品牌资产/00_品牌视觉卡.md，或当次填写>
- 本品台词口径/禁忌：<填写，如：可直接说防脱；结尾导流不变；禁医疗词>
- 参考素材：<粘贴视频/抽帧图组/带时间戳口播>

【输出格式】
严格输出符合 `HookReplicationSpec v1.0` 的完整 JSON 代码块（`target_generator` 填 `"generic"`，字段齐全、枚举规范）。`meta.category_tags` 按商品名/账号名关键词归类（字典见 `references/category/README.md`，未命中填 `["generic_personal_care"]`）；`meta.channel_key` 按链路填 `live` / `shop` / `cid`。
将交给剪辑的内容写入 shots 和 editor_handoff。逐镜填写素材路径、原片时间、素材入出点与倍速、画面要点、口播和切镜说明。字幕与贴片按成片时间填写，贴片写明文件路径和放置位置。用导出脚本从该 JSON 生成《钩子剪辑衔接单.xlsx》。
```

---

### 元提示词 B · 给【提示词编译 / 下游生成模型（模型 B）】使用

```markdown
你是一位精通跨平台 AI 视频生成（图生视频 I2V / 多参考输入 / 文生视频 T2V）的结构化视觉提示词工程师。
下面我会给你一份由分析模型产出的【HookReplicationSpec 结构化数据包】（JSON），请你**在不看原视频的前提下**，严格把每一个镜头编译成**通用、高保真、AI 无关**的结构化提示词执行包。

【你必须遵守的 7 条编译铁律】
1. **严禁跨镜头合并**：`shots` 数组里有几个镜头，就必须分别输出几组独立的生成提示词（Shot S01, S02...），绝不把不同场景硬塞进同一条提示词。
2. **结构化分栏 + 两步法（先首帧、再图生视频）**：
   - 每个镜头先输出「结构化分栏提示词卡」（按 `[画幅质感] / [视觉DNA] / [首帧构图] / [三段时序动作] / [唯一主运镜] / [音频策略] / [负向约束]` 分栏），确保人眼可读、任意模型可稳定解析。
   - 默认逐镜输出两步提示词，先锁定干净首帧，再图生视频。已有符合当前商品与人物的锁定首帧时，直接标注该图路径，执行 Step 2。
     - **[Step 1 · 首帧重绘/换品提示词]**：原图可用时引用 `[REF_ORIG_FRAME]`，否则按分镜描述重建构图、光影和姿态。去除免责条、角标与叠加字幕。镜头有产品且已提供实拍图时，用 `[REF_PRODUCT]` 锁定本品外观。缺必需素材时保留对应占位。
     - **[Step 2 · 通用图生视频 I2V 提示词]**：**绝对禁止重复描写首帧图里已经有的穿搭、脸型、环境背景和瓶子颜色**（重复描写会导致任何 I2V 模型对静态区域二次重绘而变形！）。固定以「基于首帧参考图，保持画面构图、人物外貌服装、产品外观与环境光线不变」开头，只写 `motion_timeline` 的连续动作变化（起手→峰值→定格）+ 唯一的 `camera_movement` + 物理防畸变要求。
   - 当 `spokesperson_policy` 为 `replace_with_our_spokesperson` 时，Step 1 首帧提示词必须指示引用我方代言人图 `[REF_SPOKESPERSON]` 并写入 `spokesperson_visual_dna` 根据镜头描述重建首帧。当为 `replace_with_lookalike_and_editor_cut` 或标记肖像风险且未选择已授权的我方代言人方案时，Step 1 改用完整 `visual_dna + first_frame_spec` 生成干净的普通演员首帧，人物描述沿用角色和动作，去掉原代言人的身份及辨识特征。
3. **保留信息流原生实拍质感**：必须把 `visual_dna` 里的手机摄影感、焦段、光源方向、皮肤真实纹理与生活杂物融入首帧提示词或 T2V 提示词，严禁添加「电影级大片、唯美滤镜、完美无瑕肌肤」等毁掉真实感的词。
4. **品类物理锚点**：按 `meta.category_tags` 追加对应类目 overlay 的质感词库与崩坏镜头写法；**禁止要求模型在瓶身生成清晰汉字小字**（易乱码），瓶身以颜色形状质感锁定。
5. **音画分离执行**：
   - 若 `audio_mode` 为「静音纯画面+后期配音」：提示词里**不写任何对白台词**，明确要求人物闭口自然神态或仅做反应动作，防止模型强行张嘴乱动。
   - 若 `audio_mode` 为「剧情口型参考+后期对口型」：写出角色归属明确的短台词与口型情绪（标注 `仅作口型参考，终音由剪辑重配`）。
6. **按素材和工具补充输入**：
   - 已提供与当前镜头匹配的参考文件，且目标工具支持该输入时，把对应引用加到原有步骤。产品图用于锁定外观，已授权的我方代言人图用于首帧，动作参考视频仅用于无肖像风险的镜头，已提供的口播音频仅用于需要对口型或卡点的镜头。
   - 只有用户明确要求纯文生视频，或已确认目标工具无法接收首帧时，才为受影响镜头输出纯文生视频提示词。将人物、环境、光线、产品外观、时序动作和运镜写进同一段。缺料时按占位规则交付。
7. **精准负面约束**：必须排除 `post_production_strip` 的全部叠加文字/角标，但若 `in_scene_text` 非空（如白板手写症状词），负面词改用「屏幕叠加字幕、字幕条、底部角标、文字乱码」，绝不笼统禁用「文字」。

【可选目标平台补充参数】
- 目标生成工具（若已确定可填，未确定填通用）：<默认：通用（兼容豆包/即梦/可灵/Veo/Sora/Runway等）>

【输入数据包】
<在此粘贴模型 A 输出的 HookReplicationSpec JSON>

【输出格式（按镜头逐一展开）】
对每个镜头 `S0X`，先判断 `asset_bindings.status`：若为 `partial_pending`，在文首输出醒目的**「待补素材清单」**，并在下方提示词对应空位保留 `[REF_PRODUCT · 待补]` / `[待补:...]` 供人工或后续 AI 回填（严禁把空白字段脑补成不存在的包装颜色）。然后按镜头固定输出以下 5 栏：
1. **生成规格卡片**：镜号 | 原片时长 & 建议生成时长 | 模式 | 版权风控提示 | 音频模式
2. **结构化分栏提示词卡（AI 无关标准字段）**：`[画幅质感]` `[视觉DNA]` `[首帧布局]` `[时序动作: 起手/峰值/定格]` `[唯一主运镜]` `[音频模式]`
3. **Step 1 · 首帧锚点图提示词（生图/局部换品用）**：含构图+7维视觉DNA+本品物理描述+去字指令
4. **Step 2 · 通用图生视频（I2V）提示词（主力直出）**：精简纯动态+时序起手/峰值/定格+单一运镜
5. **负向约束**。额外参考写进适用步骤，纯文生提示词按第 6 条的条件提供。
```

---

### 元提示词 C · 补素材或更新代言人

```markdown
输入包括已有 hook_spec.json、hook_prompt.md、当前品牌视觉卡、本次素材路径和要更新的项目编号。

1. 同一镜头优先用符合当前商品和代言人的专用素材，其余从品牌资产读取。已有锁定首帧也要核对包装和代言人。
2. 同步更新 brand_product_anchor、visual_dna.subjects[].spokesperson_policy、asset_bindings、受影响镜头的首帧引用和 editor_handoff。按新素材更新外观、参考图和生成方式，沿用原镜头的构图、时序、动作与运镜。
3. 品牌卡确认允许 AI 生成且有可用参考图时，绑定 [REF_SPOKESPERSON]。采用素人、实拍或贴片时，将该绑定标为 not_needed，路径填 null。列出当前方案实际所缺的素材。待补项全部解决后，将 asset_bindings.status 改为 ready。
4. 从更新后的 JSON 重新编译 hook_prompt.md 并重新导出钩子剪辑衔接单.xlsx，写清素材路径、出现时间和放置位置。列出因旧包装或旧代言人需要重做首帧、重生成片或重贴角标的镜号。
```

---

## 四、导出剪辑衔接 Excel

保存 `hook_spec.json` 后，用 `scripts/export_hook_handoff.py <hook_spec.json 路径>` 生成同目录的 `钩子剪辑衔接单.xlsx`。剪辑拿 Excel、生成片段以及周表一起使用。补素材或修改剪辑要求时更新 JSON 并重新导出。

- **钩子剪辑**逐镜列出素材文件、原片时间、生成时长、截取区间、倍速、口播、画面要点和切镜。表尾附正文衔接说明。
- **字幕与贴片**按成片时间列出字幕、高亮词、花字替换及贴片素材和位置。
