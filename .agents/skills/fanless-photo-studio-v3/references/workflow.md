# 本机执行协议

在 仓库根目录 打开 PowerShell。使用 .\studio.cmd，真实代码在本技能 scripts 内。命令参数中 J 是 start 打印的 JOB 文件夹名，K 为 source、base 或 A 至 E。计划与复核用 UTF-8 JSON 文件，最后一个路径也可写 - 从标准输入读取。用绝对输入路径更可靠。

## 顺序

1. 运行 .\studio.cmd status。无占用后运行 .\studio.cmd doctor。若已配置 Photoshop MCP，再运行 get_session_info。先检查磁盘，24MP 多轮 PSD 可能占数 GB。独立工作区里只处理副本。不得把 jobs、profiles、lab、缩略图、EXIF 或日志交给第三方。现场核对工具列表与主机版本。
2. .\studio.cmd start "照片路径" --mode STUDIO。原件、同名 XMP 如存在会归档为只读，另拷一份输入用于显影。默认 ACR 按相机与拍摄白平衡请求 16 位 Adobe RGB，实际看 host.txt。需要原有旁车先审核，使用 --xmp。--acr 跟 JSON 文件，可传本机反射支持的 exposure、temperature、tint、sharpness、luminanceSmoothing、colorNoiseReduction、chromaticAberrationRC/BY、vignettingAmount/Midpoint 等，详见脚本白名单。不同 ACR 处理版本可能忽略旧选项，比较同坐标实图再确认。配置文件镜头校正用 ACR 界面在副本上核对镜头与内置校正提示，避免重复，保存工作 XMP 后另起 --xmp 任务。--assume-srgb 仅明确知晓无标记源的色彩解释时使用。--max 1120 限制工作长边供测试，不用于正式成片。8 位输入转 16 位计算不会恢复丢失的信息。32 位、超 PSD 限制等需单独按 Photoshop 原生 PSB 流程交付。
3. .\studio.cmd show J 查看 heads。jobs/J/job.json 有源 EXIF 和 SHA-256。各阶段目录含 host.txt、request.json、technical.json、thumb.jpg、fit.jpg、detail.png、photo.jpg 和重开核验过的 layers.psd。同尺寸时 difference.png 为差异放大 4 倍的定位图。按 [视觉决策手册](vision.md) 观察。建立底稿之前先做原片 review，不依赖自动选的四块，必要时补看关键切片。
4. .\studio.cmd review J source observation.json。通过后 .\studio.cmd step J base plan.json，观察并 review J base。各分支第一次 step J A、step J B、step J C 均从当前 base 读取。每个分支可多次 step，同分支继续必须先 review，最后一次通过才打分。不要让相邻步骤跨越两次主要创意选择。每个 Nik 调用独立一步。变更 base 会撤下当前分支指针，旧文件保留。
5. 拒绝当前试稿时 review 写 revise。在同分支用 .\studio.cmd back J K 已通过的上游目录名，然后重做。或 .\studio.cmd step J K 新计划.json --restart 从底稿重来，重做 base 则从 source 开始。直到真实预览达到目标。主机已 DONE 而统计失败时修复后 .\studio.cmd finish J 失败阶段目录名，只重新统计。禁止为解除阻塞而杀 Photoshop、清除用户历史或重复提交滤镜。
6. .\studio.cmd report J choice.json。保留整个任务目录，delivery-*/index.html 通过相对路径链接各版 PSD、JPEG 和复核证据。核实文件、原件哈希、色彩空间与全部链接，联排查看缩图；确认推荐和不足。不要报告未做过的视觉检查。

## 数据格式

计划示意仅说明语法，每张图重新决策。points 是当前构图内原像素切片中心，归一化，覆盖亮暗、主体与蒙版交界。各版尽量相同坐标。tiff 为真时另存合并 16 位 TIFF。每一步约定一道主要视觉目的。

```json
{"title":"版本题名","intent":"可验收的视觉目标","points":[[0.5,0.5],[0.8,0.15]],"ops":[{"kind":"curves","channels":{"rgb":[0,0,64,70,255,255]},"mask":{"ellipse":[0.5,0.45,0.3,0.2],"feather":0.1},"name":"窗边人物 · 受光面"}]}
```

每项需 name、kind。可选 opacity 为百分数、blend 取 LUMINOSITY、COLOR、NORMAL、MULTIPLY、SCREEN、SOFTLIGHT、OVERLAY。蒙版四选一，[zone 分区](v3.md) 支持局部保护，ellipse 为中心及半径，poly 为按顺序排列的坐标对，luma 为 true 时载入亮度。feather 为短边比例，invert 可反选。以下只在匹配的操作中填写。

- curves 用 channels 的 rgb/r/g/b 各自按输入输出交替列点。hue 用 hue、saturation、lightness。vibrance 用 amount 和 saturation。bw 的 mix 依次为红黄绿青蓝洋红六色权重，单独调节灰阶，禁止仅做去饱和。
- crop 的 box 为左上右下四项，0 到 1。rotate 的 degrees 仅 ±90 或 180。源层位于独立版本，裁切前的 PSD 始终保留。
- nik 用 plugin 和 ui 或 descriptor，读 nik.md。blur 用 radius，usm 用 amount、radius、threshold。滤镜作用于盖印副本，参数可编辑时优先智能滤镜。更改下方图层后须从相应阶段重做上方盖印；盖印不会随底层实时更新。降噪与输出锐化单独验收。打印先明确纸种、像素密度、实际尺寸和 ICC，缺乏输出条件时不臆设。
- 复杂精修可用 MCP execute_script 在单独复制的 PSD 中做路径、通道、局部减淡加深或纹理分频。保留原路径、图层与蒙版，保存实际脚本、前后证据和可编辑文件，另起任务读入经确认的 PSD 再作基础；不得直接改写已封存的阶段。针对人像，按额头到发际、眼睑、唇边、颈部同光面检查真实纹理，身份特征不改。照片内容更动单独记录授权原话、操作范围、前后图与工具。

复核文件必须带 revision（刚查看的实际目录名）、status（pass、revise 或 unseen）、decision（具体依据、下一步）。通过还要分别填写 thumbnail、fit、detail、edges、artifacts 文字。source 另有 analysis 对象，写 subject、first、feeling、composition、depth、light、color、distractions、potential、technique，均为真实观察和判断。最后一轮每版再写 use、weakness 与 scores 七个非负整数。评分顺序为光影 20、色彩与色调 20、构图引导 15、情绪表达 15、真实细节 15、技术完成 10、创意识别 5。区分可见缺陷与题材局限。内部评分仅供选择，非赛事结果。choice.json 需要 title、pick（分支字母）、why、comparison、remaining。观察和评分必须基于本次实际校样。

## 比赛与学习

- COMPETITION 禁止导入未知旁车、Nik、模糊、生成、换天、增删、复合图像。保守执行器仅放行基本色调、黑白、直角旋转、裁切和必要的输出锐化。每步必须写 authenticity 说明是否改变事实。执行器无法理解被隐藏的事实，逐张对照原件。指定赛事时先联网看官方网站当届本类别规则，在任务下 rules.json 保存 event、category、source（直接链接）、date、allowed、forbidden 六段文字，记录核对结果。逐项对照，规则不明或不允许的步骤不要做。未指定比赛保留未核对声明。
- .\studio.cmd batch "路径1" "路径2" 会先读完整系列，查看 series 下 contact.jpg 和每张技术值，为该组写 direction.json 的 language 与 exceptions 两段文字。再逐张 review、step、report。保留人物与各地光线差异。
- .\studio.cmd reference "路径" 后做 source 复核。仅当用户明确喜欢或否定某项时用 .\studio.cmd learn J feedback.json。填写 scope、feedback（原话）、strategy，参考图还需 tone_curve、texture、light、transfer、avoid。把色块比例和高暗区数据联系到观看动线；按相似题材取用，明确反例。profiles/feedback.jsonl 追加保存，未提供反馈就保持空白。

## 复核和交付补充

- COMPETITION 仍默认三条独立路径。具体赛事、用户要求或真实性限制只适合一版时，在 start 命令追加 --single，并在每份计划中增加 restriction 说明原因，保留 base 和 A。若本阶段应原样保留，比赛模式允许 ops 为空数组，不为拉开差异而破坏真实关系。指定赛事时以官网当前届次规则为准，任何用户指定要求都不得在报告中冒充已经核实的赛事条款。
- 新阶段 checks.json 列出通道截断、明暗重心转移、纹理变化等复查线索。没有提示也需要逐图看。用 .venv\Scripts\python.exe .agents\skills\fanless-photo-studio-v3\scripts\inspect_stage.py J K 读校样和全分辨率变化范围。主机完成后才可核验。单独色道溢出不一定引起亮度溢出。
- 同一版额外提供 delivery 目录内的 A-sRGB.jpg 等分享副本。去掉 JPEG 的 EXIF、XMP、IPTC 等段，保留 ICC，比较逐行解码像素和色彩配置。完整 photo.jpg 可能保留相机与镜头序列号、时间、GPS 或编辑信息。保留整个工程供本地审查，交付时明确哪个文件适合分享。未经用户许可不上传任何版本。
- 每个步骤的 request.json 记录计划、输入、事件与参数。导出的 Nik 配置只限当前本机，结构和内容必须与已核对过的插件版本匹配。显示颜色管理、文件印刷效果和比赛获奖概率不能靠程序分数推断。
