# Shared by metamove_up.ps1 and the launcher.
# Login of the robot controller as a curl config line for "curl -K -" (stdin), so it never
# shows up in the process list. From GOFA_USER / GOFA_PASS or secrets.local.env in the
# repository root (git-ignored, docs/local-secrets.md). $null when nothing is configured.
function Get-ControllerCurlAuth([string]$repo) {
    $user = $env:GOFA_USER; $pass = $env:GOFA_PASS
    $envFile = Join-Path $repo 'secrets.local.env'
    if (Test-Path $envFile) {
        foreach ($line in Get-Content $envFile) {
            if ($line -match '^\s*GOFA_USER\s*=\s*(.*?)\s*$' -and -not $user) { $user = $Matches[1].Trim('"', "'") }
            if ($line -match '^\s*GOFA_PASS\s*=\s*(.*?)\s*$' -and -not $pass) { $pass = $Matches[1].Trim('"', "'") }
        }
    }
    if (-not $user -or -not $pass) { return $null }
    $escape = { param($v) $v.Replace('\', '\\').Replace('"', '\"') }
    return 'user = "{0}:{1}"' -f (& $escape $user), (& $escape $pass)
}
