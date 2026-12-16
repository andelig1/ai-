using namespace System.Drawing
Set-Location "$PSScriptRoot/../.."
$b=[Bitmap]::new(800,600)
$g=[Graphics]::FromImage($b)
function Place-Asset($k,$x,$y){
 $p="work/ui_cn/$k.png"
 if(!(Test-Path $p)){$p="work/ui_src/$k.png"}
 $im=[Bitmap]::FromFile((Resolve-Path $p))
 $g.DrawImageUnscaled($im,$x,$y)
 $im.Dispose()
}
Place-Asset cfg_base 0 0
Place-Asset cfg_window_alpha 12 105
Place-Asset cfg_window_base 0 0
$x=185
foreach($k in 'back_button','title','exit','default'){Place-Asset "cfg_$k" $x 35;$x+=149}
Place-Asset cfg_fullscreen 148 151
Place-Asset cfg_window_selected 254 151
Place-Asset cfg_on_selected 148 181
Place-Asset cfg_off 202 181
foreach($y in 308,339){
 $x=147
 foreach($k in 'slow','normal_selected','fast','fastest'){Place-Asset "cfg_$k" $x $y;$x+=61}
}
Place-Asset cfg_skip_disable_selected 147 366
Place-Asset cfg_skip_enable 147 396
Place-Asset cfg_voicecfg 551 422
foreach($y in 150,218,287,356){Place-Asset cfg_on_selected 551 $y;Place-Asset cfg_off 605 $y}
Place-Asset cfg_on 195 476
Place-Asset cfg_off_selected 249 476
Place-Asset cfg_on_selected 493 472
Place-Asset cfg_off 547 472
Place-Asset cfg_design 195 505
Place-Asset cfg_system_selected 298 505
$b.Save("$pwd/work/layout.png")
$g.Dispose();$b.Dispose()
$b=[Bitmap]::new(520,1120)
$g=[Graphics]::FromImage($b)
$g.Clear([Color]::LightGray)
$i=0
foreach($k in (Get-Content work/ui_cn/resources.txt |Where-Object {$_ -notmatch '_base|^alert_(load|save|qload|qsave|exit|title)'} |Sort-Object {$_ -replace '(_over|_push|_down|_selected|_button)?.png$',''})){
 Place-Asset ($k -replace '.png$','') (($i%3)*173) ([math]::Floor($i/3)*40)
 $i++
}
$b.Save("$pwd/work/states.png")
$g.Dispose();$b.Dispose()
