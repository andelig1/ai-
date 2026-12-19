# 《トリック・オア・アリス》简体中文补丁

本补丁包含中文界面和部分人工润色的剧情，基于 [ahhhh-ara 的初译](https://github.com/ahhhh-ara/ai-) 制作。需要 Windows 和完整的日文游戏。

## 首次安装

1. 退出游戏，复制一份完整游戏，保留日文原版。建议在游戏副本所在磁盘预留至少 5 GB 空间。
2. [下载补丁分支的 ZIP](https://github.com/andelig1/ai-/archive/refs/heads/l10n/patch-cn.zip) 并解压。确认 `机翻补丁/package.dat` 约为 **2 GB**。如果只有几百字节，按下方说明获取底包。
3. 把 **整个「机翻补丁」文件夹** 放进游戏副本根目录，和 `TrickOrAlice.exe` 并排。不要把文件夹里的文件直接覆盖到游戏目录。
4. 双击 `机翻补丁/安装汉化.bat`，等待窗口显示「安装完成」。脚本会合成并校验剧情包，备份即将替换的文件，再安装汉化。
5. 回到游戏根目录，双击 **TrickOrAlice ch.exe** 启动中文版。

安装前的目录结构应如下所示。

```text
游戏副本/
├─ TrickOrAlice.exe
├─ TrickOrAlice-app.xml
├─ sound.dat
├─ package.dat
└─ 机翻补丁/
   ├─ 安装汉化.bat
   ├─ build.bat
   ├─ patch.bin
   ├─ package.dat
   ├─ system.dat
   ├─ TrickOrAlice.swf
   └─ TrickOrAlice ch.exe
```

**两个 package.dat 用途不同。** 补丁文件夹内的是初译底包，游戏根目录内的是实际运行的剧情包。请保留补丁文件夹，以便以后增量更新。

## 更新

退出游戏。若本次只更新了正文，下载最新版 [patch.bin](https://github.com/andelig1/ai-/raw/refs/heads/l10n/patch-cn/机翻补丁/patch.bin)，替换 `机翻补丁` 内的同名文件，再双击「安装汉化.bat」。增量包含此前的正文改动，可以跨版本更新。

若界面或安装脚本也有更新，请同步更新补丁文件夹内的相应文件。重复安装相同版本会跳过相同文件。自行修改过的剧情会被补丁版本替换，安装前请另存工作稿。

## 恢复旧版本

退出游戏，在游戏根目录找到对应时间的 `patch-backup-年月日-时分秒-毫秒` 文件夹。

1. 将其中不带 `.added` 后缀的文件复制回游戏根目录，覆盖同名文件。
2. `.added` 标记表示该文件是本次安装新增的。例如看到 `TrickOrAlice ch.exe.added`，就移走游戏根目录的 `TrickOrAlice ch.exe`。不要复制标记文件。
3. 如果需要回退多次更新，按备份时间从新到旧依次恢复。备份仅包含该次替换的文件，不包含存档。

## 常见问题

- **下载的底包只有几百字节**　这是 Git LFS 指针。安装 Git 和 Git LFS 后，在空目录打开终端，执行下方命令。完成后使用 `alice-cn` 里的「机翻补丁」文件夹。
- **找不到游戏文件**　检查「机翻补丁」的上一级是否直接包含 `TrickOrAlice.exe`，不要多套一层 ZIP 解压目录。
- **校验失败**　不要手动覆盖游戏文件。检查底包是否完整，并重新下载提示出错的文件。
- **只想生成完整补丁**　双击 `build.bat`，四个文件会生成到 `ready` 文件夹中。这个入口不会安装到游戏。

```powershell
git lfs install
git clone --single-branch --branch l10n/patch-cn https://github.com/andelig1/ai-.git alice-cn
git -C alice-cn lfs pull
```
