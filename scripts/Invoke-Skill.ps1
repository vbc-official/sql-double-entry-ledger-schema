<#
.SYNOPSIS
PowerShell runner for standalone skill repository sql-double-entry-ledger-schema.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/sql-double-entry-ledger-schema'
)

$ErrorActionPreference = 'Stop'
$SkillId = '061'
$SkillSlug = 'sql-double-entry-ledger-schema'
$RepoUrl = 'https://github.com/vbc-official/sql-double-entry-ledger-schema.git'

$RequiredInputs = @(
    @{ Field = 'Ledger Use Case'; Detail = 'Wallet transfers, escrow holds, fee splits, or multi-currency accounting.' },
    @{ Field = 'Currency & Precision'; Detail = 'Supported currencies and smallest units (e.g., USD cents, JPY yen, crypto satoshis).' },
    @{ Field = 'Concurrency & Overdraft Rules'; Detail = 'Which accounts cannot go negative (liability/user wallets) vs system accounts.' },
    @{ Field = 'Throughput Target'; Detail = 'Peak transfers per second and hot-account contention (e.g., platform fee account).' }
)
$Checklist = @(
    'Append-only DDL for accounts, journal_entries, and ledger_lines with integer minor-unit amounts.',
    'DEFERRABLE zero-sum trigger and immutability triggers.',
    'Deadlock-free transfer transaction template with idempotency_key handling.',
    'Daily reconciliation SQL query comparing cached balances against ledger_lines sums.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Immutable Double-Entry Accounting and Wallet Ledger Schema Design'
            Category = 'Database & SQL Engineering'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
