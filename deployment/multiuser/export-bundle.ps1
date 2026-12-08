# Builds the multi-user images and packs them with the runtime files into one archive for EC2 (see AWS.md).
# Run from anywhere: powershell -ExecutionPolicy Bypass -File deployment\multiuser\export-bundle.ps1
$ErrorActionPreference = "Stop"
$multiuser = $PSScriptRoot
$deployment = Split-Path $multiuser -Parent
$dist = Join-Path $multiuser "dist"
$stage = Join-Path $dist "quikquak-bundle"
$archive = Join-Path $dist "quikquak-bundle.tar.gz"
$images = @("quikquak-selkies", "quikquak-session-manager", "nginxinc/nginx-unprivileged:1.28-alpine")

docker compose -f "$multiuser\docker-compose.yml" build quikquak-1 session-manager
if ($LASTEXITCODE -ne 0) { throw "Build failed." }
docker pull --platform linux/amd64 nginxinc/nginx-unprivileged:1.28-alpine
if ($LASTEXITCODE -ne 0) { throw "Pull failed." }
foreach ($image in $images) {
    $platform = docker image inspect --format "{{.Os}}/{{.Architecture}}" $image
    if ($platform -ne "linux/amd64") { throw "$image is $platform, not linux/amd64." }
}

if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force "$stage\images" | Out-Null
Write-Host "Saving images..."
docker save --platform linux/amd64 -o "$stage\images\quikquak-images.tar" @images
if ($LASTEXITCODE -ne 0) { throw "Save failed." }

# Runtime files only. Secrets, .env, session data and uploads live elsewhere and are never copied.
$files = @(
    "quikquak.toml",
    "multiuser\AWS.md",
    "multiuser\docker-compose.yml",
    "multiuser\docker-compose.aws.yml",
    "multiuser\docker-compose.bundle.yml",
    "multiuser\example.env",
    "multiuser\check_network.py",
    "multiuser\gateway\default.conf.template",
    "multiuser\gateway\https.conf.template",
    "multiuser\gateway\routes.conf",
    "multiuser\aws\simulator-firewall.sh",
    "multiuser\aws\quikquak-firewall.service",
    "multiuser\aws\install-certificate.sh",
    "multiuser\session-manager\set_password.py"
)
foreach ($file in $files) {
    $target = Join-Path "$stage\deployment" $file
    New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null
    Copy-Item (Join-Path $deployment $file) $target
}
Copy-Item "$multiuser\aws\install-bundle.sh" "$stage\install.sh"

Write-Host "Compressing..."
if (Test-Path $archive) { Remove-Item -Force $archive }
& "$env:SystemRoot\System32\tar.exe" -czf $archive -C $dist quikquak-bundle
if ($LASTEXITCODE -ne 0) { throw "Compression failed." }
Remove-Item -Recurse -Force $stage

$hash = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
[IO.File]::WriteAllText("$archive.sha256", "$hash  quikquak-bundle.tar.gz`n")
$sizeGb = [math]::Round((Get-Item $archive).Length / 1GB, 2)
Write-Host "Bundle: $archive ($sizeGb GB)"
Write-Host "SHA-256: $hash"
