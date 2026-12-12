param(
  [Parameter(Mandatory = $true)][string]$AuthorizationCommentUrl,
  [Parameter(Mandatory = $true)][string]$TargetSha,
  [Parameter(Mandatory = $true)][ValidateSet('Windows', 'Android', 'Dependencies')][string]$Platform
)

$ErrorActionPreference = 'Stop'

if ($TargetSha -notmatch '^[0-9a-fA-F]{40}$') {
  throw 'Target SHA must be a full 40-character commit SHA.'
}

if ($AuthorizationCommentUrl -notmatch '^https://github\.com/abedkilany/Dashboard/issues/145#issuecomment-([0-9]+)$') {
  throw 'Authorization must link to an issue comment on abedkilany/Dashboard#145.'
}

$commentId = $Matches[1]
$commentJson = & gh api "repos/abedkilany/Dashboard/issues/comments/$commentId"
if ($LASTEXITCODE -ne 0) {
  throw 'Unable to read the authorization comment.'
}
$comment = $commentJson | ConvertFrom-Json

if ($comment.user.login -cne 'abedkilany') {
  throw 'The authorization comment must be authored by the repository owner.'
}
if ($comment.issue_url -cnotmatch '/issues/145$') {
  throw 'The authorization comment is not attached to Issue #145.'
}

$escapedSha = [regex]::Escape($TargetSha.ToLowerInvariant())
$expectedLine = if ($Platform -eq 'Dependencies') {
  "(?im)^\s*AUTHORIZE R02 dependency resolution only at $escapedSha\s*$"
} else {
  "(?im)^\s*AUTHORIZE R02 $Platform package build and validation at $escapedSha\s*$"
}
if ($comment.body -notmatch $expectedLine) {
  throw "The owner comment must authorize R02 $Platform package build and validation for this exact SHA."
}

Write-Host "Owner authorization verified: R02 $Platform at $TargetSha"
