#Requires -RunAsAdministrator
[CmdletBinding()]
param(
  [string]$LanIP,
  [switch]$Stop
)
$ErrorActionPreference = 'Stop'
$VmIP = '192.168.56.105'
$Port = 9443
$RuleName = 'KubeLab-LAN-9443'
$Rule = Get-NetFirewallRule -Name $RuleName -ErrorAction SilentlyContinue
if ($Stop) {
    if (-not $Rule) { Write-Output 'No KubeLab sharing rule exists.'; return }
    $Address = ($Rule | Get-NetFirewallAddressFilter).LocalAddress
    Disable-NetFirewallRule -Name $RuleName | Out-Null
    netsh.exe interface portproxy delete v4tov4 listenaddress=$Address listenport=$Port protocol=tcp
    if ($LASTEXITCODE -ne 0) { throw 'Could not remove the port proxy. Check netsh interface portproxy show all.' }
    Remove-NetFirewallRule -Name $RuleName
    Write-Output 'LAN sharing stopped.'
    return
}
$Candidates = @(Get-NetIPConfiguration | Where-Object {
    $_.NetAdapter.Status -eq 'Up' -and
    $_.NetProfile.NetworkCategory -in @('Private','DomainAuthenticated')
} | ForEach-Object { $_.IPv4Address.IPAddress } | Where-Object {
    ($_ -eq '107.98.39.29' -or $_ -match '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)') -and $_ -notmatch '^192\.168\.56\.'
})
if (-not $LanIP -and $Candidates.Count -eq 1) { $LanIP = $Candidates[0] }
if (-not $LanIP -or $LanIP -notin $Candidates) {
    Write-Output "Private/domain LAN candidates: $($Candidates -join ', ')"
    throw 'Specify -LanIP with the IPv4 address of a trusted Private or Domain network.'
}
# Derive the on-link subnet from the actual interface, without assuming /24.
$LocalIP = @(Get-NetIPAddress -AddressFamily IPv4 -IPAddress $LanIP -AddressState Preferred)
if ($LocalIP.Count -ne 1) { throw 'Expected one active adapter with this IP.' }
$Prefix = [int]$LocalIP[0].PrefixLength
if ($Prefix -lt 1 -or $Prefix -ge 32) { throw 'No on-link subnet available for this IP.' }
$Octets = ([System.Net.IPAddress]::Parse($LanIP)).GetAddressBytes()
for ($i = 0; $i -lt 4; $i++) {
    $Bits = [Math]::Min(8, [Math]::Max(0, ($Prefix - 8 * $i)))
    $Octets[$i] = $Octets[$i] -band ((255 -shl (8 - $Bits)) -band 255)
}
$Subnet = ($Octets -join '.') + '/' + $Prefix
$Adapter = $LocalIP[0].InterfaceAlias
$Category = (Get-NetConnectionProfile -InterfaceIndex $LocalIP[0].InterfaceIndex).NetworkCategory
$FirewallProfile = switch ($Category) {
    'DomainAuthenticated' { 'Domain' }
    'Private' { 'Private' }
    default { throw 'This adapter is not on a trusted network.' }
}
if ((Get-NetFirewallProfile -PolicyStore ActiveStore -Name $FirewallProfile).Enabled -ne 'True') {
    throw 'Enable Windows Firewall on this network before sharing.'
}
Write-Output "KubeLab adapter: $Adapter. Allowed source network: $Subnet"
if ($Rule) {
    $Existing = ($Rule | Get-NetFirewallAddressFilter).LocalAddress
    if ($LanIP -notin $Existing -or $Subnet -notin ($Rule | Get-NetFirewallAddressFilter).RemoteAddress) { throw 'A previous address is configured. Run with -Stop first.' }
} elseif (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    throw 'Windows port 9443 is already in use.'
}
if (-not (Test-NetConnection -ComputerName $VmIP -Port $Port -InformationLevel Quiet)) {
    throw 'Cannot connect to the VM on port 9443. Check the VirtualBox host-only adapter and ./run-lan.sh.'
}
if ((Get-Service iphlpsvc).Status -ne 'Running') { Start-Service iphlpsvc }
Write-Output 'Configuring the TLS certificate. Record its SHA256 fingerprint for participants.'
ssh.exe "dev@$VmIP" "cd /home/dev/ipa-dev/cka-lab && ./lan.sh address $LanIP"
if ($LASTEXITCODE -ne 0) { throw 'VM certificate setup failed.' }
Start-Sleep -Seconds 3
if (-not $Rule) {
    netsh.exe interface portproxy add v4tov4 listenaddress=$LanIP listenport=$Port connectaddress=$VmIP connectport=$Port protocol=tcp
    if ($LASTEXITCODE -ne 0) { throw 'Could not configure port forwarding.' }
    try {
        New-NetFirewallRule -Name $RuleName -DisplayName 'KubeLab HTTPS (LAN only)' -Action Allow -Direction Inbound -Protocol TCP -LocalAddress $LanIP -LocalPort $Port -RemoteAddress $Subnet -InterfaceAlias $Adapter -Profile $FirewallProfile | Out-Null
    } catch {
        netsh.exe interface portproxy delete v4tov4 listenaddress=$LanIP listenport=$Port protocol=tcp
        throw
    }
}
if (-not (Test-NetConnection -ComputerName $LanIP -Port $Port -InformationLevel Quiet)) {
    throw 'No listener. Check IP Helper and netsh interface portproxy show all.'
}
Write-Output "KubeLab LAN URL: https://${LanIP}:9443/"
Write-Output 'To stop sharing: .\Share-KubeLab.ps1 -Stop'
