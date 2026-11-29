<#
.SYNOPSIS
  Sets the browser login for https://euler-stats.dawei7.com.

.DESCRIPTION
  Prompts for a username + password, creates a bcrypt htpasswd entry locally
  (via Go + golang.org/x/crypto/bcrypt) and stores it as the GitHub Actions
  secret EULER_STATS_AUTH. The plain password never leaves this machine and is
  never passed on a command line. Redeploy afterwards (push or run the
  "Deploy Server Stack" workflow) so Traefik picks up the new login.

.EXAMPLE
  ./scripts/set-euler-stats-auth.ps1
#>
param(
  [string]$Repo = "dawei7/dawei7",
  [string]$SecretName = "EULER_STATS_AUTH"
)

$ErrorActionPreference = "Stop"
# Pipe UTF-8 (no BOM) to native commands so non-ASCII passwords hash correctly.
$OutputEncoding = New-Object System.Text.UTF8Encoding $false

foreach ($cmd in "go", "gh") {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "'$cmd' is required but not on PATH." }
}

$user = Read-Host "Username (default: david)"
if ([string]::IsNullOrWhiteSpace($user)) { $user = "david" }
if ($user -match "[:\s]") { throw "Username must not contain ':' or whitespace." }

function Read-Plain([string]$prompt) {
  $sec = Read-Host $prompt -AsSecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}

$pw1 = Read-Plain "Password (min. 12 characters)"
$pw2 = Read-Plain "Repeat password"
if ($pw1 -ne $pw2) { throw "Passwords do not match." }
if ($pw1.Length -lt 12) { throw "Password too short (min. 12 characters)." }

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("euler-auth-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
  @'
package main

import (
	"bufio"
	"fmt"
	"os"
	"strings"

	"golang.org/x/crypto/bcrypt"
)

func main() {
	pw, _ := bufio.NewReader(os.Stdin).ReadString('\n')
	pw = strings.TrimRight(pw, "\r\n")
	h, err := bcrypt.GenerateFromPassword([]byte(pw), 12)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	fmt.Print(string(h))
}
'@ | Set-Content -Path (Join-Path $tmp "main.go") -Encoding ascii

  Push-Location $tmp
  # Windows PowerShell turns native stderr into terminating errors under "Stop".
  $ErrorActionPreference = "Continue"
  try {
    go mod init euler-auth-hash 2>&1 | Out-Null
    # Pinned to the version euler-stats already uses (cached; no toolchain bump).
    go get golang.org/x/crypto@v0.31.0 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "go get golang.org/x/crypto failed." }
    $hash = ($pw1 | go run .)
    if ($LASTEXITCODE -ne 0 -or -not "$hash".StartsWith('$2')) { throw "bcrypt hashing failed." }
  } finally { Pop-Location; $ErrorActionPreference = "Stop" }
} finally {
  Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
  $pw1 = $null; $pw2 = $null
}

"$user`:$hash" | gh secret set $SecretName --repo $Repo
if ($LASTEXITCODE -ne 0) { throw "gh secret set failed." }

Write-Host ""
Write-Host "Secret $SecretName set for $Repo (user '$user')." -ForegroundColor Green
Write-Host "Redeploy to apply:  gh workflow run deploy.yml --repo $Repo"
