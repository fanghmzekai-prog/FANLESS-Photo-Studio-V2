# FANLESS Photo Studio V2

**用同一份 RAW 底稿，探索三种不同的摄影表达。**

A Windows Codex skill for local Photoshop editing, Camera Raw development, optional Nik filters and visual proofing. Each version keeps its own layered PSD, review history and color-managed JPEG.

[执行协议](.agents/skills/fanless-photo-studio-v2/references/workflow.md) · [风格与题材](.agents/skills/fanless-photo-studio-v2/references/vision.md) · [Nik 实测矩阵](.agents/skills/fanless-photo-studio-v2/references/nik.md) · [MIT](LICENSE)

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
git clone https://github.com/fanghmzekai-prog/FANLESS-Photo-Studio-V2.git
cd FANLESS-Photo-Studio-V2
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests\run.py
.\studio.cmd status
.\studio.cmd doctor
```

`doctor` 会连接或启动 Photoshop。看到 Nik 项目显示 `MISSING` 时，先用原生工具。测试环境为 Photoshop 25.9.0、Camera Raw 17.1 和 Nik Collection 5.5.0。其他版本先检查插件事件与返回像素。新版窗口、输出锐化、高 ISO 降噪对比和多曝光 HDR 都需按实际环境验证。

在 Codex 打开克隆的仓库，保留完整的 [Skill 目录结构](.agents/skills/fanless-photo-studio-v2/SKILL.md)。给出本地照片路径，例如：

> $fanless-photo-studio-v2 用 STUDIO 修这张照片。让云隙成为第一眼落点，保留楼群暗部的层次。交三版、分层 PSD 和对比报告。

只试一次小样时，可用下面的命令生成第一阶段的显影与校样。将示例文件名替换为自己的路径。正式输出省略 `--max`。

```powershell
.\studio.cmd start ".\example.nef" --mode QUICK --max 1120
```

命令会打印任务编号和校样路径。先检查真实预览，再按[执行协议](.agents/skills/fanless-photo-studio-v2/references/workflow.md)完成复核、底稿、分支和报告。插件弹窗处理期间不要重复提交命令，等待 Photoshop 返回。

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
