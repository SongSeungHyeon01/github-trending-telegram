# Telegram setup helper.
# - Reads the bot token with hidden input (never printed or saved to disk).
# - Finds your chat id from the messages you sent to the bot.
# - Sends a test message.
# - If this folder has a GitHub remote, stores both values as repository secrets via `gh`.
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$secure = Read-Host 'Paste the bot token from BotFather (input is hidden), then press Enter' -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr).Trim() }  # privacy-allow: reads hidden input, no secret value here
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }

$api = "https://api.telegram.org/bot$token"

try { $me = Invoke-RestMethod "$api/getMe" }
catch { Write-Host 'Token was rejected by Telegram. Copy it again from BotFather and re-run.' -ForegroundColor Red; exit 1 }
Write-Host "OK: bot @$($me.result.username)" -ForegroundColor Green

$chatId = $null
while (-not $chatId) {
    $updates = Invoke-RestMethod "$api/getUpdates"
    $chats = @($updates.result | ForEach-Object { $_.message.chat } | Where-Object { $_ -and $_.type -eq 'private' })
    if ($chats.Count -gt 0) {
        $chatId = [string]$chats[-1].id
    } else {
        Read-Host 'No messages found. Send any message to the bot in Telegram, then press Enter'
    }
}
Write-Host "OK: chat id $chatId" -ForegroundColor Green

$body = @{ chat_id = $chatId; text = 'Trending bot connected! Daily GitHub trending will arrive here at 09:00 KST.' }
Invoke-RestMethod "$api/sendMessage" -Method Post -Body $body | Out-Null
Write-Host 'OK: test message sent. Check Telegram.' -ForegroundColor Green

git remote get-url origin *> $null
if ($LASTEXITCODE -eq 0) {
    gh secret set TELEGRAM_BOT_TOKEN --body $token
    gh secret set TELEGRAM_CHAT_ID --body $chatId
    Write-Host 'OK: GitHub secrets TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID saved.' -ForegroundColor Green
} else {
    Write-Host 'No GitHub remote yet: secrets were not saved. Re-run this script after the repo is created.' -ForegroundColor Yellow
}
$token = $null
