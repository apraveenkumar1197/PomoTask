Add-Type -AssemblyName System.Security

function Read-WidgetSession([string]$Path, [string]$ApiBase) {
    if (![IO.File]::Exists($Path)) { return $null }
    $plain = $null
    try {
        $entropy = [Text.Encoding]::UTF8.GetBytes($ApiBase)
        $plain = [Security.Cryptography.ProtectedData]::Unprotect(
            [IO.File]::ReadAllBytes($Path), $entropy, [Security.Cryptography.DataProtectionScope]::CurrentUser)
        $session = [Text.Encoding]::UTF8.GetString($plain) | ConvertFrom-Json
        if ($session.Token -is [string] -and $session.Token) { return $session }
    } catch {
        Write-Verbose 'The saved widget session could not be read for this account and API.'
    } finally {
        if ($plain) { [Array]::Clear($plain, 0, $plain.Length) }
    }
    return $null
}

function Save-WidgetSession([string]$Path, [string]$ApiBase, [string]$Token, [string]$RefreshToken) {
    $plain = [Text.Encoding]::UTF8.GetBytes(
        (@{ Token = $Token; RefreshToken = $RefreshToken } | ConvertTo-Json -Compress))
    $temporary = $Path + '.' + [Guid]::NewGuid().ToString('N') + '.tmp'
    try {
        $entropy = [Text.Encoding]::UTF8.GetBytes($ApiBase)
        $encrypted = [Security.Cryptography.ProtectedData]::Protect(
            $plain, $entropy, [Security.Cryptography.DataProtectionScope]::CurrentUser)
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path))
        [IO.File]::WriteAllBytes($temporary, $encrypted)
        if ([IO.File]::Exists($Path)) {
            [IO.File]::Replace($temporary, $Path, [NullString]::Value)
        } else {
            [IO.File]::Move($temporary, $Path)
        }
    } finally {
        [Array]::Clear($plain, 0, $plain.Length)
        [IO.File]::Delete($temporary)
    }
}

