param(
    [string]$ApiBaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$uri = "$($ApiBaseUrl.TrimEnd('/'))/api/index/rebuild"
try {
    $result = Invoke-RestMethod -Method Post -Uri $uri -ContentType "application/json"
    if ($null -ne $result) {
        $result | ConvertTo-Json -Depth 8
    } else {
        Write-Output "Index rebuild request accepted."
    }
} catch {
    throw "Index rebuild request failed at $uri. $($_.Exception.Message)"
}
