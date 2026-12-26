# FANLESS Photo Studio V3

**用同一份 RAW 底稿，探索三种不同的摄影表达。**

A Windows Codex skill for local Photoshop editing, Camera Raw development, optional Nik filters and visual proofing. Each version keeps its own layered PSD, review history and color-managed JPEG.

[执行协议](.agents/skills/fanless-photo-studio-v3/references/workflow.md) · [风格与题材](.agents/skills/fanless-photo-studio-v3/references/vision.md) · [Nik 实测矩阵](.agents/skills/fanless-photo-studio-v3/references/nik.md) · [MIT](LICENSE)

## V3 新功能

仓库沿用原地址。需要保留旧工作室时，将 V3 克隆到独立目录。[V2 源码快照](https://github.com/fanghmzekai-prog/FANLESS-Photo-Studio-V2/tree/032e9d6acde34b39df139d887e47d558f9673bfa) 可独立使用。

| 功能 | 在照片上如何使用 |
| --- | --- |
| 人像精修 | 16 位高低频分离、保护五官的局部修匀、双曲线、头发色偏修正和需授权的采样修补 |
| Nik 参数重调 | 从本机保存的 Nik 5 描述符调整 Viveza 单控制点或 Color Efex 古典柔焦，保留旧 PSD |
| 场景分区 | 给定框、轮廓和采样点，生成可编辑的局部蒙版与检查图 |
| 参考图库 | 按需导入五张公开样本或已授权照片，检索色彩分布与构图笔记 |
| 独立评审 | 随机编号、三种尺寸、七项打分，提交时核对照片和版本 |
| Windows 桌面端 | 拖入单张或多张照片，查看进度、并排比较、100% 平移、浏览参考图与管理个人偏好 |

[操作与数据格式](.agents/skills/fanless-photo-studio-v3/references/v3.md) · [实测结果及限制](docs/verification.md)

## 从一张照片开始

给 Codex 一张夜景，要求它保留蓝调时刻，同时考虑建筑的几何结构。工作室先显影，再分别尝试环境色、局部冷暖和黑白构图。每条路线都能回到底稿重做。遇到看不清的蒙版边缘或过曝灯牌，可以在报告里回看对应阶段和原像素切片。

| 阶段 | 软件与操作 | 留下的文件 |
| --- | --- | --- |
| 接收与显影 | 只读归档、校验原件、Camera Raw 或 Photoshop 打开副本 | 元数据、显影 PSD、直方图 |
| 底稿与分支 | 调整层、独立蒙版、可选智能滤镜 | 各阶段 PSD、处理计划、主机日志 |
| 复审与修改 | 观察缩图、适屏图、100% 切片和差异，检查溢出与纹理 | 技术指标、复审结论、回退历史 |
| 交付 | 检查共同底稿、评分和分享副本 | 离线对比页、sRGB JPEG、按需 TIFF |

Codex 根据预览做审美判断。命令行负责执行单个阶段并记录结果。没有视觉复审的试稿不能通过交付检查。没有运行时后台监控或自动训练。

## 安装

需要 Windows、64 位 Python 3.12 和可通过 COM 调用的桌面版 Photoshop。RAW 需要 Camera Raw。Nik、Photoshop MCP 和兼容的桌面交互工具按需配置。软件、商业插件、原厂动作、授权和照片均需自行准备。

在 PowerShell 里运行以下命令。

```powershell
git clone https://github.com/fanghmzekai-prog/FANLESS-Photo-Studio-V2.git FANLESS-Photo-Studio-V3
cd FANLESS-Photo-Studio-V3
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests\run.py
.\studio.cmd status
.\studio.cmd doctor
```

`doctor` 会连接或启动 Photoshop。看到 Nik 项目显示 `MISSING` 时，先用原生工具。测试环境为 Photoshop 25.9.0、Camera Raw 17.1 和 Nik Collection 5.5.0。其他版本先检查插件事件与返回像素。新版窗口、输出锐化、高 ISO 降噪对比和多曝光 HDR 都需按实际环境验证。

在 Codex 打开克隆的仓库，保留完整的 [Skill 目录结构](.agents/skills/fanless-photo-studio-v3/SKILL.md)。给出本地照片路径，例如下面这条指令。

> $fanless-photo-studio-v3 用 STUDIO 修这张照片。让云隙成为第一眼落点，保留楼群暗部的层次。交三版、分层 PSD 和对比报告。

只试一次小样时，可用下面的命令生成第一阶段的显影与校样。将示例文件名替换为自己的路径。正式输出省略 `--max`。

```powershell
.\studio.cmd start ".\example.nef" --mode QUICK --max 1120
```

命令会打印任务编号和校样路径。先检查真实预览，再按[执行协议](.agents/skills/fanless-photo-studio-v3/references/workflow.md)完成复核、底稿、分支和报告。插件弹窗处理期间不要重复提交命令，等待 Photoshop 返回。

## 桌面端

安装依赖后双击 FANLESS-V3.cmd。拖入照片，选择模式，按「开始显影」。无 ICC 的输入只有在确定色彩解释时才勾选 sRGB。已有任务可直接拖入含 heads.json 的目录。通过「复制续修指令」在 Codex 会话中继续创作，工作台自动刷新各版预览。并排时左侧是对照，右侧是当前选择，按 100% 后可分别拖动。检查色彩和打印软打样请用 Photoshop。打开阶段 PSD 后另存副本再修改，避免破坏历史校验。

本机桌面程序可独立进行显影、查看和偏好管理。后续视觉决策依赖能看图和操作工具的 Codex 会话。没有内置模型、自动提交会话或无人值守确认插件窗口的功能。多个版本或多个克隆不可同时控制同一 Photoshop。

## 六种工作模式

| 模式 | 适用场景 |
| --- | --- |
| STUDIO | 默认至少三版，比较真实自然、视觉强化和艺术表达 |
| QUICK | 单版交付，保留底稿和复核 |
| MASTER | 每版至少两轮创作，按输出介质检查局部与纹理 |
| COMPETITION | 记录当届规则，限制改变场景的操作，未指定比赛时保留未核对声明 |
| CREATIVE | 探索更强的色彩和结构，真实元素变更须另行授权 |
| BATCH | 先做全组联排，确定共同方向和单张例外 |

## 文件、隐私与测试

- `jobs/` 存放只读归档、工作副本和各版文件。打开最新 `delivery-*/index.html`，可比较成片、查看评分并定位对应 PSD。整个目录可能含相机序列号、GPS、原件和本机路径。
- `profiles/` 保存明确反馈和本地插件参数。`series/` 保存组照计划。这些目录以及各类照片默认不进入 Git。分享前请检查画面和文件名，优先选择清理了元数据的 `*-sRGB.jpg`。
- 项目脚本在本机调用 Photoshop。使用带视觉能力的外部客户端前，请核对其预览处理与数据设置。不要把私密照片、日志或商业预设提交到仓库或 Issue。
- [离线测试](tests/run.py)使用临时图表和模拟主机检查分支、版本、审核、ICC 与离线报告，不需要商业软件。Photoshop 的真实渲染和插件窗口需另用合法授权环境测试。
- 欢迎提交可复现的问题，注明软件版本、出错阶段、已脱敏的错误信息和重现步骤。
