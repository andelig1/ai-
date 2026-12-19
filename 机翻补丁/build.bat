@echo off
setlocal
pushd "%~dp0" || exit /b 1
powershell.exe -NoProfile -Command "& { $ErrorActionPreference='Stop'; $code=[IO.File]::ReadAllText('build.bat'); & ([scriptblock]::Create($code.Substring($code.LastIndexOf('# SCRIPT')+8))) }"
set "result=%errorlevel%"
if errorlevel 1 echo Failed. See details above.
if "%result%"=="0" if not defined ALICE_INSTALL echo Done. Copy the files from the ready folder to your game copy.
popd
if not defined PATCH_TEST pause
exit /b %result%
# SCRIPT
function Get-PatchHash($file) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($file)
    try { return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
    finally { $stream.Dispose(); $sha.Dispose() }
}
$install = $env:ALICE_INSTALL -eq '1'
$game = [IO.Path]::GetFullPath('..')
$names = @('TrickOrAlice.swf','TrickOrAlice ch.exe','system.dat','package.dat')
if ($install) {
    foreach ($name in 'TrickOrAlice-app.xml','TrickOrAlice.exe','sound.dat','package.dat') {
        if (![IO.File]::Exists([IO.Path]::Combine($game,$name))) {
            throw "找不到 $name 。请把整个补丁文件夹放在游戏根目录内。"
        }
    }
    foreach ($exe in 'TrickOrAlice','TrickOrAlice ch') {
        foreach ($proc in [Diagnostics.Process]::GetProcessesByName($exe)) {
            if ($proc.MainModule.FileName -eq [IO.Path]::Combine($game,$exe+'.exe')) { throw '请先退出游戏。' }
        }
    }
    [Console]::WriteLine("正在校验并合成补丁，请稍候。目标目录 $game")
}
$base = [IO.Path]::GetFullPath('package.dat')
if ((Get-PatchHash $base) -ne '575cfe2cc258e3fcb5b1ad1ecfdf5fa0f464756b6ea341a7dc9cd61585c8594d') { throw '初译底包缺失或损坏。请检查 package.dat，使用 Git 下载时请执行 git lfs pull。' }
$dir = [IO.Path]::GetFullPath('ready')
if ($install) { $dir = [IO.Path]::Combine($game, [IO.Path]::GetRandomFileName()) }
$dir = [IO.Directory]::CreateDirectory($dir).FullName
try {
$tmp = [IO.Path]::Combine($dir,[IO.Path]::GetRandomFileName())
try {
    $patch = [IO.BinaryReader]::new([IO.File]::OpenRead('patch.bin'))
    $source = [IO.File]::OpenRead($base)
    $dest = [IO.File]::Create($tmp)
    try {
        $expected = [BitConverter]::ToString($patch.ReadBytes(32)).Replace('-','')
        $buf = [byte[]]::new(1048576)
        while ($patch.BaseStream.Position -lt $patch.BaseStream.Length) {
            $offset = $patch.ReadInt32()
            $left = $patch.ReadInt32()
            if ($offset -lt 0) { $inputFile = $patch.BaseStream }
            else { $inputFile = $source; $source.Position = $offset }
            while ($left -gt 0) {
                $n = $inputFile.Read($buf,0,[Math]::Min($left,$buf.Length))
                if ($n -le 0) { throw 'Unexpected end of patch data' }
                $dest.Write($buf,0,$n)
                $left -= $n
            }
        }
    } finally { $dest.Dispose(); $source.Dispose(); $patch.Dispose() }
    if ((Get-PatchHash $tmp) -ne $expected) { throw '剧情包校验失败，请重新下载 patch.bin。' }
    foreach ($name in 'system.dat','TrickOrAlice.swf','TrickOrAlice ch.exe') {
        [IO.File]::Copy($name,[IO.Path]::Combine($dir,$name),$true)
    }
    $outputPath = [IO.Path]::Combine($dir,'package.dat')
    if ([IO.File]::Exists($outputPath)) { [IO.File]::Replace($tmp,$outputPath,[NullString]::Value) }
    else { [IO.File]::Move($tmp,$outputPath) }
} finally { [IO.File]::Delete($tmp) }
if (!$install) { return }
$hashes = @{
    'package.dat' = $expected
    'system.dat' = '6B48CE69C4BEF39162E772F365F564C1933D16BCA06F845EFCF2549495824276'
    'TrickOrAlice.swf' = '33754226AD572A2106832F4CCAD843B160DE3AE86E432836724CDA1A53C28B43'
    'TrickOrAlice ch.exe' = 'D056A2E22BB5B85BB7DC572B809E45F81C8ADB3882E92B0746F6D540DDD7F62F'
}
$plan = @()
foreach ($name in $names) {
    $file = [IO.Path]::Combine($dir,$name)
    $target = [IO.Path]::Combine($game,$name)
    if ($name -ne 'package.dat' -and (Get-PatchHash $file) -ne $hashes[$name]) { throw "$name 校验失败，请重新下载补丁。" }
    if ([IO.File]::Exists($target) -and (Get-PatchHash $target) -eq $hashes[$name]) { continue }
    $plan += $name
}
if (!$plan.Count) { [Console]::WriteLine('已是当前版本，无需重复安装。'); return }
$backup = [IO.Directory]::CreateDirectory([IO.Path]::Combine($game, 'patch-backup-'+[DateTime]::Now.ToString('yyyyMMdd-HHmmss-fff'))).FullName
[Console]::WriteLine("备份目录 $backup")
$done = [Collections.Generic.Stack[string]]::new()
try {
    foreach ($name in $plan) {
        $file = [IO.Path]::Combine($dir,$name)
        $target = [IO.Path]::Combine($game,$name)
        $old = [IO.Path]::Combine($backup,$name)
        if ([IO.File]::Exists($target)) { [IO.File]::Replace($file,$target,$old) }
        else {
            [IO.File]::WriteAllText($old+'.added','New file')
            [IO.File]::Move($file,$target)
        }
        $done.Push($name)
    }
} catch {
    [Console]::WriteLine('安装中断，正在恢复。若恢复失败，请使用上方备份目录。')
    while ($done.Count) {
        $name = $done.Pop()
        $old = [IO.Path]::Combine($backup,$name)
        $target = [IO.Path]::Combine($game,$name)
        if ([IO.File]::Exists($old)) { [IO.File]::Copy($old,$target,$true) }
        else { [IO.File]::Delete($target) }
    }
    throw
}
[Console]::WriteLine('安装完成。请启动游戏目录中的 TrickOrAlice ch.exe。')
} finally {
    if ($install) {
        foreach ($name in $names) { [IO.File]::Delete([IO.Path]::Combine($dir,$name)) }
        [IO.Directory]::Delete($dir)
    }
}
