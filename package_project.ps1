# Builds a shareable zip of the project: source, docs and research, without virtual environments, build output,
# datasets, private user data or secrets.
#
#   powershell -ExecutionPolicy Bypass -File package_project.ps1                  # source + docs only
#   powershell -ExecutionPolicy Bypass -File package_project.ps1 -IncludeModels   # + live model checkpoints (~75 MB)
#   powershell -ExecutionPolicy Bypass -File package_project.ps1 -IncludeApk      # + latest release APK (~55 MB)
#
# Output: D:\TrueFrame-X_<date>.zip (next to the project folder, never on C:).

param([switch]$IncludeModels, [switch]$IncludeApk, [string]$OutDir = "D:\")

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$stage = Join-Path $env:TEMP "trueframe_pkg"
if ($env:TEMP -like "C:*") { $stage = "D:\Tools\trueframe_pkg" }   # keep staging off the full C: drive
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
$dst = Join-Path $stage "TrueFrame-X"

# Folders never shipped: generated folders by name (anywhere in the tree), data folders by full path
# (a bare "models"/"data" name would also drop source folders such as android_app/lib/models)
$excludeDirs = @("venv", "node_modules", ".dart_tool", "build", "__pycache__", ".pytest_cache", ".gradle", ".idea",
                 ".vscode", ".github", "dist", "ephemeral") +
               @("datasets", "Video", "release", "backend\logs", "backend\data", "backend\models" | ForEach-Object { Join-Path $root $_ })
# Files never shipped: secrets, machine-specific config, local databases, editor lock files
$excludeFiles = @(".env", "local.properties", "*.db", "*.db-wal", "*.db-shm", "*.log", "~$*", "*.pyc",
                  "kaggle.json", "hf_token.txt", "*.jks", "*.keystore", "key.properties", "ngrok.yml")

robocopy $root $dst /E /NFL /NDL /NJH /NJS /NP /XD @excludeDirs /XF @excludeFiles | Out-Null
if ($LASTEXITCODE -ge 8) { throw "copy failed (robocopy $LASTEXITCODE)" }

# The built dashboard is what the backend serves, so keep it even though "dist" is excluded above.
robocopy (Join-Path $root "dashboard\dist") (Join-Path $dst "dashboard\dist") /E /NFL /NDL /NJH /NJS /NP | Out-Null

if ($IncludeModels) {
    $m = Join-Path $dst "backend\models"
    New-Item -ItemType Directory -Force $m | Out-Null
    foreach ($f in "face_clip_ft_l14.pt", "ai_frame_probe_v2_kahani.joblib", "deepfake_efficientnet_b4_reels.pth",
                   "generated_branch_v1.joblib") {
        Copy-Item (Join-Path $root "backend\models\$f") $m
    }
}
if ($IncludeApk) {
    $apk = Get-ChildItem (Join-Path $root "release") -Filter "*.apk" | Sort-Object LastWriteTime | Select-Object -Last 1
    New-Item -ItemType Directory -Force (Join-Path $dst "release") | Out-Null
    Copy-Item $apk.FullName (Join-Path $dst "release")
}

# Empty folders the code expects at runtime
foreach ($d in "backend\models", "backend\data", "backend\logs", "datasets") {
    New-Item -ItemType Directory -Force (Join-Path $dst $d) | Out-Null
}

$zip = Join-Path $OutDir ("TrueFrame-X_{0}.zip" -f (Get-Date -Format "yyyy-MM-dd"))
if (Test-Path $zip) { Remove-Item $zip }
# Entry by entry with forward-slash paths: PowerShell 5's Compress-Archive and ZipFile.CreateFromDirectory write
# backslashes, which breaks extraction on macOS/Linux.
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$archive = [IO.Compression.ZipFile]::Open($zip, [IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($f in Get-ChildItem $stage -Recurse -File) {
        $name = $f.FullName.Substring($stage.Length + 1).Replace("\", "/")
        [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $f.FullName, $name, [IO.Compression.CompressionLevel]::Optimal)
    }
    foreach ($d in Get-ChildItem $stage -Recurse -Directory | Where-Object { -not (Get-ChildItem $_.FullName -Force) }) {
        [void]$archive.CreateEntry($d.FullName.Substring($stage.Length + 1).Replace("\", "/") + "/")
    }
} finally { $archive.Dispose() }
Remove-Item $stage -Recurse -Force
"{0}  ({1:N1} MB)" -f $zip, ((Get-Item $zip).Length / 1MB)
