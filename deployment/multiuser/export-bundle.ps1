# Builds the multi-user images and packs them with the runtime files into one archive for EC2 (see AWS.md).
# Run from anywhere: powershell -ExecutionPolicy Bypass -File deployment\multiuser\export-bundle.ps1
$ErrorActionPreference = "Stop"
$multiuser = $PSScriptRoot
$deployment = Split-Path $multiuser -Parent
$repository = Split-Path $deployment -Parent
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
    "multiuser\aws\user-data.sh",
    "multiuser\session-manager\set_password.py"
)
foreach ($file in $files) {
    $target = Join-Path "$stage\deployment" $file
    New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null
    Copy-Item (Join-Path $deployment $file) $target
}
Copy-Item "$multiuser\aws\install-bundle.sh" "$stage\install.sh"

# Which source and images this bundle holds, for checking an instance against a build.
$commit = git -C $repository rev-parse --short HEAD
$changes = git -C $repository status --porcelain
$source = if ($changes) { "$commit with uncommitted changes" } else { $commit }
# Creation times, unlike image IDs, read the same after docker load on any Docker engine.
$imageTimes = foreach ($image in $images) { "  $image created $(docker image inspect --format '{{.Created}}' $image)" }
$version = @("Built: $((Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))", "Source: $source", "Images:") + $imageTimes
[IO.File]::WriteAllText("$stage\VERSION.txt", ($version -join "`n") + "`n")

Write-Host "Compressing..."
if (Test-Path $archive) { Remove-Item -Force $archive }
& "$env:SystemRoot\System32\tar.exe" -czf $archive -C $dist quikquak-bundle
if ($LASTEXITCODE -ne 0) { throw "Compression failed." }
Remove-Item -Recurse -Force $stage

Write-Host "Checking the archive..."
$entries = & "$env:SystemRoot\System32\tar.exe" -tzf $archive
if ($LASTEXITCODE -ne 0) { throw "The archive cannot be read." }
$expected = @("quikquak-bundle/install.sh", "quikquak-bundle/VERSION.txt", "quikquak-bundle/images/quikquak-images.tar") +
    ($files | ForEach-Object { "quikquak-bundle/deployment/" + $_.Replace("\", "/") })
$missing = $expected | Where-Object { $entries -notcontains $_ }
if ($missing) { throw "Missing from the archive: $($missing -join ', ')" }
$secrets = $entries | Where-Object { $_ -match "(^|/)(\.env|password_hash|secrets/)" }
if ($secrets) { throw "Secrets in the archive: $($secrets -join ', ')" }

$hash = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
[IO.File]::WriteAllText("$archive.sha256", "$hash  quikquak-bundle.tar.gz`n")
$recorded = (Get-Content "$archive.sha256" -Raw).Split(" ")[0]
if ($recorded -ne (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()) { throw "Checksum verification failed." }
$sizeGb = [math]::Round((Get-Item $archive).Length / 1GB, 2)
Write-Host "Bundle: $archive ($sizeGb GB, $($entries.Count) entries)"
Write-Host "Source: $source"
Write-Host "SHA-256: $hash (verified)"
