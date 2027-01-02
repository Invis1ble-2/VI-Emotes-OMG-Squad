#Requires -Version 5.1
# NewJeans 5P Squad (VI-Emotes) Zero-Dependency GUI Installer for Windows 10/11
# Handles: Prerequisite detection, 1-click VISE / VI-Emotes v2.0.1 install (online or local ZIP),
#          song selection (OMG / Ditto / ETA / Attention / Supernatural / Hype Boy), safe idempotent Luau script patching,
#          256 KiB VISE limit check, 157-emote menu cap guard, and 1-click backup restore / uninstall.

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.IO.Compression.FileSystem
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Enable DPI awareness so UI stays sharp on 125% / 150% / 200% Windows scaling
try {
    Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public static class DpiHelper {
    [DllImport("user32.dll")]
    public static extern bool SetProcessDPIAware();
}
"@
    [void][DpiHelper]::SetProcessDPIAware()
} catch {}

[System.Windows.Forms.Application]::EnableVisualStyles()

# ---------------------------------------------------------------------------
# Constants & Song Manifest
# ---------------------------------------------------------------------------
$Script:RepoDir       = Split-Path -Parent $MyInvocation.MyCommand.Path
$Script:ModScriptsDir = Join-Path $Script:RepoDir "mod\scripts"
$Script:ViEmotesTag   = "v2.0.1"
$Script:ViEmotesUrl   = "https://github.com/skicarver522/VI-Emotes/releases/download/v2.0.1/VI-Emotes-v2.0.1.zip"
$Script:ViseLatestApi = "https://api.github.com/repos/letilav0/VISE/releases/latest"
$Script:ViseRelPage   = "https://github.com/letilav0/VISE/releases/latest"
$Script:CnMirror      = "https://ghfast.top/"
$Script:Utf8NoBom     = New-Object System.Text.UTF8Encoding($false)
$Script:Lang          = if ([System.Globalization.CultureInfo]::CurrentUICulture.Name -like "zh*") { "zh" } else { "en" }
$Script:WebClient     = $null
$Script:IsBusy        = $false

$Script:Songs = @(
    @{
        Id         = "omg_c1_m0"
        Key        = "omg"
        TitleZh    = "OMG Squad (5P)  -  前奏 + 第一段副歌 (34s)"
        TitleEn    = "OMG Squad (5P)  -  Intro + Chorus 1 (34s)"
        StageFile  = "lib\omg_c1_stage.luau"
        PosePrefix = "omg_c1_m"
        RdrDir     = "omg_c1_m0"
        RdrEntry   = @'
    -- 5-member NewJeans OMG Chorus 1 full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "omg_c1_m0", label = "NewJeans - OMG Squad (5P)", intro_s = 3.780, loop_s = 30.236, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "omg_c1_stage", radius = 15.0,
        { clip = "omg_c1_m2", x = 0.878, y = -0.078, yaw = 0.0 },
        { clip = "omg_c1_m1", x = 0.525, y = -0.864, yaw = 0.0 },
        { clip = "omg_c1_m3", x = -0.975, y = 0.371, yaw = 0.0 },
        { clip = "omg_c1_m4", x = -0.555, y = -0.496, yaw = 0.0 },
      } },
'@
    },
    @{
        Id         = "ditto_56s_m0"
        Key        = "ditto"
        TitleZh    = "Ditto Squad (5P)  -  56秒摇手 + 第一段副歌 (59s)"
        TitleEn    = "Ditto Squad (5P)  -  Pre-Chorus + Chorus 1 (59s)"
        StageFile  = "lib\ditto_56s_stage.luau"
        PosePrefix = "ditto_56s_m"
        RdrDir     = "ditto_56s_m0"
        RdrEntry   = @'
    -- 5-member NewJeans Ditto 56s Pre-Chorus + Chorus 1 full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "ditto_56s_m0", label = "NewJeans - Ditto Squad (5P)", intro_s = 30.448, loop_s = 28.657, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "ditto_56s_stage", radius = 15.0,
        { clip = "ditto_56s_m2", x = 0.194, y = -0.926, yaw = 0.0 },
        { clip = "ditto_56s_m1", x = 2.261, y = -2.127, yaw = 0.0 },
        { clip = "ditto_56s_m3", x = 0.874, y = -0.694, yaw = 0.0 },
        { clip = "ditto_56s_m4", x = 1.321, y = -1.144, yaw = 0.0 },
      } },
'@
    },
    @{
        Id         = "eta_b_m3"
        Key        = "eta"
        TitleZh    = "ETA Squad (5P)  -  第二段副歌高潮 (32s)"
        TitleEn    = "ETA Squad (5P)  -  Pre-Chorus + Chorus 2 (32s)"
        StageFile  = "lib\eta_b_stage.luau"
        PosePrefix = "eta_b_m"
        RdrDir     = "eta_b_m3"
        RdrEntry   = @'
    -- 5-member NewJeans ETA Chorus 2 full squad choreography (Player=Danielle, Role1/Jason=Hyein, +3 NPCs)
    { id = "eta_b_m3", label = "NewJeans - ETA Squad (5P)", intro_s = 3.556, loop_s = 28.444, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "eta_b_stage", radius = 15.0,
        { clip = "eta_b_m4", x = 0.506, y = 1.064, yaw = 0.0 },
        { clip = "eta_b_m0", x = -1.198, y = 0.520, yaw = 0.0 },
        { clip = "eta_b_m1", x = -1.886, y = 1.365, yaw = 0.0 },
        { clip = "eta_b_m2", x = -0.697, y = 1.721, yaw = 0.0 },
      } },
'@
    },
    @{
        Id         = "attn_b_m0"
        Key        = "attention"
        TitleZh    = "Attention Squad (5P)  -  双副歌高潮无缝循环 (37s)"
        TitleEn    = "Attention Squad (5P)  -  Double Chorus Loop (37s)"
        StageFile  = "lib\attn_b_stage.luau"
        PosePrefix = "attn_b_m"
        RdrDir     = "attn_b_m0"
        RdrEntry   = @'
    -- 5-member NewJeans Attention Double Chorus full squad choreography (Player=Haerin, Role1/Jason=Minji, +3 NPCs)
    { id = "attn_b_m0", label = "NewJeans - Attention Squad (5P)", intro_s = 0.000, loop_s = 36.571, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = false, loop_wav = true, is_new = true,
      group = { stage = "attn_b_stage", radius = 15.0,
        { clip = "attn_b_m1", x = -1.269, y = -1.431, yaw = 0.0 },
        { clip = "attn_b_m2", x = -0.593, y = -0.901, yaw = 0.0 },
        { clip = "attn_b_m3", x = 0.767, y = -1.836, yaw = 0.0 },
        { clip = "attn_b_m4", x = 1.245, y = -1.256, yaw = 0.0 },
      } },
'@
    },
    @{
        Id         = "supernatural_c1_m0"
        Key        = "supernatural"
        TitleZh    = "Supernatural Squad (5P)  -  8 拍入场 + 64 拍副歌 (40s)"
        TitleEn    = "Supernatural Squad (5P)  -  8-Beat Intro + 64-Beat Chorus (40s)"
        StageFile  = "lib\supernatural_c1_stage.luau"
        PosePrefix = "supernatural_c1_m"
        RdrDir     = "supernatural_c1_m0"
        RdrEntry   = @'
    -- 5-member NewJeans Supernatural full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "supernatural_c1_m0", label = "NewJeans - Supernatural Squad (5P)", intro_s = 4.39950, loop_s = 35.22936, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "supernatural_c1_stage", radius = 15.0,
        { clip = "supernatural_c1_m2", x = 2.884, y = 0.989, yaw = 0.0 },
        { clip = "supernatural_c1_m1", x = 3.842, y = 0.971, yaw = 0.0 },
        { clip = "supernatural_c1_m3", x = 4.754, y = 0.547, yaw = 0.0 },
        { clip = "supernatural_c1_m4", x = 1.865, y = 1.048, yaw = 0.0 },
      } },
'@
    },
    @{
        Id         = "hypeboy_c1_m0"
        Key        = "hypeboy"
        TitleZh    = "Hype Boy Squad (5P)  -  8 拍入场 + 64 拍副歌 (43s)"
        TitleEn    = "Hype Boy Squad (5P)  -  8-Beat Intro + 64-Beat Chorus (43s)"
        StageFile  = "lib\hypeboy_c1_stage.luau"
        PosePrefix = "hypeboy_c1_m"
        RdrDir     = "hypeboy_c1_m0"
        RdrEntry   = @'
    -- 5-member NewJeans Hype Boy full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "hypeboy_c1_m0", label = "NewJeans - Hype Boy Squad (5P)", intro_s = 4.80000, loop_s = 38.40000, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "hypeboy_c1_stage", radius = 15.0,
        { clip = "hypeboy_c1_m2", x = 0.582, y = -0.082, yaw = 0.0 },
        { clip = "hypeboy_c1_m1", x = 0.372, y = 1.143, yaw = 0.0 },
        { clip = "hypeboy_c1_m3", x = -0.183, y = 0.797, yaw = 0.0 },
        { clip = "hypeboy_c1_m4", x = 0.849, y = 0.796, yaw = 0.0 },
      } },
'@
    }
)

# ---------------------------------------------------------------------------
# Bilingual Strings (ZH / EN)
# ---------------------------------------------------------------------------
$Script:Text = @{
    zh = @{
        WinTitle          = "NewJeans 5P 团舞 Mod 一键安装器 (VI-Emotes)"
        HeaderTitle       = "NewJeans 5P 团舞合集  ·  一键安装器"
        HeaderSub         = "GTA VI (1.0.2.1)  ·  前置体检 / 前置安装 / 动作与音源复制 / 脚本自动打补丁"
        LangBtn           = "English"
        GrpTarget         = "1. 选择 VISE 根目录（包含 plugins/ 和 scripts/，如 CoinTosser 的 bin/ 或 VODKA 根目录）"
        BtnBrowse         = "浏览目录..."
        BtnCheck          = "重新检测"
        GrpPrereq         = "2. 前置环境自动检测与安装"
        LblGame           = "游戏进程"
        LblVise           = "VISE 运行底座"
        LblViEmotes       = "VI-Emotes v2.0.1"
        LblSquad          = "NewJeans 团舞状态"
        BtnInstallVise    = "下载并运行 VISE 安装器"
        BtnInstallEmotes  = "在线下载 VI-Emotes"
        BtnLocalEmotes    = "选本地 ZIP 安装"
        ChkMirror         = "国内加速镜像"
        GrpDances         = "3. 选择要安装的团舞与脚本选项"
        ChkTrimCap        = "自动维持 <= 157 个启用动作（防止 VISE 菜单超限，推荐保持勾选）"
        BtnInstall        = "一键安装 / 更新选中曲目"
        BtnUninstall      = "卸载并还原备份"
        BtnCancelDl       = "取消下载"
        GrpLog            = "运行日志"
        StatusNoPath      = "请先选择 VISE 根目录"
        StatusGameFree    = "未运行（可安全安装）"
        StatusGameBusy    = "检测到游戏正在运行！建议先关闭游戏再安装"
        StatusViseOk      = "已安装"
        StatusViseMissing = "未检测到 vise_core.dll / vise-luau.asi"
        StatusEmotesOk    = "已就绪"
        StatusEmotesMiss  = "未安装 VI-Emotes v2.0.1（缺少主脚本或 pose 插件）"
        StatusSquadNone   = "尚未安装"
        StatusSquadPart   = "已安装 {0}/6 首，钩子 {1}"
        HooksOk           = "已接入"
        HooksMiss         = "未接入"
        BrowseDesc        = "请选择你的 VISE 根目录（例如 VODKA 根目录，或 CoinTosser / larp 下的 bin 文件夹）"
        NeedValidDir      = "请先选择一个有效的 VISE 根目录！"
        NeedPrereq        = "尚未检测到 VI-Emotes v2.0.1！`n`n请先点击上方【在线下载 VI-Emotes】或【选本地 ZIP 安装】装好前置，再一键安装团舞。"
        NeedSong          = "请至少勾选一首舞曲！"
        WarnRunning       = "检测到游戏正在运行，覆盖脚本或插件可能不会立即生效甚至导致异常。`n仍要继续安装吗？"
        ConfirmUninstall  = "确定要卸载 NewJeans 5P 团舞并从 .omg_squad.bak 还原原版 VI-Emotes 脚本吗？"
        DoneTitle         = "安装完成"
        DoneMsg           = "安装成功！已部署 {0} 首团舞并自动完成脚本补丁。`n`n游戏内操作：`n• 键盘按住 B（手柄 左方向键 + R3）打开动作轮盘第 1 页`n• 跳舞中按 F7（手柄 右方向键 + R3）开关自由镜头，R 一键回正"
        UninstallDone     = "卸载完成，已还原原版 VI-Emotes 脚本并清理团舞文件。"
    }
    en = @{
        WinTitle          = "NewJeans 5P Squad Installer (VI-Emotes)"
        HeaderTitle       = "NewJeans 5P Squad Pack  ·  1-Click Installer"
        HeaderSub         = "GTA VI (1.0.2.1)  ·  Prereq Check / Auto-Install / Assets / Safe Luau Patching"
        LangBtn           = "简体中文"
        GrpTarget         = "1. Select VISE Root Folder (folder containing plugins/ and scripts/, e.g. CoinTosser\bin or VODKA root)"
        BtnBrowse         = "Browse..."
        BtnCheck          = "Re-Check"
        GrpPrereq         = "2. Prerequisites Check & Auto-Install"
        LblGame           = "Game Process"
        LblVise           = "VISE Runtime"
        LblViEmotes       = "VI-Emotes v2.0.1"
        LblSquad          = "NewJeans Pack"
        BtnInstallVise    = "Download & Run VISE"
        BtnInstallEmotes  = "Download VI-Emotes"
        BtnLocalEmotes    = "Install Local ZIP"
        ChkMirror         = "CN Mirror"
        GrpDances         = "3. Dances & Patch Options"
        ChkTrimCap        = "Keep active emotes <= 157 (prevents VISE Insert menu overflow, recommended)"
        BtnInstall        = "Install / Update Selected"
        BtnUninstall      = "Uninstall & Restore"
        BtnCancelDl       = "Cancel"
        GrpLog            = "Log"
        StatusNoPath      = "Select your VISE root folder first"
        StatusGameFree    = "Not running (safe to install)"
        StatusGameBusy    = "Game is running! Close GTA VI before installing"
        StatusViseOk      = "Installed"
        StatusViseMissing = "Missing vise_core.dll / vise-luau.asi"
        StatusEmotesOk    = "Ready"
        StatusEmotesMiss  = "VI-Emotes v2.0.1 not found (missing plugin or core scripts)"
        StatusSquadNone   = "Not installed yet"
        StatusSquadPart   = "{0}/6 songs installed, hooks {1}"
        HooksOk           = "active"
        HooksMiss         = "missing"
        BrowseDesc        = "Select your VISE root folder (VODKA root or CoinTosser/larp bin folder)"
        NeedValidDir      = "Please select a valid VISE root directory first!"
        NeedPrereq        = "VI-Emotes v2.0.1 is not installed in this folder.`n`nClick [Download VI-Emotes] or [Install Local ZIP] above first."
        NeedSong          = "Please select at least one dance!"
        WarnRunning       = "GTA VI appears to be running. Installing while the game is open is not recommended.`nContinue anyway?"
        ConfirmUninstall  = "Uninstall NewJeans 5P Squad files and restore original VI-Emotes scripts from .omg_squad.bak?"
        DoneTitle         = "Install Complete"
        DoneMsg           = "Successfully installed {0} dance(s) and patched VI-Emotes!`n`nIn-Game Controls:`n• Hold B (or D-Pad Left + R3) -> Page 1 of the Emote Wheel`n• Press F7 (or D-Pad Right + R3) during any dance to toggle Stage Freecam (R to reset)"
        UninstallDone     = "Uninstall complete! Original VI-Emotes scripts restored."
    }
}

function T([string]$Key) {
    return $Script:Text[$Script:Lang][$Key]
}

# ---------------------------------------------------------------------------
# Pure Logic Helpers (Path resolution, Prereq detection, Backup, Patching)
# ---------------------------------------------------------------------------
function Resolve-ViseRoot([string]$RawPath) {
    if ([string]::IsNullOrWhiteSpace($RawPath)) { return "" }
    $p = $RawPath.Trim().Trim('"').TrimEnd('\', '/')
    if (-not (Test-Path -LiteralPath $p -PathType Container)) { return $p }

    # If user selected `scripts/` inside VISE root, step up one level
    if ((Split-Path -Leaf $p) -ieq "scripts") {
        $parent = Split-Path -Parent $p
        if ($parent -and ((Test-Path (Join-Path $parent "vise_core.dll")) -or (Test-Path (Join-Path $parent "plugins")))) {
            return $parent
        }
    }
    # Darner / Tequila Native: if user picked runner root containing native\darner_native.dll or native\tequila_native.dll or native\vise_core.dll
    $nativeDir = Join-Path $p "native"
    if ((-not (Test-Path (Join-Path $p "vise_core.dll"))) -and (Test-Path -LiteralPath $nativeDir -PathType Container)) {
        if ((Test-Path (Join-Path $nativeDir "vise_core.dll")) -or (Test-Path (Join-Path $nativeDir "darner_native.dll")) -or (Test-Path (Join-Path $nativeDir "tequila_native.dll")) -or (Test-Path (Join-Path $nativeDir "xinput1_4.dll"))) {
            return $nativeDir
        }
    }
    # If user selected runner root (e.g. CoinTosser-v2.1 / larp-more-better) containing bin\vise_core.dll or bin\scripts
    $binDir = Join-Path $p "bin"
    if ((-not (Test-Path (Join-Path $p "vise_core.dll"))) -and (Test-Path -LiteralPath $binDir -PathType Container)) {
        if ((Test-Path (Join-Path $binDir "vise_core.dll")) -or (Test-Path (Join-Path $binDir "plugins")) -or (Test-Path (Join-Path $binDir "scripts"))) {
            return $binDir
        }
    }
    return $p
}

function Find-DefaultViseRoot {
    $candidates = New-Object System.Collections.Generic.List[string]
    # 1. Check VODKA / vodka-continued and Tequila launcher-config.json (paths.larpExe)
    $launcherCfgs = @(
        (Join-Path $env:APPDATA "app.skuza.vodka\launcher-config.json"),
        (Join-Path $env:LOCALAPPDATA "VODKA\launcher-config.json"),
        (Join-Path $env:LOCALAPPDATA "app.skuza.vodka\launcher-config.json"),
        (Join-Path $env:APPDATA "app.tequila.launcher\launcher-config.json"),
        (Join-Path $env:LOCALAPPDATA "app.tequila.launcher\launcher-config.json")
    )
    foreach ($cfgPath in $launcherCfgs) {
        if ($cfgPath -and (Test-Path -LiteralPath $cfgPath)) {
            try {
                $cfg = Get-Content -LiteralPath $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
                $exe = $cfg.paths.larpExe
                if (-not $exe) { $exe = $cfg.paths.larp_exe }
                if ($exe -is [string] -and (Test-Path -LiteralPath $exe)) {
                    $dir = Split-Path -Parent $exe
                    $candidates.Add($dir)
                    $candidates.Add((Join-Path $dir "native"))
                }
            } catch {}
        }
    }
    # 2. Check relative to installer folder
    $candidates.Add((Split-Path -Parent $Script:RepoDir))
    # 3. Common runner paths across C/D/E drives (VODKA, Tequila, Darner, CoinTosser, larp, Hustler)
    foreach ($drv in @("D:\", "C:\", "E:\")) {
        if (-not (Test-Path $drv)) { continue }
        foreach ($sub in @("hustler", "Games", "GTA6", "VISE", "")) {
            $base = if ($sub) { Join-Path $drv $sub } else { $drv }
            if (-not (Test-Path $base)) { continue }
            try {
                foreach ($dir in (Get-ChildItem -LiteralPath $base -Directory -ErrorAction SilentlyContinue)) {
                    if ($dir.Name -match "cointosser|vodka|tequila|darner|larp|hustler|vise") {
                        $candidates.Add((Join-Path $dir.FullName "bin"))
                        $candidates.Add((Join-Path $dir.FullName "native"))
                        $candidates.Add($dir.FullName)
                    }
                }
            } catch {}
        }
    }
    foreach ($c in $candidates) {
        if (-not $c) { continue }
        if ((Test-Path (Join-Path $c "vise_core.dll")) -and (Test-Path (Join-Path $c "plugins\vise-luau.asi"))) {
            return $c
        }
    }
    return ""
}

function Get-RunningGameProcs {
    $names = @("hustler", "larp", "game_scarlett_master", "vodka", "tequila", "darner")
    $found = @()
    foreach ($n in $names) {
        $p = Get-Process -Name $n -ErrorAction SilentlyContinue
        if ($p) { $found += $n }
    }
    return $found
}

function Inspect-Environment([string]$ViseRoot) {
    $res = @{
        ValidDir      = $false
        GameRunning   = (Get-RunningGameProcs)
        ViseOk        = $false
        ViseVersion   = ""
        ViEmotesOk    = $false
        MainBytes     = 0
        HooksOk       = $false
        InstalledIds  = @()
    }
    if ([string]::IsNullOrWhiteSpace($ViseRoot) -or -not (Test-Path -LiteralPath $ViseRoot -PathType Container)) {
        return $res
    }
    $res.ValidDir = $true

    $hasCore = Test-Path (Join-Path $ViseRoot "vise_core.dll")
    $hasLuau = Test-Path (Join-Path $ViseRoot "plugins\vise-luau.asi")
    $res.ViseOk = ($hasCore -and $hasLuau)

    $bundleJson = Join-Path $ViseRoot "vise-bundle.json"
    if (Test-Path $bundleJson) {
        try {
            $obj = Get-Content -LiteralPath $bundleJson -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($obj.version) { $res.ViseVersion = "v" + $obj.version.ToString().TrimStart('v') }
        } catch {}
    }

    $poseAsi   = Join-Path $ViseRoot "plugins\vi-emotes-pose.asi"
    $mainLuau  = Join-Path $ViseRoot "scripts\vi_emotes.luau"
    $queueLuau = Join-Path $ViseRoot "scripts\lib\vi_emotes_queue.luau"
    $rdrLuau   = Join-Path $ViseRoot "scripts\lib\vi_emotes_rdr.luau"
    $res.ViEmotesOk = ((Test-Path $poseAsi) -and (Test-Path $mainLuau) -and (Test-Path $queueLuau) -and (Test-Path $rdrLuau))

    if (Test-Path $mainLuau) {
        $res.MainBytes = (Get-Item -LiteralPath $mainLuau).Length
        $rawMain  = [System.IO.File]::ReadAllText($mainLuau, $Script:Utf8NoBom)
        $rawQueue = if (Test-Path $queueLuau) { [System.IO.File]::ReadAllText($queueLuau, $Script:Utf8NoBom) } else { "" }
        $hasStage = Test-Path (Join-Path $ViseRoot "scripts\lib\vi_emotes_stage.luau")
        $res.HooksOk = ($hasStage -and $rawMain.Contains("current_t = function()") -and $rawMain.Contains("not vx.stage_cam_on") -and $rawQueue.Contains('require("vi_emotes_stage")'))
    }
    if (Test-Path $rdrLuau) {
        $rawRdr = [System.IO.File]::ReadAllText($rdrLuau, $Script:Utf8NoBom)
        $ids = @()
        foreach ($s in $Script:Songs) {
            if ($rawRdr.Contains('id = "' + $s.Id + '"')) { $ids += $s.Id }
        }
        $res.InstalledIds = $ids
    }
    return $res
}

function Backup-Once([string]$Path) {
    $bak = "$Path.omg_squad.bak"
    if (-not (Test-Path -LiteralPath $bak)) {
        Copy-Item -LiteralPath $Path -Destination $bak -Force
    }
}

function Detect-Newline([string]$Raw) {
    if ($Raw.Contains("`r`n")) { return "`r`n" }
    return "`n"
}

function Copy-FileSafe([string]$Src, [string]$Dst) {
    $dir = Split-Path -Parent $Dst
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    Copy-Item -LiteralPath $Src -Destination $Dst -Force
}

function Patch-ViEmotesQueue([string]$ScriptsDir) {
    $p = Join-Path $ScriptsDir "lib\vi_emotes_queue.luau"
    if (-not (Test-Path -LiteralPath $p)) { throw "Missing $p" }
    $raw = [System.IO.File]::ReadAllText($p, $Script:Utf8NoBom)
    if ($raw.Contains('require("vi_emotes_stage")')) {
        return "[skip] lib/vi_emotes_queue.luau (already hooked)"
    }
    $nl = Detect-Newline $raw
    $idx = $raw.LastIndexOf("end")
    if ($idx -lt 0) { throw "Unexpected format in vi_emotes_queue.luau" }
    $patched = $raw.Substring(0, $idx) + '    require("vi_emotes_stage")(vx, E)' + $nl + $raw.Substring($idx)
    Backup-Once $p
    [System.IO.File]::WriteAllText($p, $patched, $Script:Utf8NoBom)
    return "[patch] lib/vi_emotes_queue.luau (+1 line)"
}

function Patch-ViEmotesMain([string]$ScriptsDir) {
    $p = Join-Path $ScriptsDir "vi_emotes.luau"
    if (-not (Test-Path -LiteralPath $p)) { throw "Missing $p" }
    $raw = [System.IO.File]::ReadAllText($p, $Script:Utf8NoBom)
    $nl = Detect-Newline $raw
    $changed = $false

    if (-not $raw.Contains("current_t = function()")) {
        $needle = "    clock = function()${nl}        return sync_clock${nl}    end,${nl}})"
        $repl   = "    clock = function()${nl}        return sync_clock${nl}    end,${nl}    current_t = function()${nl}        return current_t${nl}    end,${nl}})"
        if (-not $raw.Contains($needle)) {
            throw "Could not locate require('vi_emotes_queue') clock hook in vi_emotes.luau"
        }
        $pos = $raw.IndexOf($needle)
        $raw = $raw.Substring(0, $pos) + $repl + $raw.Substring($pos + $needle.Length)
        $changed = $true
    }

    if (-not $raw.Contains("not vx.stage_cam_on")) {
        $needle2 = "elseif settings.cancel_on_move and not ui.wheel_open then"
        $repl2   = "elseif settings.cancel_on_move and not ui.wheel_open and not vx.stage_cam_on then"
        if (-not $raw.Contains($needle2)) {
            throw "Could not locate cancel_on_move guard in vi_emotes.luau"
        }
        $pos2 = $raw.IndexOf($needle2)
        $raw = $raw.Substring(0, $pos2) + $repl2 + $raw.Substring($pos2 + $needle2.Length)
        $changed = $true
    }

    $bytes = $Script:Utf8NoBom.GetBytes($raw)
    if ($bytes.Length -gt 262144 -and $raw.Contains("`r`n")) {
        # Normalize CRLF -> LF to stay strictly under VISE 0.9.x's 256 KiB source cap (~6.4 KB saved)
        $raw = $raw.Replace("`r`n", "`n")
        $bytes = $Script:Utf8NoBom.GetBytes($raw)
        $changed = $true
    }
    if ($bytes.Length -gt 262144) {
        throw "vi_emotes.luau exceeds VISE 256 KiB limit ($($bytes.Length) B > 262144 B)!"
    }
    if ($changed) {
        Backup-Once $p
        [System.IO.File]::WriteAllBytes($p, $bytes)
        return "[patch] vi_emotes.luau ($($bytes.Length) / 262144 B)"
    }
    return "[skip] vi_emotes.luau (already hooked, $($bytes.Length) B)"
}

function Patch-ViEmotesRdr([string]$ScriptsDir, $SelectedSongs, [bool]$TrimCap) {
    $p = Join-Path $ScriptsDir "lib\vi_emotes_rdr.luau"
    if (-not (Test-Path -LiteralPath $p)) { throw "Missing $p" }
    $raw = [System.IO.File]::ReadAllText($p, $Script:Utf8NoBom)
    $nl = Detect-Newline $raw
    $needle = "return {${nl}"
    if (-not $raw.Contains($needle)) {
        throw "Could not find 'return {' in vi_emotes_rdr.luau"
    }

    $toAdd = @()
    foreach ($s in $SelectedSongs) {
        if (-not $raw.Contains('id = "' + $s.Id + '"')) {
            $toAdd += $s
        }
    }
    if ($toAdd.Count -eq 0) {
        return "[skip] lib/vi_emotes_rdr.luau (selected songs already registered)"
    }

    $blocks = @()
    foreach ($s in $toAdd) {
        $norm = $s.RdrEntry.TrimEnd("`r", "`n").Replace("`r`n", "`n").Replace("`n", $nl)
        $blocks += $norm
    }
    $joined = [string]::Join($nl, $blocks)
    $pos = $raw.IndexOf($needle)
    $patched = $raw.Substring(0, $pos) + $needle + $joined + $nl + $raw.Substring($pos + $needle.Length)

    $trimmedNote = ""
    if ($TrimCap) {
        $lines = [System.Text.RegularExpressions.Regex]::Split($patched, [System.Text.RegularExpressions.Regex]::Escape($nl))
        $activeIdx = New-Object System.Collections.Generic.List[int]
        for ($i = 0; $i -lt $lines.Length; $i++) {
            $l = $lines[$i]
            if ($l.Contains('{ id = "') -and -not $l.TrimStart().StartsWith("--")) {
                $activeIdx.Add($i)
            }
        }
        $excess = $activeIdx.Count - 157
        if ($excess -gt 0) {
            for ($k = $activeIdx.Count - 1; $k -ge ($activeIdx.Count - $excess); $k--) {
                $li = $activeIdx[$k]
                $lines[$li] = "    -- " + $lines[$li].TrimStart()
            }
            $patched = [string]::Join($nl, $lines)
            $trimmedNote = " (commented $excess trailing emote(s) for 157-cap)"
        }
    }

    Backup-Once $p
    [System.IO.File]::WriteAllText($p, $patched, $Script:Utf8NoBom)
    $ids = ($toAdd | ForEach-Object { $_.Id }) -join ", "
    return "[patch] lib/vi_emotes_rdr.luau (added: $ids)$trimmedNote"
}

function Extract-ViEmotesZip([string]$ZipPath, [string]$ViseRoot, [scriptblock]$LogFn) {
    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("nj_viemotes_" + [Guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $tmp -Force | Out-Null
    try {
        & $LogFn "Extracting $(Split-Path -Leaf $ZipPath) ..."
        [System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $tmp)

        # Locate folder containing plugins\vi-emotes-pose.asi
        $poseFile = Get-ChildItem -LiteralPath $tmp -Filter "vi-emotes-pose.asi" -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $poseFile) {
            throw "Invalid VI-Emotes archive: could not find plugins\vi-emotes-pose.asi inside ZIP."
        }
        $pkgRoot = Split-Path -Parent (Split-Path -Parent $poseFile.FullName)
        & $LogFn "Found package root: $pkgRoot"

        $allFiles = Get-ChildItem -LiteralPath $pkgRoot -Recurse -File
        $count = 0
        foreach ($f in $allFiles) {
            $rel = $f.FullName.Substring($pkgRoot.Length).TrimStart('\', '/')
            # Skip docs/readme at root if desired? Keep everything so fonts/LEGGIMI/scripts/plugins all land properly
            Copy-FileSafe $f.FullName (Join-Path $ViseRoot $rel)
            $count++
        }
        & $LogFn "Installed VI-Emotes ($count files copied into $ViseRoot)."
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# ---------------------------------------------------------------------------
# Build WinForms UI
# ---------------------------------------------------------------------------
$FontTitle  = New-Object System.Drawing.Font("Microsoft YaHei UI", 13.5, [System.Drawing.FontStyle]::Bold)
$FontSub    = New-Object System.Drawing.Font("Microsoft YaHei UI", 8.5, [System.Drawing.FontStyle]::Regular)
$FontBold   = New-Object System.Drawing.Font("Microsoft YaHei UI", 9.0, [System.Drawing.FontStyle]::Bold)
$FontNormal = New-Object System.Drawing.Font("Microsoft YaHei UI", 9.0, [System.Drawing.FontStyle]::Regular)
$FontMono   = New-Object System.Drawing.Font("Consolas", 8.5, [System.Drawing.FontStyle]::Regular)

$ColBg       = [System.Drawing.Color]::FromArgb(245, 247, 251)
$ColHeader   = [System.Drawing.Color]::FromArgb(23, 30, 48)
$ColAccent   = [System.Drawing.Color]::FromArgb(56, 128, 255)
$ColSuccess  = [System.Drawing.Color]::FromArgb(22, 138, 69)
$ColWarn     = [System.Drawing.Color]::FromArgb(196, 122, 10)
$ColDanger   = [System.Drawing.Color]::FromArgb(198, 45, 55)
$ColMuted    = [System.Drawing.Color]::FromArgb(95, 106, 125)

$Form = New-Object System.Windows.Forms.Form
$Form.Size = New-Object System.Drawing.Size(780, 788)
$Form.MinimumSize = New-Object System.Drawing.Size(760, 756)
$Form.StartPosition = "CenterScreen"
$Form.BackColor = $ColBg
$Form.Font = $FontNormal
$Form.FormBorderStyle = "FixedDialog"
$Form.MaximizeBox = $false

# Header Banner
$PnlHeader = New-Object System.Windows.Forms.Panel
$PnlHeader.Dock = "Top"
$PnlHeader.Height = 74
$PnlHeader.BackColor = $ColHeader
$Form.Controls.Add($PnlHeader)

$LblTitle = New-Object System.Windows.Forms.Label
$LblTitle.Location = New-Object System.Drawing.Point(20, 12)
$LblTitle.Size = New-Object System.Drawing.Size(610, 28)
$LblTitle.ForeColor = [System.Drawing.Color]::White
$LblTitle.Font = $FontTitle
$PnlHeader.Controls.Add($LblTitle)

$LblSub = New-Object System.Windows.Forms.Label
$LblSub.Location = New-Object System.Drawing.Point(22, 44)
$LblSub.Size = New-Object System.Drawing.Size(610, 20)
$LblSub.ForeColor = [System.Drawing.Color]::FromArgb(182, 196, 224)
$LblSub.Font = $FontSub
$PnlHeader.Controls.Add($LblSub)

$BtnLang = New-Object System.Windows.Forms.Button
$BtnLang.Location = New-Object System.Drawing.Point(656, 21)
$BtnLang.Size = New-Object System.Drawing.Size(92, 32)
$BtnLang.FlatStyle = "Flat"
$BtnLang.BackColor = [System.Drawing.Color]::FromArgb(40, 52, 82)
$BtnLang.ForeColor = [System.Drawing.Color]::White
$BtnLang.FlatAppearance.BorderColor = [System.Drawing.Color]::FromArgb(88, 108, 150)
$BtnLang.Cursor = "Hand"
$PnlHeader.Controls.Add($BtnLang)

# 1. Target Directory Group
$GrpTarget = New-Object System.Windows.Forms.GroupBox
$GrpTarget.Location = New-Object System.Drawing.Point(16, 86)
$GrpTarget.Size = New-Object System.Drawing.Size(732, 66)
$GrpTarget.Font = $FontBold
$Form.Controls.Add($GrpTarget)

$TxtTarget = New-Object System.Windows.Forms.TextBox
$TxtTarget.Location = New-Object System.Drawing.Point(14, 26)
$TxtTarget.Size = New-Object System.Drawing.Size(514, 26)
$TxtTarget.Font = $FontNormal
$GrpTarget.Controls.Add($TxtTarget)

$BtnBrowse = New-Object System.Windows.Forms.Button
$BtnBrowse.Location = New-Object System.Drawing.Point(536, 24)
$BtnBrowse.Size = New-Object System.Drawing.Size(92, 28)
$BtnBrowse.Font = $FontNormal
$BtnBrowse.Cursor = "Hand"
$GrpTarget.Controls.Add($BtnBrowse)

$BtnCheck = New-Object System.Windows.Forms.Button
$BtnCheck.Location = New-Object System.Drawing.Point(634, 24)
$BtnCheck.Size = New-Object System.Drawing.Size(84, 28)
$BtnCheck.Font = $FontNormal
$BtnCheck.Cursor = "Hand"
$GrpTarget.Controls.Add($BtnCheck)

# 2. Prerequisites Group
$GrpPrereq = New-Object System.Windows.Forms.GroupBox
$GrpPrereq.Location = New-Object System.Drawing.Point(16, 162)
$GrpPrereq.Size = New-Object System.Drawing.Size(732, 166)
$GrpPrereq.Font = $FontBold
$Form.Controls.Add($GrpPrereq)

function New-StatusRow([int]$Y) {
    $lblName = New-Object System.Windows.Forms.Label
    $lblName.Location = New-Object System.Drawing.Point(14, $Y)
    $lblName.Size = New-Object System.Drawing.Size(130, 22)
    $lblName.Font = $FontBold
    $GrpPrereq.Controls.Add($lblName)

    $lblVal = New-Object System.Windows.Forms.Label
    $lblVal.Location = New-Object System.Drawing.Point(146, $Y)
    $lblVal.Size = New-Object System.Drawing.Size(344, 22)
    $lblVal.Font = $FontNormal
    $GrpPrereq.Controls.Add($lblVal)
    return @($lblName, $lblVal)
}

$RowGame   = New-StatusRow 28
$RowVise   = New-StatusRow 62
$RowEmotes = New-StatusRow 98
$RowSquad  = New-StatusRow 132

$ChkMirror = New-Object System.Windows.Forms.CheckBox
$ChkMirror.Location = New-Object System.Drawing.Point(500, 26)
$ChkMirror.Size = New-Object System.Drawing.Size(218, 22)
$ChkMirror.Font = $FontNormal
$ChkMirror.Checked = ($Script:Lang -eq "zh")
$GrpPrereq.Controls.Add($ChkMirror)

$BtnInstallVise = New-Object System.Windows.Forms.Button
$BtnInstallVise.Location = New-Object System.Drawing.Point(498, 56)
$BtnInstallVise.Size = New-Object System.Drawing.Size(220, 28)
$BtnInstallVise.Font = $FontNormal
$BtnInstallVise.Cursor = "Hand"
$GrpPrereq.Controls.Add($BtnInstallVise)

$BtnInstallEmotes = New-Object System.Windows.Forms.Button
$BtnInstallEmotes.Location = New-Object System.Drawing.Point(498, 92)
$BtnInstallEmotes.Size = New-Object System.Drawing.Size(118, 28)
$BtnInstallEmotes.Font = $FontNormal
$BtnInstallEmotes.Cursor = "Hand"
$GrpPrereq.Controls.Add($BtnInstallEmotes)

$BtnLocalEmotes = New-Object System.Windows.Forms.Button
$BtnLocalEmotes.Location = New-Object System.Drawing.Point(622, 92)
$BtnLocalEmotes.Size = New-Object System.Drawing.Size(96, 28)
$BtnLocalEmotes.Font = $FontNormal
$BtnLocalEmotes.Cursor = "Hand"
$GrpPrereq.Controls.Add($BtnLocalEmotes)

# 3. Dances Selection Group
$GrpDances = New-Object System.Windows.Forms.GroupBox
$GrpDances.Location = New-Object System.Drawing.Point(16, 338)
$GrpDances.Size = New-Object System.Drawing.Size(732, 194)
$GrpDances.Font = $FontBold
$Form.Controls.Add($GrpDances)

$SongChecks = @()
for ($i = 0; $i -lt $Script:Songs.Count; $i++) {
    $cb = New-Object System.Windows.Forms.CheckBox
    $cb.Location = New-Object System.Drawing.Point(16, (26 + $i * 23))
    $cb.Size = New-Object System.Drawing.Size(700, 22)
    $cb.Font = $FontNormal
    $cb.Checked = $true
    $cb.Tag = $Script:Songs[$i]
    $GrpDances.Controls.Add($cb)
    $SongChecks += $cb
}

$ChkTrimCap = New-Object System.Windows.Forms.CheckBox
$ChkTrimCap.Location = New-Object System.Drawing.Point(16, 166)
$ChkTrimCap.Size = New-Object System.Drawing.Size(700, 22)
$ChkTrimCap.Font = $FontSub
$ChkTrimCap.ForeColor = $ColMuted
$ChkTrimCap.Checked = $true
$GrpDances.Controls.Add($ChkTrimCap)

# Action Buttons & Progress Bar
$BtnInstall = New-Object System.Windows.Forms.Button
$BtnInstall.Location = New-Object System.Drawing.Point(16, 542)
$BtnInstall.Size = New-Object System.Drawing.Size(440, 40)
$BtnInstall.Font = $FontBold
$BtnInstall.FlatStyle = "Flat"
$BtnInstall.BackColor = $ColAccent
$BtnInstall.ForeColor = [System.Drawing.Color]::White
$BtnInstall.FlatAppearance.BorderSize = 0
$BtnInstall.Cursor = "Hand"
$Form.Controls.Add($BtnInstall)

$BtnUninstall = New-Object System.Windows.Forms.Button
$BtnUninstall.Location = New-Object System.Drawing.Point(466, 542)
$BtnUninstall.Size = New-Object System.Drawing.Size(176, 40)
$BtnUninstall.Font = $FontNormal
$BtnUninstall.Cursor = "Hand"
$Form.Controls.Add($BtnUninstall)

$BtnCancelDl = New-Object System.Windows.Forms.Button
$BtnCancelDl.Location = New-Object System.Drawing.Point(652, 542)
$BtnCancelDl.Size = New-Object System.Drawing.Size(96, 40)
$BtnCancelDl.Font = $FontNormal
$BtnCancelDl.Enabled = $false
$BtnCancelDl.Cursor = "Hand"
$Form.Controls.Add($BtnCancelDl)

$ProgressBar = New-Object System.Windows.Forms.ProgressBar
$ProgressBar.Location = New-Object System.Drawing.Point(16, 590)
$ProgressBar.Size = New-Object System.Drawing.Size(732, 16)
$ProgressBar.Style = "Continuous"
$Form.Controls.Add($ProgressBar)

# Log Console
$GrpLog = New-Object System.Windows.Forms.GroupBox
$GrpLog.Location = New-Object System.Drawing.Point(16, 612)
$GrpLog.Size = New-Object System.Drawing.Size(732, 128)
$GrpLog.Font = $FontBold
$Form.Controls.Add($GrpLog)

$TxtLog = New-Object System.Windows.Forms.TextBox
$TxtLog.Location = New-Object System.Drawing.Point(10, 20)
$TxtLog.Size = New-Object System.Drawing.Size(712, 98)
$TxtLog.Multiline = $true
$TxtLog.ReadOnly = $true
$TxtLog.ScrollBars = "Vertical"
$TxtLog.Font = $FontMono
$TxtLog.BackColor = [System.Drawing.Color]::FromArgb(20, 24, 34)
$TxtLog.ForeColor = [System.Drawing.Color]::FromArgb(215, 226, 245)
$GrpLog.Controls.Add($TxtLog)

# ---------------------------------------------------------------------------
# UI Update & Logging Helpers
# ---------------------------------------------------------------------------
function Write-Log([string]$Msg) {
    $ts = (Get-Date).ToString("HH:mm:ss")
    $TxtLog.AppendText("[$ts] $Msg`r`n")
    $TxtLog.SelectionStart = $TxtLog.TextLength
    $TxtLog.ScrollToCaret()
    [System.Windows.Forms.Application]::DoEvents()
}

function Set-Busy([bool]$Busy, [bool]$AllowCancel = $false) {
    $Script:IsBusy = $Busy
    $BtnBrowse.Enabled        = -not $Busy
    $BtnCheck.Enabled         = -not $Busy
    $BtnInstallVise.Enabled   = -not $Busy
    $BtnInstallEmotes.Enabled = -not $Busy
    $BtnLocalEmotes.Enabled   = -not $Busy
    $BtnInstall.Enabled       = -not $Busy
    $BtnUninstall.Enabled     = -not $Busy
    $TxtTarget.ReadOnly       = $Busy
    $BtnCancelDl.Enabled      = ($Busy -and $AllowCancel)
    if (-not $Busy) { $ProgressBar.Value = 0 }
    [System.Windows.Forms.Application]::DoEvents()
}

function Apply-Language {
    $Form.Text              = T "WinTitle"
    $LblTitle.Text          = T "HeaderTitle"
    $LblSub.Text            = T "HeaderSub"
    $BtnLang.Text           = T "LangBtn"
    $GrpTarget.Text         = T "GrpTarget"
    $BtnBrowse.Text         = T "BtnBrowse"
    $BtnCheck.Text          = T "BtnCheck"
    $GrpPrereq.Text         = T "GrpPrereq"
    $RowGame[0].Text        = T "LblGame"
    $RowVise[0].Text        = T "LblVise"
    $RowEmotes[0].Text      = T "LblViEmotes"
    $RowSquad[0].Text       = T "LblSquad"
    $BtnInstallVise.Text    = T "BtnInstallVise"
    $BtnInstallEmotes.Text  = T "BtnInstallEmotes"
    $BtnLocalEmotes.Text    = T "BtnLocalEmotes"
    $ChkMirror.Text         = T "ChkMirror"
    $GrpDances.Text         = T "GrpDances"
    $ChkTrimCap.Text        = T "ChkTrimCap"
    $BtnInstall.Text        = T "BtnInstall"
    $BtnUninstall.Text      = T "BtnUninstall"
    $BtnCancelDl.Text       = T "BtnCancelDl"
    $GrpLog.Text            = T "GrpLog"
    for ($i = 0; $i -lt $SongChecks.Count; $i++) {
        $s = $SongChecks[$i].Tag
        $SongChecks[$i].Text = if ($Script:Lang -eq "zh") { $s.TitleZh } else { $s.TitleEn }
    }
    Refresh-Status
}

function Refresh-Status {
    $resolved = Resolve-ViseRoot $TxtTarget.Text
    if ($resolved -and ($resolved -ne $TxtTarget.Text)) {
        $TxtTarget.Text = $resolved
    }
    $envInfo = Inspect-Environment $resolved

    if ($envInfo.GameRunning.Count -gt 0) {
        $RowGame[1].Text = "⚠ " + (T "StatusGameBusy") + " (" + ($envInfo.GameRunning -join ", ") + ")"
        $RowGame[1].ForeColor = $ColWarn
    } else {
        $RowGame[1].Text = "✔ " + (T "StatusGameFree")
        $RowGame[1].ForeColor = $ColSuccess
    }

    if (-not $envInfo.ValidDir) {
        $RowVise[1].Text   = "• " + (T "StatusNoPath"); $RowVise[1].ForeColor   = $ColMuted
        $RowEmotes[1].Text = "• " + (T "StatusNoPath"); $RowEmotes[1].ForeColor = $ColMuted
        $RowSquad[1].Text  = "• " + (T "StatusNoPath"); $RowSquad[1].ForeColor  = $ColMuted
        return $envInfo
    }

    if ($envInfo.ViseOk) {
        $ver = if ($envInfo.ViseVersion) { " (" + $envInfo.ViseVersion + ")" } else { "" }
        $RowVise[1].Text = "✔ " + (T "StatusViseOk") + $ver
        $RowVise[1].ForeColor = $ColSuccess
    } else {
        $RowVise[1].Text = "✘ " + (T "StatusViseMissing")
        $RowVise[1].ForeColor = $ColDanger
    }

    if ($envInfo.ViEmotesOk) {
        $RowEmotes[1].Text = "✔ " + (T "StatusEmotesOk") + " (vi_emotes.luau: $($envInfo.MainBytes) / 262144 B)"
        $RowEmotes[1].ForeColor = $ColSuccess
    } else {
        $RowEmotes[1].Text = "✘ " + (T "StatusEmotesMiss")
        $RowEmotes[1].ForeColor = $ColDanger
    }

    if ($envInfo.InstalledIds.Count -eq 0 -and -not $envInfo.HooksOk) {
        $RowSquad[1].Text = "• " + (T "StatusSquadNone")
        $RowSquad[1].ForeColor = $ColMuted
    } else {
        $hk = if ($envInfo.HooksOk) { T "HooksOk" } else { T "HooksMiss" }
        $RowSquad[1].Text = ("✔ " + (T "StatusSquadPart")) -f $envInfo.InstalledIds.Count, $hk
        $RowSquad[1].ForeColor = if ($envInfo.HooksOk -and $envInfo.InstalledIds.Count -gt 0) { $ColSuccess } else { $ColWarn }
    }
    return $envInfo
}

function Start-AsyncDownload([string]$Url, [string]$DestPath, [scriptblock]$OnSuccess) {
    $finalUrl = if ($ChkMirror.Checked -and $Url.StartsWith("https://github.com/")) { $Script:CnMirror + $Url } else { $Url }
    Set-Busy $true $true
    $ProgressBar.Value = 0
    Write-Log "Downloading: $finalUrl"

    $wc = New-Object System.Net.WebClient
    $wc.Headers.Add("User-Agent", "VI-Emotes-OMG-Squad-Installer/2.0")
    $Script:WebClient = $wc
    $Script:LastLogPct = -10

    $wc.add_DownloadProgressChanged({
        param($sender, $e)
        $pct = [Math]::Min(100, [Math]::Max(0, $e.ProgressPercentage))
        $ProgressBar.Value = $pct
        if ($pct -ge ($Script:LastLogPct + 10)) {
            $Script:LastLogPct = $pct
            $mbGot = [Math]::Round($e.BytesReceived / 1MB, 1)
            $mbTot = if ($e.TotalBytesToReceive -gt 0) { [Math]::Round($e.TotalBytesToReceive / 1MB, 1) } else { 0 }
            if ($mbTot -gt 0) { Write-Log "  ... $mbGot MB / $mbTot MB ($pct%)" }
        }
    })

    $wc.add_DownloadFileCompleted({
        param($sender, $e)
        $Script:WebClient = $null
        if ($e.Cancelled) {
            Write-Log "Download cancelled."
            Remove-Item -LiteralPath $DestPath -Force -ErrorAction SilentlyContinue
            Set-Busy $false
            return
        }
        if ($e.Error -ne $null) {
            Write-Log "Download error: $($e.Error.Message)"
            Remove-Item -LiteralPath $DestPath -Force -ErrorAction SilentlyContinue
            # Automatic fallback to direct GitHub if CN mirror failed
            if ($ChkMirror.Checked -and $finalUrl.StartsWith($Script:CnMirror)) {
                Write-Log "Mirror failed; retrying direct GitHub URL..."
                $ChkMirror.Checked = $false
                Start-AsyncDownload $Url $DestPath $OnSuccess
                return
            }
            Set-Busy $false
            [System.Windows.Forms.MessageBox]::Show($e.Error.Message, "Download Error", "OK", "Error") | Out-Null
            return
        }
        try {
            $ProgressBar.Value = 100
            & $OnSuccess $DestPath
        } catch {
            Write-Log "ERROR: $($_.Exception.Message)"
            [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "Error", "OK", "Error") | Out-Null
        } finally {
            Set-Busy $false
            Refresh-Status | Out-Null
        }
    })

    try {
        $wc.DownloadFileAsync((New-Object System.Uri($finalUrl)), $DestPath)
    } catch {
        Write-Log "ERROR: $($_.Exception.Message)"
        Set-Busy $false
    }
}

# ---------------------------------------------------------------------------
# Event Handlers
# ---------------------------------------------------------------------------
$BtnLang.Add_Click({
    $Script:Lang = if ($Script:Lang -eq "zh") { "en" } else { "zh" }
    Apply-Language
})

$BtnBrowse.Add_Click({
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = T "BrowseDesc"
    if ($TxtTarget.Text -and (Test-Path -LiteralPath $TxtTarget.Text)) {
        $dlg.SelectedPath = $TxtTarget.Text
    }
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        $TxtTarget.Text = Resolve-ViseRoot $dlg.SelectedPath
        Write-Log "Selected folder: $($TxtTarget.Text)"
        Refresh-Status | Out-Null
    }
})

$BtnCheck.Add_Click({
    Write-Log "Re-checking prerequisites..."
    Refresh-Status | Out-Null
})

$BtnCancelDl.Add_Click({
    if ($Script:WebClient -ne $null) {
        $Script:WebClient.CancelAsync()
    }
})

# Prerequisite 1: Download & Launch Official VISE Installer
$BtnInstallVise.Add_Click({
    Set-Busy $true $false
    Write-Log "Querying latest VISE release from GitHub..."
    try {
        $rel = Invoke-RestMethod -Uri $Script:ViseLatestApi -Headers @{ "User-Agent" = "VI-Emotes-OMG-Squad-Installer/2.0" } -TimeoutSec 15
        $asset = $rel.assets | Where-Object { $_.name -like "VISE-Runner-Bundle-*-windows-x64.zip" } | Select-Object -First 1
        if (-not $asset) { throw "Could not find VISE-Runner-Bundle windows-x64 zip in latest release." }
        $zipDst = Join-Path ([System.IO.Path]::GetTempPath()) $asset.name
        Write-Log "Latest VISE: $($rel.tag_name) ($($asset.name))"
        Start-AsyncDownload $asset.browser_download_url $zipDst {
            param($zPath)
            $extractDir = Join-Path ([System.IO.Path]::GetTempPath()) ("VISE_Installer_" + [Guid]::NewGuid().ToString("N"))
            New-Item -ItemType Directory -Path $extractDir -Force | Out-Null
            Write-Log "Extracting VISE bundle..."
            [System.IO.Compression.ZipFile]::ExtractToDirectory($zPath, $extractDir)
            $cmd = Get-ChildItem -LiteralPath $extractDir -Filter "Install-VISE.cmd" -Recurse -File | Select-Object -First 1
            if ($cmd) {
                Write-Log "Launching official Install-VISE.cmd (finish it, then click Re-Check)..."
                Start-Process -FilePath $cmd.FullName -WorkingDirectory $cmd.DirectoryName
            } else {
                Write-Log "Extracted to $extractDir (opening folder)."
                Start-Process "explorer.exe" $extractDir
            }
        }
    } catch {
        Write-Log "VISE query failed: $($_.Exception.Message). Opening releases page..."
        Set-Busy $false
        Start-Process $Script:ViseRelPage
    }
})

# Prerequisite 2A: Online Download & Extract VI-Emotes v2.0.1
$BtnInstallEmotes.Add_Click({
    $root = Resolve-ViseRoot $TxtTarget.Text
    if (-not $root -or -not (Test-Path -LiteralPath $root -PathType Container)) {
        [System.Windows.Forms.MessageBox]::Show((T "NeedValidDir"), (T "WinTitle"), "OK", "Warning") | Out-Null
        return
    }
    $zipDst = Join-Path ([System.IO.Path]::GetTempPath()) "VI-Emotes-$($Script:ViEmotesTag).zip"
    Start-AsyncDownload $Script:ViEmotesUrl $zipDst {
        param($zPath)
        Extract-ViEmotesZip $zPath $root { param($m) Write-Log $m }
        Remove-Item -LiteralPath $zPath -Force -ErrorAction SilentlyContinue
    }
})

# Prerequisite 2B: Offline Local VI-Emotes ZIP
$BtnLocalEmotes.Add_Click({
    $root = Resolve-ViseRoot $TxtTarget.Text
    if (-not $root -or -not (Test-Path -LiteralPath $root -PathType Container)) {
        [System.Windows.Forms.MessageBox]::Show((T "NeedValidDir"), (T "WinTitle"), "OK", "Warning") | Out-Null
        return
    }
    $ofd = New-Object System.Windows.Forms.OpenFileDialog
    $ofd.Filter = "VI-Emotes ZIP (*.zip)|*.zip|All files (*.*)|*.*"
    $ofd.Title  = "Select VI-Emotes-v2.0.1.zip"
    if ($ofd.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { return }
    Set-Busy $true $false
    try {
        $ProgressBar.Value = 30
        Extract-ViEmotesZip $ofd.FileName $root { param($m) Write-Log $m }
        $ProgressBar.Value = 100
    } catch {
        Write-Log "ERROR: $($_.Exception.Message)"
        [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "Error", "OK", "Error") | Out-Null
    } finally {
        Set-Busy $false
        Refresh-Status | Out-Null
    }
})

# Main Install / Update Action
$BtnInstall.Add_Click({
    $envInfo = Refresh-Status
    $root = Resolve-ViseRoot $TxtTarget.Text
    if (-not $envInfo.ValidDir) {
        [System.Windows.Forms.MessageBox]::Show((T "NeedValidDir"), (T "WinTitle"), "OK", "Warning") | Out-Null
        return
    }
    if (-not $envInfo.ViEmotesOk) {
        [System.Windows.Forms.MessageBox]::Show((T "NeedPrereq"), (T "WinTitle"), "OK", "Warning") | Out-Null
        return
    }
    $selected = @()
    foreach ($cb in $SongChecks) {
        if ($cb.Checked) { $selected += $cb.Tag }
    }
    if ($selected.Count -eq 0) {
        [System.Windows.Forms.MessageBox]::Show((T "NeedSong"), (T "WinTitle"), "OK", "Warning") | Out-Null
        return
    }
    if ($envInfo.GameRunning.Count -gt 0) {
        $ans = [System.Windows.Forms.MessageBox]::Show((T "WarnRunning"), (T "WinTitle"), "YesNo", "Warning")
        if ($ans -ne [System.Windows.Forms.DialogResult]::Yes) { return }
    }

    Set-Busy $true $false
    try {
        $scriptsDir = Join-Path $root "scripts"
        Write-Log "=== Installing $($selected.Count) NewJeans 5P Squad dance(s) into $scriptsDir ==="
        $ProgressBar.Value = 10

        # 1. Copy shared Stage Choreography & Freecam Engine
        $stageEngineSrc = Join-Path $Script:ModScriptsDir "lib\vi_emotes_stage.luau"
        Copy-FileSafe $stageEngineSrc (Join-Path $scriptsDir "lib\vi_emotes_stage.luau")
        Write-Log "  [copy] lib/vi_emotes_stage.luau (5P engine + F7 Freecam)"

        # 2. Copy assets for each selected song
        $copied = 1
        $stepPct = [Math]::Floor(55 / $selected.Count)
        foreach ($s in $selected) {
            # Stage trajectory table
            Copy-FileSafe (Join-Path $Script:ModScriptsDir $s.StageFile) (Join-Path $scriptsDir $s.StageFile)
            $copied++
            # 5 member .vian clips
            for ($m = 0; $m -le 4; $m++) {
                $relPose = "vi_emotes\poses\$($s.PosePrefix)$m.vian"
                Copy-FileSafe (Join-Path $Script:ModScriptsDir $relPose) (Join-Path $scriptsDir $relPose)
                $copied++
            }
            # Audio + icon directory
            $rdrSrcDir = Join-Path $Script:ModScriptsDir ("vi_emotes\rdr\" + $s.RdrDir)
            foreach ($f in (Get-ChildItem -LiteralPath $rdrSrcDir -File)) {
                $relRdr = "vi_emotes\rdr\$($s.RdrDir)\$($f.Name)"
                Copy-FileSafe $f.FullName (Join-Path $scriptsDir $relRdr)
                $copied++
            }
            Write-Log "  [copy] $($s.Id) (5 .vian + audio + icon + stage map)"
            $ProgressBar.Value = [Math]::Min(70, $ProgressBar.Value + $stepPct)
        }

        # 3. Apply safe idempotent Luau script patches (with .omg_squad.bak backups)
        Write-Log ("  " + (Patch-ViEmotesQueue $scriptsDir))
        $ProgressBar.Value = 80
        Write-Log ("  " + (Patch-ViEmotesMain $scriptsDir))
        $ProgressBar.Value = 90
        Write-Log ("  " + (Patch-ViEmotesRdr $scriptsDir $selected $ChkTrimCap.Checked))
        $ProgressBar.Value = 100

        Write-Log "=== DONE! Copied $copied files and patched all VI-Emotes hooks. ==="
        Refresh-Status | Out-Null
        [System.Windows.Forms.MessageBox]::Show(((T "DoneMsg") -f $selected.Count), (T "DoneTitle"), "OK", "Information") | Out-Null
    } catch {
        Write-Log "ERROR: $($_.Exception.Message)"
        [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "Install Error", "OK", "Error") | Out-Null
    } finally {
        Set-Busy $false
        Refresh-Status | Out-Null
    }
})

# Uninstall / Restore Backup Action
$BtnUninstall.Add_Click({
    $root = Resolve-ViseRoot $TxtTarget.Text
    if (-not $root -or -not (Test-Path -LiteralPath (Join-Path $root "scripts") -PathType Container)) {
        [System.Windows.Forms.MessageBox]::Show((T "NeedValidDir"), (T "WinTitle"), "OK", "Warning") | Out-Null
        return
    }
    $ans = [System.Windows.Forms.MessageBox]::Show((T "ConfirmUninstall"), (T "WinTitle"), "YesNo", "Question")
    if ($ans -ne [System.Windows.Forms.DialogResult]::Yes) { return }

    Set-Busy $true $false
    try {
        $scriptsDir = Join-Path $root "scripts"
        Write-Log "=== Uninstalling NewJeans 5P Squad Pack ==="
        foreach ($rel in @("vi_emotes.luau", "lib\vi_emotes_queue.luau", "lib\vi_emotes_rdr.luau")) {
            $dst = Join-Path $scriptsDir $rel
            $bak = "$dst.omg_squad.bak"
            if (Test-Path -LiteralPath $bak) {
                Copy-Item -LiteralPath $bak -Destination $dst -Force
                Remove-Item -LiteralPath $bak -Force
                Write-Log "  [restore] $rel from .omg_squad.bak"
            }
        }
        $stageEngine = Join-Path $scriptsDir "lib\vi_emotes_stage.luau"
        if (Test-Path -LiteralPath $stageEngine) {
            Remove-Item -LiteralPath $stageEngine -Force
            Write-Log "  [remove] lib/vi_emotes_stage.luau"
        }
        foreach ($s in $Script:Songs) {
            $sf = Join-Path $scriptsDir $s.StageFile
            if (Test-Path -LiteralPath $sf) { Remove-Item -LiteralPath $sf -Force }
            for ($m = 0; $m -le 4; $m++) {
                $pf = Join-Path $scriptsDir "vi_emotes\poses\$($s.PosePrefix)$m.vian"
                if (Test-Path -LiteralPath $pf) { Remove-Item -LiteralPath $pf -Force }
            }
            $rd = Join-Path $scriptsDir ("vi_emotes\rdr\" + $s.RdrDir)
            if (Test-Path -LiteralPath $rd) { Remove-Item -LiteralPath $rd -Recurse -Force }
            Write-Log "  [remove] $($s.Id) assets"
        }
        $ProgressBar.Value = 100
        Write-Log "=== Uninstall complete! ==="
        [System.Windows.Forms.MessageBox]::Show((T "UninstallDone"), (T "WinTitle"), "OK", "Information") | Out-Null
    } catch {
        Write-Log "ERROR: $($_.Exception.Message)"
        [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "Uninstall Error", "OK", "Error") | Out-Null
    } finally {
        Set-Busy $false
        Refresh-Status | Out-Null
    }
})

# Startup auto-detect
$autoPath = Find-DefaultViseRoot
if ($autoPath) {
    $TxtTarget.Text = $autoPath
}
Apply-Language
Write-Log "Installer ready. Repo: $($Script:RepoDir)"
if ($autoPath) {
    Write-Log "Auto-detected VISE folder: $autoPath"
}

[void]$Form.ShowDialog()
