param(
    [string]$SettingsPath = (Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Pomotask\MyDayWidget.json')
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, System.Net.Http
. (Join-Path $PSScriptRoot 'SessionStore.ps1')
$sessionPath = [IO.Path]::ChangeExtension([IO.Path]::GetFullPath($SettingsPath), '.session')

function ConvertTo-ApiBase([string]$Value) {
    $uri = $null
    if (![uri]::TryCreate($Value.Trim(), [UriKind]::Absolute, [ref]$uri) -or
        ($uri.Scheme -ne 'https' -and !($uri.Scheme -eq 'http' -and $uri.IsLoopback)) -or
        $uri.UserInfo -or $uri.Query -or $uri.Fragment) {
        throw 'Set EXPO_PUBLIC_API_BASE_URL_MS1 in react-native/.env to an HTTPS API URL. A local API can use HTTP.'
    }
    return $uri.AbsoluteUri.TrimEnd('/') + '/'
}

function Read-ApiBase {
    $envPath = Join-Path $PSScriptRoot '..\react-native\.env'
    if (Test-Path -LiteralPath $envPath) {
        $entry = Select-String -LiteralPath $envPath -Encoding UTF8 -Pattern '^\s*EXPO_PUBLIC_API_BASE_URL_MS1\s*=\s*(?:"([^"]*)"|''([^'']*)''|([^#]*?))\s*(?:#.*)?$' |
            Select-Object -Last 1
        if ($entry) {
            $value = $entry.Matches[0].Groups | Select-Object -Skip 1 | Where-Object Success | Select-Object -First 1
            if ($value.Value.Trim()) { return (ConvertTo-ApiBase $value.Value) }
        }
    }
    throw 'Set EXPO_PUBLIC_API_BASE_URL_MS1 in react-native/.env before signing in.'
}

function Read-Settings {
    try {
        if (Test-Path -LiteralPath $SettingsPath) {
            $saved = Get-Content -LiteralPath $SettingsPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($saved.PSObject.Properties['ApiBaseUrl']) {
                $saved.PSObject.Properties.Remove('ApiBaseUrl')
                $saved | ConvertTo-Json | Set-Content -LiteralPath $SettingsPath -Encoding UTF8
            }
            return $saved
        }
    } catch {
        Write-Verbose 'Saved widget settings could not be read.'
    }
    return $null
}

$settings = Read-Settings

$reader = [System.Xml.XmlReader]::Create((Join-Path $PSScriptRoot 'MyDay.xaml'))
try { $window = [Windows.Markup.XamlReader]::Load($reader) }
finally { $reader.Dispose() }

$view = @{}
foreach ($name in @('DragHeader', 'TaskCount', 'TaskScroll', 'TaskList', 'EmptyText', 'SignInPanel',
                   'UserBox', 'PasswordBox', 'SignInButton', 'StatusText')) {
    $view[$name] = $window.FindName($name)
}
$view.DragHeader.Add_MouseLeftButtonDown({
    param($sender, $eventArgs)
    $eventArgs.Handled = $true
    $window.DragMove()
})
$workArea = [System.Windows.SystemParameters]::WorkArea
$window.Left = [Math]::Max($workArea.Left, $workArea.Right - $window.Width - 20)
$window.Top = $workArea.Top + 20
if ($null -ne $settings.Left -and $null -ne $settings.Top) {
    $minimumX = [System.Windows.SystemParameters]::VirtualScreenLeft
    $minimumY = [System.Windows.SystemParameters]::VirtualScreenTop
    $maximumX = $minimumX + [System.Windows.SystemParameters]::VirtualScreenWidth - 90
    $maximumY = $minimumY + [System.Windows.SystemParameters]::VirtualScreenHeight - 45
    if ($settings.Left -ge $minimumX -and $settings.Left -le $maximumX -and
        $settings.Top -ge $minimumY -and $settings.Top -le $maximumY) {
        $window.Left = $settings.Left
        $window.Top = $settings.Top
    }
}

$handler = New-Object System.Net.Http.HttpClientHandler
$handler.AllowAutoRedirect = $false
$client = New-Object System.Net.Http.HttpClient($handler)
$client.Timeout = [TimeSpan]::FromSeconds(12)
$state = @{
    ApiBaseUrl = $null
    Token = $null
    RefreshToken = $null
    SessionSaveFailed = $false
    Pending = $null
    Updated = $null
    Renewed = $false
}

function Set-SignedIn([bool]$SignedIn) {
    $view.SignInPanel.Visibility = if ($SignedIn) { 'Collapsed' } else { 'Visible' }
    $view.TaskScroll.Visibility = if ($SignedIn) { 'Visible' } else { 'Collapsed' }
}

function Clear-Session {
    $state.ApiBaseUrl = $null
    $state.Token = $null
    $state.RefreshToken = $null
    $state.SessionSaveFailed = $false
    $state.Updated = $null
    $state.Renewed = $false
    $view.TaskList.ItemsSource = $null
    $view.TaskCount.Text = ''
    $view.EmptyText.Visibility = 'Collapsed'
    Set-SignedIn $false
}

function Start-Request([string]$Kind, [hashtable]$LoginBody) {
    if ($state.Pending) { return }
    switch ($Kind) {
        'login' {
            $route = 'auth/login'
            $body = $LoginBody
        }
        'renew' {
            $route = 'auth/refresh'
            $body = @{ refresh_token = $state.RefreshToken }
        }
        'tasks' {
            $route = 'task'
            $body = @{ filters = @{ filter = 'my_day'; tag_names = @() }; search_term = $null }
        }
    }
    $message = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Post, ($state.ApiBaseUrl + $route))
    try {
        $message.Content = New-Object System.Net.Http.StringContent(
            (ConvertTo-Json -InputObject $body -Depth 4 -Compress), [System.Text.Encoding]::UTF8, 'application/json')
        if ($Kind -eq 'tasks') {
            $message.Headers.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue('Bearer', $state.Token)
        }
        $state.Pending = @{ Kind = $Kind; Message = $message; Task = $client.SendAsync($message) }
    } catch {
        $message.Dispose()
        throw
    }
    $view.SignInPanel.IsEnabled = $false
    if ($Kind -eq 'login') { $view.StatusText.Text = 'Signing in...' }
}

function Show-LoadError {
    if ($state.Updated) {
        $view.StatusText.Text = "Could not refresh. Showing the list from $($state.Updated.ToString('h:mm tt'))."
    } else {
        $view.StatusText.Text = 'Could not connect to Pomotask. Check react-native/.env and try again.'
    }
}

function Start-Refresh {
    if ($state.Pending -or !($state.Token -or $state.RefreshToken)) { return }
    try {
        if ($state.Token) { Start-Request 'tasks' } else { Start-Request 'renew' }
    } catch {
        Show-LoadError
    }
}

function Receive-Request {
    $pending = $state.Pending
    if (!$pending -or !$pending.Task.IsCompleted) { return }
    $state.Pending = $null
    $response = $null
    try {
        $response = $pending.Task.GetAwaiter().GetResult()
        if ([int]$response.StatusCode -eq 401) {
            if ($pending.Kind -eq 'tasks' -and $state.RefreshToken -and !$state.Renewed) {
                $state.Renewed = $true
                $state.Token = $null
                Start-Request 'renew'
            } else {
                $saved = Read-WidgetSession $sessionPath $state.ApiBaseUrl
                if ($saved -and $pending.Kind -ne 'login' -and
                    (($state.RefreshToken -and $saved.RefreshToken -ceq $state.RefreshToken) -or
                     ($state.Token -and $saved.Token -ceq $state.Token))) {
                    try { [IO.File]::Delete($sessionPath) }
                    catch { Write-Verbose 'Could not remove the expired widget session.' }
                }
                Clear-Session
                $view.StatusText.Text = if ($pending.Kind -eq 'login') {
                    'Sign-in was rejected. Check your credentials and try again.'
                } else {
                    'Your saved session expired. Sign in again.'
                }
            }
            return
        }
        if (!$response.IsSuccessStatusCode) { throw 'Pomotask returned an error.' }
        $payload = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
        if ($pending.Kind -ne 'tasks') {
            if (!$payload.data.token) { throw 'The server did not return a Pomotask token.' }
            $state.Token = [string]$payload.data.token
            if ($pending.Kind -eq 'login') { $state.RefreshToken = [string]$payload.data.refresh_token }
            try {
                Save-WidgetSession $sessionPath $state.ApiBaseUrl $state.Token $state.RefreshToken
                $state.SessionSaveFailed = $false
            } catch {
                $state.SessionSaveFailed = $true
                Write-Verbose 'Could not save the widget session.'
            }
            Set-SignedIn $true
            Start-Request 'tasks'
        } else {
            if ($null -eq $payload.data -or $null -eq $payload.data.PSObject.Properties['tasks']) {
                throw 'The server did not return a My Day list.'
            }
            $items = @(
                foreach ($item in $payload.data.tasks) {
                    $details = @()
                    if ($item.from_time) { $details += [string]$item.from_time }
                    if ($item.record_type -eq 'point_task') { $details += 'From Points' }
                    [pscustomobject]@{ Title = [string]$item.title; Detail = $details -join ' | ' }
                }
            )
            $view.TaskList.ItemsSource = $items
            $view.TaskCount.Text = if ($items.Count -eq 1) { '1 open item' } else { "$($items.Count) open items" }
            $view.EmptyText.Visibility = if ($items.Count) { 'Collapsed' } else { 'Visible' }
            $state.Updated = Get-Date
            $state.Renewed = $false
            $view.StatusText.Text = if ($state.SessionSaveFailed) {
                'Could not save your sign-in for the next launch.'
            } else {
                "Updated $($state.Updated.ToString('h:mm tt'))"
            }
        }
    } catch {
        Show-LoadError
    } finally {
        if ($response) { $response.Dispose() }
        $pending.Message.Dispose()
        if (!$state.Pending) {
            $view.SignInPanel.IsEnabled = $true
        }
    }
}

$view.SignInButton.Add_Click({
    $password = $view.PasswordBox.SecurePassword
    if (!$view.UserBox.Text.Trim() -or !$password.Length) {
        $password.Dispose()
        $view.StatusText.Text = 'Enter your Pomotask username and password.'
        return
    }
    try {
        $base = Read-ApiBase
        Clear-Session
        $state.ApiBaseUrl = $base
        $credential = New-Object System.Management.Automation.PSCredential($view.UserBox.Text.Trim(), $password)
        Start-Request 'login' @{
            username = $credential.UserName
            password = $credential.GetNetworkCredential().Password
            remember_session = $true
        }
    } catch {
        $view.StatusText.Text = $_.Exception.Message
    } finally {
        $view.PasswordBox.Clear()
        $password.Dispose()
    }
})

function Restore-Session {
    try {
        $base = Read-ApiBase
    } catch {
        $view.StatusText.Text = $_.Exception.Message
        return
    }
    $saved = Read-WidgetSession $sessionPath $base
    if (!$saved) { return }
    $state.ApiBaseUrl = $base
    $state.Token = [string]$saved.Token
    $state.RefreshToken = [string]$saved.RefreshToken
    Set-SignedIn $true
    $view.StatusText.Text = 'Restoring your session...'
    Start-Refresh
}

$window.Add_Loaded({
    Restore-Session
    if ($view.SignInPanel.Visibility -eq 'Visible') { [void]$view.UserBox.Focus() }
})

$poll = New-Object System.Windows.Threading.DispatcherTimer
$poll.Interval = [TimeSpan]::FromMilliseconds(150)
$poll.Add_Tick({ Receive-Request })
$refresh = New-Object System.Windows.Threading.DispatcherTimer
$refresh.Interval = [TimeSpan]::FromSeconds(15)
$refresh.Add_Tick({ Start-Refresh })
$window.Add_Closing({
    try {
        $directory = Split-Path -Parent ([IO.Path]::GetFullPath($SettingsPath))
        [void][IO.Directory]::CreateDirectory($directory)
        @{
            Left = $window.RestoreBounds.Left
            Top = $window.RestoreBounds.Top
        } | ConvertTo-Json | Set-Content -LiteralPath $SettingsPath -Encoding UTF8
    } catch {
        Write-Verbose 'Could not save the widget position.'
    }
})

try {
    $poll.Start()
    $refresh.Start()
    [void]$window.ShowDialog()
} finally {
    $poll.Stop()
    $refresh.Stop()
    $client.Dispose()
    if ($state.Pending) { $state.Pending.Message.Dispose() }
    Clear-Session
}
