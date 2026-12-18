# 纸上汴京

沿着北京故宫藏张择端《清明上河图》卷，从郊外走进汴京。当前从郊外开放至城门内外。可离开主路探索两岸田间和屋前，纸景随旅人靠近立起，离远后折回纸面。

[项目文档](doc/README.md) · [进度](doc/10-项目进度.md) · [卷首原画与实图](doc/scenes/01-countryside/01-01-caravan/review.md)

## 运行原型

本地开发服务另提供[资产展示馆](tools/gallery/index.html)与[原画对照室](tools/review/compare.html)。

建议使用 Node.js 22.12 或更新版本。在本目录执行 `npm ci`，再用 `npm run dev -- --host 127.0.0.1` 打开终端显示的本地链接。需要支持 WebGL 2 的浏览器。 方向键或点按地面行走，V 切换镜头，Tab 进入当前段全景。在驴队、歇脚店、场院、柳林、农舍、近路行旅或远路轿队旁停步按 E，也可点选相应对象读画，Esc 返回。[全部操作](doc/05-交互与镜头设计.md)

`npm test` 检查支路、跨岸寻路、边界生成、过桥、折返、步态、人物比例、驴队单次过桥、纸景收展、全景恢复和不同窗口比例下的开场构图，`npm run build` 生成静态文件。模型已随项目保存，日常预览无需启动 Blender。重新生成模型时在本目录运行以下命令。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/blender/countryside.py
```

只检查可复现性时，在上述命令末尾追加 ` -- --check`。脚本会在临时目录生成模型并与项目中的 GLB 逐字节比较。

小书生可直接打开 [scholar.blend](tools/blender/scholar.blend) 编辑。用生成脚本重建时，将上述命令里的 `countryside.py` 换成 `scholar.py`。默认只重建运行模型，追加 `-- --check` 可隔离比对，追加 `-- --blend` 会同时重写 Blender 文件，请先保留手工改动。

[Papertrails 复用清单](doc/03-Papertrails复用清单.md) · [上游 MIT 声明](public/Papertrails-LICENSE.txt)
