# 02　汴河码头

本段紧接[首章郊外驴队](../01-countryside/README.md)左缘（`x = -35.4`），沿北岸主路由右向左展开至虹桥东岸前（`x = -76.8`），对应张择端本工作底图 `Alongtheriver_QingMing.jpg`（`38414×1800`，SHA-1 `5adcde2072c563ba48a4f2a8758f2b466e0e540b`）的 `21150` 至 `29050` 像素区间。旅人可直接从田畦卧牛处走进河口茶棚、漕船码头与北岸纤道，原路折返不跳景，队伍进度保留。

2026-12-14 已完成 11 张 1:1 精细原画切片核画与局部模型/布景打磨，并按首章结构拆分为四个子目录维护设计、读画与验收。四处固定机位实图存放在 [implementation/](implementation/)。

## 原画和解读

- [故宫博物院藏张择端本](https://www.dpm.org.cn/collection/paint/228226.html)为本段对照版本，四处总裁片登记在[原画索引](../../references/original/README.md)，11 张 1:1 精细切片存放在 [doc/references/original/02-wharf/](../../references/original/02-wharf/)，逐景考据摘要见[第二章原画资料](../../references/sources/02-wharf.md)。
- [杨新《近看〈清明上河图〉》](https://www.dpm.org.cn/Uploads/File/2020/05/13/u5ebbc2aa79775.pdf)记述郊野之后进入汴河岸边：临水茶肆酒棚、卸货空地与粮包、并排停泊的漕船、扛包上岸的脚夫，以及北岸列队拉纤的纤夫与河中多人摇橹的大船。
- 画面中船只形制、纤绳连接关系、人物队列与动作据 1:1 精细切片核定；人物身份、货物名称与对话留白。

## 分段设计与验收目录

- **02-01 河口茶棚与卸货码头**：[设计](02-01-tea-and-unloading/design.md) · [读画](02-01-tea-and-unloading/story.md) · [原画与实图](02-01-tea-and-unloading/review.md)（实图：[02-01.png](implementation/02-01.png)）
- **02-02 漕船泊岸与仓库街市**：[设计](02-02-market-street-and-barges/design.md) · [读画](02-02-market-street-and-barges/story.md) · [原画与实图](02-02-market-street-and-barges/review.md)（实图：[02-02.png](implementation/02-02.png)）
- **02-03 高脚水榭与纤夫拉纤**：[设计](02-03-pavilion-and-trackers/design.md) · [读画](02-03-pavilion-and-trackers/story.md) · [原画与实图](02-03-pavilion-and-trackers/review.md)（实图：[02-03.png](implementation/02-03.png)）
- **02-04 河中摇橹与南岸泊舟**：[设计](02-04-scull-and-southbank/design.md) · [读画](02-04-scull-and-southbank/story.md) · [原画与实图](02-04-scull-and-southbank/review.md)（实图：[02-04.png](implementation/02-04.png)）

## 本段实现与坐标系约定

- **区间与尺度**：接缝线定在 `x = -35.4`（对应原画 `x ≈ 28980`），第二章覆盖 `x ∈ [-76.8, -35.4]`（宽 `41.4` 单位，约 `186 px/单位`，与首章一致），纵深 `z ∈ [-9.8, 9.8]`。
- **道路与岸线对接**：[terrain.js](../../../src/scenes/02-wharf/terrain.js) 在 `x = -35.4` 精确承接首章 `road(-35.4) ≈ 2.53`，以三次平滑曲线左移至北岸码头大道与纤道（`z ≈ 0.2 → -2.4 → -4.4`）；汴河北岸线自 `(-36.6, 9.85)` 斜入画幅并延至 `(-76.8, -2.85)`，南岸仅在 `x ∈ [-76.8, -62.5]` 露出对岸陆地角。
- **按需分段加载**：[scroll-world.js](../../../src/scroll-world.js) 统一管理长卷分段。首屏仅加载首章与小书生；旅人行至 `x < -24` 或展开全景时异步加载第二章模块与 [paper.glb](../../../public/scenes/02-wharf/paper.glb)，挂入同一场景与收展器，隐藏首章左缘细框并拼合碰撞与读画点。
- **河岸与船只**：[wharf.py](../../../tools/blender/wharf.py) 按互插卡纸与折盒做法生成高台攒尖亭、茶棚、临河酒肆、敞廊商铺、大仓肆、彩楼欢门、高脚水榭（含木桩斜撑与亭内茶客）、三类平底大漕船（含圆筒席卷/盘绳卷、平衡舵肋、扇形桅索与 7 人摇橹）、南岸晾衣倒水泊舟与敞口小划子、跳板、粮包堆与纸偶人物；[wharf.js](../../../src/scenes/02-wharf/wharf.js) 负责布景、系缆、跨水纤绳实时对位与人物/船只动态。

## 验收时看什么

| 位置 | 检查 |
|---|---|
| 接缝处（`x = -35.4`） | 从首章田边径直向左进入茶棚前空地，地面羽化无硬缝、无多余边框、镜头不跳变；折返首章时驴队与轿队保持原进度 |
| 河口茶棚与卸货码头 | 临水棚凳（坐客端坐长凳不穿桌面）、高台亭、粮包堆、坐粮袋掌柜与靠岸货船跳板空间清楚，不能走入汴河水面 |
| 漕船泊岸与仓库街市 | 北岸大仓肆、带尖饰彩楼欢门与双辕货车层次分明，内外两档漕船停泊于水岸之外且不互穿 |
| 水榭与纤夫拉纤 | 干岸高脚水榭底架斜撑与亭内茶客清楚，顺着跨水纤绳能同时找到 6 名北岸纤夫与大船桅顶，运动时两端实时对位 |
| 河中摇橹与南岸泊舟 | 河心 7 人摇橹大船、南岸东侧俯身倒水晾衣泊舟、西侧敞口小划子与老柳铺面层次清晰，左缘预留第三章虹桥接点 |

自动测试见 [wharf.test.js](../../../tests/wharf.test.js)。
