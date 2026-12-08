$key = "D:\Dev\Keys\quikquak-ec2.pem"

$ips = @(
    "51.102.73.52",
    "3.71.197.101",
    "52.28.181.126"
)

foreach ($ip in $ips) {
    Write-Host "Uploading bundle to $ip"

    scp -i $key `
        deployment\multiuser\dist\quikquak-bundle.tar.gz `
        deployment\multiuser\dist\quikquak-bundle.tar.gz.sha256 `
        "ubuntu@${ip}:~/"

    if ($LASTEXITCODE -ne 0) {
        throw "Upload failed for $ip"
    }

    Write-Host "Upload completed for $ip"
}