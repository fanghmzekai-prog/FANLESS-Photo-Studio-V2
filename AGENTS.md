# FANLESS Photo Studio V3

在本目录请求修图时读 .agents/skills/fanless-photo-studio-v3/SKILL.md。工作区独立，旧项目、输入原件及其 XMP、已打开的用户文档、用户动作与预设都不可覆盖。只在本机运行，不外传照片或 EXIF。收到新需求时先读 jobs 下对应任务的 heads.json、最近复核和 profiles 中用户明确反馈。

本机入口为 studio.cmd。Photoshop 同一时间只能由一个任务写入。先看 status，出现 WAIT_NIK 时仅观察对应插件，直到主程序返回。任何交互前核对工作副本名称与窗口。已标为失败、缺少实际预览或没有视觉复审的图都不能评为成片。

新能力先用独立小样验证，记录本地证据并更新技能内的能力矩阵。脚本在 .agents/skills/fanless-photo-studio-v3/scripts，修改后运行 tests/run.py、可用时运行 skill-creator 的 quick_validate.py 和相关实图测试。保留被否决的试稿记录，不把临时成功写成普遍能力。
