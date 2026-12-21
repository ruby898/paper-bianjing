# 03　Papertrails 复用清单

上游 [xikhar/papertrails](https://github.com/xikhar/papertrails/tree/5a284f71164ea3bd54ee788553e21f7f21a1b7b7) 的本地参考提交为 `5a284f7`。本项目独立运行，保留 [MIT 声明](../public/Papertrails-LICENSE.txt)。2026-12-14 逐文件比较 [src/paper](../src/paper/) 内 25 个 JS 文件，18 个内容相同，7 个有差异。相同只代表文件内容，不代表每个导出都在运行。

| 模块 | 实际复用与差异 |
|---|---|
| render 下六个模块 | 渲染器、纸纹、光照、颜色缓存、后期和水面反射沿用。溪流遮罩与波纹在本地 creek.js |
| core | 六个分项配置、事件、随机数、状态、biomes、models 相同。loop.js 处理零时间戳与时钟回退。顶层 config.js 重组配置，改日光、镜头、景深与调色，并覆盖收展弹簧的刚度、阻尼和回弹。未启用随机生成整张地图 |
| camera | follow.js 接入遮挡检测，避让角不再改变跟随中心，停稳后暂停漂移和选角。views.js 沿用五档切换，远景距离从 14.5 调到 18.2，俯角从 47° 调到 51°。切换期间同时检查当前与目标视野。遮挡检测加入小腿和画边平移 |
| player | traveller.js 已恢复为上游原文件，沿用步态、滑动和碰撞处理。controls.js 复用 A*，适配当前段搜索边界、纸边停步、桥面点选、主路左右引导和读画点按 |
| world 与 audio | fold.js 增加全景展开与恢复。audio/paper.js 沿用脚步合成、限幅与静音，关闭纸张收展音效，音频上下文创建失败时保持静音。[《柳岸慢行》](../src/paper/audio/music.js)与[五章变奏](../src/paper/audio/variations.js)由浏览器合成。[《万市开卷》](../tools/audio/overture.py)的谱面、筝声、弦乐、鼓声和混响由本项目脚本生成，未导入外部曲谱、音色库或录音。Papertrails 只作为配乐风格参考，其曲谱和钢琴生成器均已移除 |
| 原版资产 | [旅人](../public/traveller.glb)与上游 public/models/traveller.glb 字节相同，仅留作参考。两张 [卡纸纹理](../public/textures/paper/) 也相同 |
| 导航角色 | [小书生](../public/scholar.glb)由本项目[独立建模](../tools/blender/scholar.py)，参照上游旅人的互插卡纸与纸芯边结构，去掉帽、杖与提灯，沿用上游旅人步态、控制器与纸张材质 |
| 自制资产 | [Blender 脚本](../tools/blender/countryside.py)、[actors.py](../tools/blender/actors.py) 和 [inn.py](../tools/blender/inn.py) 生成树、草、人物部件、驴、船和歇脚店。[yard.py](../tools/blender/yard.py) 生成茅舍、短篱、石碾和带巢树，与店屋共用 [parts.py](../tools/blender/parts.py) 的折轴。[west.py](../tools/blender/west.py) 生成老柳、牛、土墙和枝饰轿，骑姿及抬轿步态沿用本地人物结构。桥与通用房屋在本地按卡纸分件构造 |
| 地图与图集 | 已查看上游 atlasmap.js。当前用三维全景，未接入原版地图、插画图集或随机村落。后续可借鉴地图边界与导航，需改为手卷坐标 |

升级时比对上游适配文件，保留本地配乐、路线、镜头和收展测试。文物图片、概念图的来源与上游代码分别登记。
