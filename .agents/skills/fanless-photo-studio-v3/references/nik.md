# Nik Collection 能力矩阵

2026-12-26 在本机 Photoshop 2024 25.9.0、Camera Raw 17.1、Nik Collection 5.5.0 实测。安装登记及界面显示 5.5.0，部分组件文件资源显示 5.0.5 或 5,0,5,5，不能据此推断所有版本一致。插件注册目录在 Common Files\Adobe\Plug-Ins\CC\DxO。版本变动后先运行 doctor，不能硬套快捷键、菜单数字和坐标。

### V3 新验证

本机另测 Viveza 单控制点定位、Color Efex 古典柔焦强度、基于原输入的智能滤镜版本重建及等待状态。见 [V3 协议](v3.md)。下表是继承的 V2 记录。窗口观察器每帧只用一次，超过 45 秒、标题或窗口标识变化后重新观察。新增保护用模拟窗口测试，真实主机日志通过 Color Efex 重调验证。操作系统不提供兼容的截图接口时只监控主机日志，不能据此判断滑块状态。

### 证据口径

以下记录来自开发环境的单张 NEF 工作副本。仓库不包含个人照片、原厂动作、插件参数或本机日志。校验图由 Photoshop 显影，16 位 Adobe RGB，缩至 1120×745。每个测试单独从 source.psd 开始。量化比较采用 sRGB JPEG 解码差，单位为 8 位通道值；比较方向见每项 reference。差异仅证明样本变化。主界面预览或智能滤镜条目本身不能证明有效。请在自己的照片副本上重新验证。测试运行可能更改 Nik 的最近使用参数和 Photoshop 最近文件，不动用户预设、安装版本和原图。

|命令名与插件|启动、交互、预览及退出|返回、重放与像素|创作策略和原生备选|
|---|---|---|---|
|color · Color Efex Pro 5|MCP execute_script → Action Manager → 实窗；识别智能滤镜提示、更新提示选择稍后、分屏对比、古典柔焦方法 1 强度 50% 调至显示 19%、应用。取消未单测|colorUI → colorReplay → actionReplay 的最大像素差 0。与源平均差 5.35。外部图层蒙版、透明度和智能对象在全尺寸 B 版重开确认。另测 colorGlow|把色彩或柔光分配到有光源依据的区域；避免高频增强叠加。备选为曲线和蒙版高斯模糊，需标 Photoshop|
|viveza · Viveza 3|第一次 UI 取消，主机 8007，未生成结果。另次先选 000 中性，添加控制点至右侧云隙，控制范围界面 20%，亮度 +24%，分屏确认后应用|point.psd、point-filter.bin，智能滤镜 1。测量区域 x835–944、y285–384 平均差 22.59，y520 以下约 0.43。实测 late-viveza 单步亦有变化|控制点按实际颜色和位置重放置。暗区避免压死。全局预设可能残留，先查中性对照。备选为分区曲线、色相和亮度蒙版|
|silver · Silver Efex Pro 3|静默 AM 及 UXP batchPlay 均成功，未测专属窗口按钮|两路径输出逐像素一致。全尺寸 C 版有一项 filterFX，空参数未返回可独立导出的配置，不承诺重进后恢复具体参数|先比较灰阶分离，再压云、提窗格，检查白边。原生备选为六色黑白加局部曲线，禁简单去饱和|
|analog · Analog Efex Pro 3|静默调用，验证本机 Vintage Gold 的第二个动作步骤，未单测窗口|analogVintage 单步与源平均差 6.16，智能滤镜与参数返回。非完整双步效果|测试把明显斑纹带到天空，本片不采用。仅在叙事需要时保留年代质感，备选通道曲线和局部柔焦|
|dfine · Dfine 2|空参调用差 0；实窗智能滤镜提示、自动测量框、降噪页、降低对比度噪点强度并保留颜色降噪、确定|dfineUI 与源平均差 0.5575，dfineReplay 与 UI 像素一致。PS 智能滤镜、描述符已取回|每张重测，不套用别张图片噪声配置。ISO 100 测试中 ACR 旧参数 luminanceSmoothing 30、colorNoiseReduction 25 与默认缩图相同，未确认参数生效。Dfine 后略平滑，未见足够收益故不加。高 ISO 另做同倍率同坐标 ACR / Dfine 对照，优先保护发丝、羽毛、皮肤、阴影边缘|
|raw · Sharpener Pro 3 RAW Presharpener|UI 智能提示、预览、调低自适应锐化、确定，未单测取消|rawUI、sharpRaw、pixelRaw、raw8 均已实跑。16 位智能滤镜及像素副本、8 位像素副本最终 JPEG 均未检出变化|标为效果未证实。核对 ACR 捕获锐度，使用原生智能 USM 时明确记录，避免重复|
|output · Sharpener Pro 3 Output Sharpener|实窗预览、输出锐化强度 100% 调至 40%、确定，未单测取消|outputUI、sharpOutput、pixelOutput、output8，滤镜参数可取回，但各自相对同位深基准差 0|按最终像素或实际纸张制作独立输出，回退原生 USM。未实测打印，禁止宣称已锐化成功|
|hdr · HDR Efex Pro 2|仅静默单张 tone mapping 入口，界面按钮未测|hdrAuto 平均差 22.14，有 filterFX。天空和楼影反差过强，本片弃用。Merge to HDR Efex Pro 2 在自动化菜单和 config 中存在，未实测包围曝光合并|只有经确认的多张不同曝光、同一构图才走合并，核对对齐、鬼影、光晕、运动与明暗档次。单张仅称影调映射。备选亮度蒙版与曲线|
|perspective · Perspective Efex|实测弹窗明确不支持智能对象，确认后 8007|未验证像素层回传。执行器强制在盖印副本试用，需 UI|可改用 ACR 几何校正或 Photoshop 在副本上变换，检查边角比例|

### 在工程中使用

每一步只调一个 Nik 插件。例子中的字段置入计划的 ops 数组。没有 UI 时只能调用实测配置或允许的 Silver、单张 HDR 静默入口。默认智能对象，raster 为 true 时在独立盖印副本运行，保留下方层，未保留可编辑参数要在记录里明示。

```json
{"kind":"nik","plugin":"color","descriptor":"dusk-soft","opacity":72,"mask":{"ellipse":[0.68,0.32,0.36,0.26],"feather":0.12},"name":"Nik Color Efex Pro 5 · 云光"}
```

```json
{"kind":"nik","plugin":"viveza","ui":true,"name":"Nik Viveza 3 · 天空控制点"}
```

- Color Efex 界面当时显示 55 个滤镜、39 个预设，看到古典柔焦、详细提取、交叉平衡等，滤镜行的加号及右侧控制点入口可见。未逐一测试所有滤镜。已从安装盘原有 Nik Collection 5 Meta Presets.atn 索引 16 套、32 个步骤，内部标识不一定是界面名。GlamourGlow、GraduatedFog、BrillianceWarmth_II、Pro_Contrast_option1 等以索引为准。先试单步，逐项查看贡献，局部化后再考虑下一项，避免一次套完整预设。
- 示例中的 dusk-soft 是开发时实测交互返回的描述符。late-viveza、late-glow 分别取自 Late Afternoon 两步，vintage-analog 为 Vintage Gold 第二步，均通过独立样图测试，仅本机使用。运行 .venv\Scripts\python.exe .agents\skills\fanless-photo-studio-v3\scripts\nik_catalog.py 并传入 --atn "本地 ATN 文件路径" 列出原厂动作索引，追加 --select 序号 --name 唯一英文名提取某一步。仅解析已识别的本机格式，拒绝未知结构。
- 成功并复审后执行 studio.cmd preset J K 唯一名称 保存可重放的 nik-0.bin，绑定 event 与 SHA-256，不另写 Nik 用户预设库。先在小样重放并比较。涉及 U Point 或噪声样本不得跨图照搬。窗口内“保存预设”可见，未测试写入。action_export.py Dusk19 dusk-soft 已导出 profiles/nik/Dusk19.atn，在临时动作组中载入并 doAction，回放后移除本次测试组，复核只剩原默认动作 12 项。不能重用已存在的输出名。AM 直接创建动作组报命令不可用，未实测面板手录。MCP 有 play_action，但本轮实跑为 doAction。手录需按 [Adobe 说明](https://helpx.adobe.com/ca/photoshop/desktop/automate-tasks/create-record-actions/record-an-action.html) 在新组录制一次滤镜、停止、另图回放并核对参数与像素。
- UXP 只做过单项测试。通过 app.open 打开 psjs 即使报错也可能已异步执行，严禁因异常马上重复调用。

### 模态窗口监控

若当前环境提供兼容的 sky 接口，可使用 computer-use 的 sky 能力，按对应技能完成初始化，再在 node_repl 导入本技能 scripts/watch.mjs 的 monitor(sky)。交互脚本要由可轮询的工作会话发起。先执行 studio.cmd status 查看 WAIT_NIK 和日志，脚本未结束时禁止其它 Photoshop 写操作。交互确认工作副本在 Photoshop，观察器按标题和插件进程筛选，返回焦点、窗口及可见帧。示例要求 Node 会话当前目录为仓库根目录。没有兼容接口时，请通过受支持的桌面工具或人工操作完成界面步骤。

```js
globalThis.apps=await sky.list_apps()
const {pathToFileURL}=await import('node:url')
const moduleURL=pathToFileURL('.agents/skills/fanless-photo-studio-v3/scripts/watch.mjs')
globalThis.mon=(await import(moduleURL.href)).monitor(sky)
nodeRepl.write(JSON.stringify(await mon.list()))
```

在下一轮调用 mon.observe(plugin,实际文档标题中的唯一片段,true)。没有独立进程窗口的 Dfine/Sharpener 要观察 Photoshop 所属弹窗。检查截图和当前焦点，区分更新、警告、处理中、控制点、分屏、应用与取消。选择稍后，不升级或修改设置。未知弹窗、用户文档、窗口重叠或焦点不清则停止点击并重新观察。

每次观察后只调用一次 mon.act，传入 plugin、control（当前帧实际控件）、preview（before / after / split / both / notice）、button（notice / adjust / apply / cancel）、modal（仅提示框 true）、index、x、y。最后三项来自刚看到的对应截图，禁止固定坐标。观察器返回 wait-for-host-log 仍未完成。等待原进程退出与 host.txt 的 RETURN_NIK、重开核验、DONE；cancel 可能返回 8007，需要核对实际窗口和文档。未确认的调用一律不重发。若进程异常终止，先核实 busy.json 的 PID 已不存在、插件窗口关闭且 Photoshop 可响应，在确认仅剩陈旧标记后保留该标记到对应失败阶段目录。用户文档或模态状态不明时不清锁。
