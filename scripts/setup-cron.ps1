# External daily trigger setup (cron-job.org -> GitHub workflow_dispatch).
# - Reads a GitHub fine-grained token and a cron-job.org API key with hidden input.
#   Neither value is printed or written to disk.
# - Checks the GitHub token by triggering the workflow once (safe: the bot sends at most once per day).
# - Creates a cron-job.org job that calls the workflow every day at 08:30 Asia/Seoul,
#   with an email notice from cron-job.org if a call fails.
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Read-Secret([string]$prompt) {
    $secure = Read-Host $prompt -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr).Trim() }  # privacy-allow: hidden input, no secret value here
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}

$repo = (gh repo view --json nameWithOwner -q .nameWithOwner).Trim()
$dispatchUrl = "https://api.github.com/repos/$repo/actions/workflows/trending.yml/dispatches"
$dispatchBody = '{"ref":"main"}'
Write-Host "Repository: $repo"

# 1. GitHub token
$gh = Read-Secret 'Paste the GitHub token (github_pat_...) (input is hidden), then press Enter'
$ghHeaders = @{
    'Authorization'        = "Bearer $gh"
    'Accept'               = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2022-11-28'
    'User-Agent'           = 'trending-telegram-cron'
}
try {
    Invoke-RestMethod $dispatchUrl -Method Post -Headers $ghHeaders -Body $dispatchBody -ContentType 'application/json' | Out-Null
} catch {
    $code = $_.Exception.Response.StatusCode.value__
    Write-Host "GitHub rejected the token (HTTP $code). Check: repository access = only $repo, Actions = Read and write." -ForegroundColor Red
    exit 1
}
Write-Host 'OK: GitHub token can start the workflow.' -ForegroundColor Green

# 2. cron-job.org API key
$cronKey = Read-Secret 'Paste the cron-job.org API key (input is hidden), then press Enter'
$cronHeaders = @{ 'Authorization' = "Bearer $cronKey" }

$existing = (Invoke-RestMethod 'https://api.cron-job.org/jobs' -Headers $cronHeaders).jobs |
    Where-Object { $_.url -eq $dispatchUrl }
foreach ($job in @($existing)) {
    if ($job) {
        Invoke-RestMethod "https://api.cron-job.org/jobs/$($job.jobId)" -Method Delete -Headers $cronHeaders | Out-Null
        Write-Host "Removed old job $($job.jobId) for the same URL."
    }
}

$job = @{
    job = @{
        url            = $dispatchUrl
        title          = 'GitHub Trend Automation Bot (08:30 KST)'
        enabled        = $true
        saveResponses  = $true
        requestMethod  = 1
        requestTimeout = 30
        schedule       = @{
            timezone  = 'Asia/Seoul'
            expiresAt = 0
            hours     = @(8)
            minutes   = @(30)
            mdays     = @(-1)
            months    = @(-1)
            wdays     = @(-1)
        }
        extendedData   = @{
            headers = $ghHeaders
            body    = $dispatchBody
        }
        notification   = @{
            onFailure      = $true
            onFailureCount = 1
            onDisable      = $true
        }
    }
}
$json = $job | ConvertTo-Json -Depth 6
$created = Invoke-RestMethod 'https://api.cron-job.org/jobs' -Method Put -Headers $cronHeaders -Body $json -ContentType 'application/json'
Write-Host "OK: cron-job.org job $($created.jobId) created (daily 08:30 Asia/Seoul)." -ForegroundColor Green

$details = (Invoke-RestMethod "https://api.cron-job.org/jobs/$($created.jobId)" -Headers $cronHeaders).jobDetails
if ($details.nextExecution) {
    $next = [DateTimeOffset]::FromUnixTimeSeconds($details.nextExecution).ToOffset([TimeSpan]::FromHours(9))
    Write-Host "Next run: $($next.ToString('yyyy-MM-dd HH:mm')) KST"
}
$gh = $null; $cronKey = $null; $ghHeaders = $null; $cronHeaders = $null
