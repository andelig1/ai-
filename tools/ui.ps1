using namespace System.Drawing
using namespace System.Drawing.Drawing2D
$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/../.."
Add-Type -AssemblyName System.Drawing
$src="$pwd/work/ui_src"
$out="$pwd/work/ui_cn"
$names=[Collections.Generic.List[string]]::new()
$family=[FontFamily]::new('Microsoft YaHei')
$brown='70472E'
function Open-Layer($k){
 $script:key=$k
 $orig=[Bitmap]::FromFile("$src/$k.png")
 $script:b=[Bitmap]::new($orig.Width,$orig.Height)
 $script:g=[Graphics]::FromImage($b)
 $g.DrawImageUnscaled($orig,0,0)
 $orig.Dispose()
 $g.SmoothingMode='AntiAlias'
}
function Save-Layer {
 $g.Dispose()
 $b.Save("$out/$key.png",[Imaging.ImageFormat]::Png)
 $b.Dispose()
 $names.Add("$key.png")
}
function Clear-Label($x,$y,$w,$h,$col=[Color]::Transparent){
 $g.SmoothingMode='None'
 $g.CompositingMode='SourceCopy'
 $br=[SolidBrush]::new($col)
 $g.FillRectangle($br,[int]$x,[int]$y,[int]$w,[int]$h)
 $br.Dispose()
 $g.CompositingMode='SourceOver'
 $g.SmoothingMode='AntiAlias'
}
function Write-Label($text,$cx,$cy,$size,$color=$brown,$style=1,$edge='',$penWidth=2){
 $p=[GraphicsPath]::new()
 $p.AddString($text,$family,$style,$size,[PointF]::Empty,[StringFormat]::GenericTypographic)
 $r=$p.GetBounds()
 $m=[Matrix]::new()
 $m.Translate(($cx-$r.X-$r.Width/2),($cy-$r.Y-$r.Height/2))
 $p.Transform($m)
 if($edge){
  $pen=[Pen]::new([ColorTranslator]::FromHtml("#$edge"),$penWidth)
  $pen.LineJoin='Round'
  $g.DrawPath($pen,$p)
  $pen.Dispose()
 }
 $br=[SolidBrush]::new([ColorTranslator]::FromHtml("#$color"))
 $g.FillPath($br,$p)
 $br.Dispose();$m.Dispose();$p.Dispose()
}
Open-Layer cfg_window_base
foreach($v in @(@(49,132,79,'显示设置'),@(49,287,79,'文字设置'),@(49,450,97,'其他设置'),@(429,132,79,'声音设置'))){
 $x,$y,$w,$label=$v
 Clear-Label $x $y $w 20
 Write-Label $label ($x+$w/2) ($y+10) 18 'A83549'
}
foreach($v in @(@(142,167,'显示模式'),@(142,195,'画面特效'),@(142,222,'对话框透明度'),@(143,323,'文字显示速度'),@(143,353,'自动播放速度'),@(143,382,'跳过模式'),@(192,488,'后台继续运行'),@(192,518,'鼠标指针'),@(489,485,'显示女主头像'),@(539,164,'背景音乐'),@(539,232,'音效'),@(539,299,'H场景音效'),@(539,367,'系统音效'),@(539,434,'角色语音'))){
 $x,$y,$label=$v
 $w=if($x -eq 192){170}elseif($x -eq 489){155}elseif($x -eq 539){130}else{113}
 Clear-Label ($x-$w) ($y-10) ($w+2) 20
 Write-Label $label ($x-$label.Length*8.5) $y 17
}
Save-Layer
Open-Layer vcfg_base
$i=0
foreach($label in '爱丽丝：水无濑 亚理纱','黑兔：水无濑 静久','柴郡：黑谷 南绪','暗影：上条 远夜','莱特：上条 朝雾','圆：如月 莲','克罗诺：时任 司','泰姆','伊丽莎白','红心女王'){
 $x=if($i -lt 5){193}else{587}
 $y=@(120,207,292,381,467)[$i%5]
 $w=if($i -lt 5){170}else{148}
 Clear-Label $x ($y-9) $w 19 ($b.GetPixel(($x+3),($y+17)))
 $start=if($i -lt 5){194}else{570}
 $line=@(131,218,304,392,477)[$i%5]
 Clear-Label $start ($line-3) 165 5 ($b.GetPixel(($x+3),($y+17)))
 for($xx=$start;$xx -lt $start+165;$xx+=2){Clear-Label $xx $line 1 1 ([Color]::FromArgb(255,155,210,215))}
 Write-Label $label ($x+$w/2) $y 15 '148DB6'
 $i++
}
Save-Layer
# Match the vertical stripes under the name fields.
function Reset-Stripe($x,$y,$w,$h){
 for($j=$x;$j -lt $x+$w;$j++){
  $c=$b.GetPixel($j,($y-1))
  Clear-Label $j $y 1 $h $c
 }
}
Open-Layer namecheck_base
Reset-Stripe 161 62 145 27
 $rose=[Bitmap]::FromFile("$src/inputname_base.png")
 for($i=128;$i -lt 161;$i++){for($j=62;$j -lt 89;$j++){$b.SetPixel($i,$j,$rose.GetPixel($i,$j))}}
 $rose.Dispose()
# Keep the lower rose visible where the original question ended.
for($x=343;$x -lt 433;$x++){
 for($y=148;$y -lt 174;$y++){
  if($b.GetPixel($x,$y).G -lt 219){
   $above=$b.GetPixel($x,147)
   $below=$b.GetPixel($x,174)
   $b.SetPixel($x,$y,$(if($y -lt 160){$above}else{$below}))
  }
 }
}
Write-Label '你的名字是？' 209 75 23 $brown 0
Save-Layer
Open-Layer commentedit_base
Reset-Stripe 274 47 159 26
Write-Label '编辑存档备注' 349 60 19 'FFFFFF' 1 '98836F' 2
Save-Layer
Open-Layer inputname_base
Reset-Stripe 160 34 261 71
Write-Label '你是爱丽丝吗？' 297 52 25 'FFFFFF' 1 '94826A' 2.5
Write-Label '不，我叫……' 297 90 23 'FFFFFF' 1 '94826A' 2.5
Save-Layer
$prompts=@{exit='确定要退出游戏吗？';title='确定要返回标题画面吗？';save='确定要覆盖这个存档吗？';load='确定要读取这个存档吗？';qsave='确定要快速存档吗？';qload='确定要读取快速存档吗？'}
foreach($k in $prompts.Keys){
 Open-Layer "alert_$k"
 $g.Clear([Color]::Transparent)
 Write-Label $prompts[$k] 230 23 29 'FFFFFF' 1 '937E65' 4
 Save-Layer
}
$buttons=@{
 cfg_back='返回游戏';cfg_config='返回设置';cfg_title='返回标题';cfg_exit='退出游戏';cfg_default='恢复默认设置'
 return_album='返回鉴赏菜单';return_art='返回画廊';srlist_back='返回场景回放'
 cfg_design='自定义';cfg_system='系统默认';cfg_window='窗口';cfg_fullscreen='全屏'
 cfg_skip_disable='仅跳过已读文本';cfg_skip_enable='全部跳过';cfg_voicecfg='语音设置'
 cfg_normal='普通';cfg_fast='快';cfg_fastest='最快';cfg_slow='慢';cfg_on='开';cfg_off='关';vcfg_on='开';vcfg_off='关'
 alert_yes='是';alert_no='否';alert_ok='确定';alert_cancel='取消';alert_default='默认名'
 sl_next='下一个选项';sl_prev='上一个选项'
}
foreach($file in Get-ChildItem "$src/*.png"){
 $k=$file.BaseName
 $id=$k -replace '_(button|over|push|selected|down)$',''
 if(!$buttons.ContainsKey($id)){continue}
 Open-Layer $k
 $w=$b.Width;$h=$b.Height
 $fg=$brown;$size=14;$style=0
 $l=8;$t=7;$r=8;$bottom=7
 if($h -eq 39){
  $l=12;$r=12;$t=10;$bottom=10
  if($id.StartsWith('alert')){$size=17}else{$fg='D839C8';$size=14;$style=1}
 }elseif($id -eq 'cfg_voicecfg'){
  $l=6;$r=6;$t=6;$bottom=6;$size=12
 }elseif($id.StartsWith('sl_')){
  $l=9;$r=9;$t=8;$bottom=8;$size=13;$fg='14709F'
 }elseif($id.StartsWith('vcfg')){
  $t=5;$bottom=5;$size=11;$fg='4566B0'
 }elseif($id.StartsWith('cfg_skip')){$size=13}
 if($k -match '_(selected|down|push)$'){$fg='FFFFFF'}
 if($id -eq 'cfg_fullscreen'){$l=7;$r=7}
 $bg=$b.GetPixel(($l-1),[int]($h/2))
 if($id -eq 'cfg_system' -or $id -eq 'cfg_fullscreen'){
  $bg=if($k.EndsWith('_selected')){[Color]::FromArgb(244,100,112)}else{[Color]::FromArgb(248,244,232)}
 }
 if($id -eq 'cfg_voicecfg'){$t=5;$bottom=5}
 if($id.StartsWith('sl_')){$t=7;$bottom=7}
 Clear-Label $l $t ($w-$l-$r) ($h-$t-$bottom) $bg
 Write-Label $buttons[$id] ($w/2) ($h/2) $size $fg $style
 Save-Layer
}
$names | Set-Content "$out/resources.txt"
