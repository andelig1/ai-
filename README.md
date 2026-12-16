# Trick or Alice 简体中文补丁

以 [ahhhh-ara/ai-](https://github.com/ahhhh-ara/ai-) 的 fc0d271 为基线。供安装的四个文件都在 [机翻补丁](机翻补丁/安装说明.txt) 中。界面文件已打包，安装无需重建。

1. 使用 Git LFS 检出仓库。将完整游戏副本放在仓库的同级目录 play_cn，保留日文原版。
2. 退出游戏，双击「安装汉化.bat」（Python 3.9+），也可以把其他游戏副本目录拖到批处理上。安装器会备份有变化的文件，保留未知版本的剧情包。如需手动安装，请阅读补丁中的说明。
3. 启动 play_cn/TrickOrAlice ch.exe。存档可能与日版共用。

## 维护

- 在仓库目录执行 python tools/ui.py，从 Git 基线重建机翻补丁/system.dat。需要 Windows、微软雅黑、Python 3 和 PowerShell 7。之后运行 python install.py 同步到本地游戏。
- 日文原版目录『トリック･オア･アリス』也放在仓库旁边。首次校对时若尚无 work 目录，执行 python tools/edit.py extract 初始化。已有工作稿请跳过。review 中的初校备注只用于初始化，不写入游戏。
- 双击「汉化编辑器.bat」，Ctrl+S 保存到仓库外的 work/zh，F5 从补丁基线构建到 play_cn/package.dat，仅供本地测试。编辑器不会自动提交或发布工作稿。
- 仓库不包含日文原版、个人存档或本地工作目录。请勿把 play_cn 整个上传。
