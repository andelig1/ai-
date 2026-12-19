@echo off
setlocal
pushd "%~dp0"
powershell.exe -NoProfile -Command "& { $ErrorActionPreference='Stop'; $code=[IO.File]::ReadAllText('build.bat'); & ([scriptblock]::Create($code.Substring($code.LastIndexOf('# SCRIPT')+8))) }"
set "result=%errorlevel%"
if errorlevel 1 (echo Build failed. Check package.dat and patch.bin.) else (echo Done. Copy the files from the ready folder to your game copy.)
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
$base = [IO.Path]::GetFullPath('package.dat')
if ((Get-PatchHash $base) -ne '575cfe2cc258e3fcb5b1ad1ecfdf5fa0f464756b6ea341a7dc9cd61585c8594d') { throw 'Invalid base package.dat. Run git lfs pull.' }
$dir = [IO.Directory]::CreateDirectory([IO.Path]::GetFullPath('ready')).FullName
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
    if ((Get-PatchHash $tmp) -ne $expected) { throw 'Package checksum mismatch' }
    foreach ($name in 'system.dat','TrickOrAlice.swf','TrickOrAlice ch.exe') {
        [IO.File]::Copy($name,[IO.Path]::Combine($dir,$name),$true)
    }
    $outputPath = [IO.Path]::Combine($dir,'package.dat')
    if ([IO.File]::Exists($outputPath)) { [IO.File]::Replace($tmp,$outputPath,[NullString]::Value) }
    else { [IO.File]::Move($tmp,$outputPath) }
} finally { [IO.File]::Delete($tmp) }
