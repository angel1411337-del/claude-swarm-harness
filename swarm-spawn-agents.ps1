# swarm-spawn-agents.ps1
# Opens Windows Terminal tabs, each with Claude Code in a worktree
#
# Usage:
#   .\swarm-spawn-agents.ps1                              # Auto-detect from tasks.md
#   .\swarm-spawn-agents.ps1 -ProjectPath C:\projects\app # Specify project
#   .\swarm-spawn-agents.ps1 -Units "models","api","ui"   # Specify units manually
#
# Prerequisites:
#   - Windows Terminal (wt.exe) installed
#   - Claude Code CLI installed
#   - Git worktrees already created via /swarm-spawn

param(
    [string]$ProjectPath = (Get-Location),
    [string[]]$Units = @(),
    [switch]$AutoKickoff = $false,
    [switch]$DryRun = $false
)

# Colors
$Green = "Green"
$Yellow = "Yellow"
$Red = "Red"
$Cyan = "Cyan"

Write-Host ""
Write-Host "========================================" -ForegroundColor $Cyan
Write-Host "  TDD-OOP Swarm Agent Spawner" -ForegroundColor $Cyan
Write-Host "========================================" -ForegroundColor $Cyan
Write-Host ""

# Resolve project path
$ProjectPath = Resolve-Path $ProjectPath -ErrorAction SilentlyContinue
if (-not $ProjectPath) {
    Write-Host "Error: Project path not found" -ForegroundColor $Red
    exit 1
}

$ProjectName = Split-Path $ProjectPath -Leaf
$ParentPath = Split-Path $ProjectPath -Parent

Write-Host "Project: $ProjectName" -ForegroundColor $Green
Write-Host "Path: $ProjectPath" -ForegroundColor $Green
Write-Host ""

# If no units specified, try to read from tasks.md
if ($Units.Count -eq 0) {
    $tasksFile = Join-Path $ProjectPath ".claude\docs\tasks.md"
    
    if (Test-Path $tasksFile) {
        Write-Host "Reading units from tasks.md..." -ForegroundColor $Yellow
        
        # Pattern matches: ### Unit 1: Models or ### Unit 2: API Layer
        $matches = Select-String -Path $tasksFile -Pattern "^### Unit \d+: (.+)$" -AllMatches
        
        if ($matches) {
            $Units = $matches | ForEach-Object {
                $unitName = $_.Matches.Groups[1].Value.Trim()
                # Convert to worktree-friendly name: "API Layer" -> "api-layer"
                $unitName -replace '\s+', '-' -replace '[^\w-]', '' | ForEach-Object { $_.ToLower() }
            }
            Write-Host "Found $($Units.Count) units: $($Units -join ', ')" -ForegroundColor $Green
        } else {
            Write-Host "No units found in tasks.md" -ForegroundColor $Yellow
            Write-Host "Define units with /swarm-architect first, or specify -Units manually" -ForegroundColor $Yellow
            exit 1
        }
    } else {
        Write-Host "tasks.md not found at: $tasksFile" -ForegroundColor $Red
        Write-Host ""
        Write-Host "Either:" -ForegroundColor $Yellow
        Write-Host "  1. Run /swarm-architect first to create tasks.md" -ForegroundColor $Yellow
        Write-Host "  2. Specify units manually: -Units 'models','api','frontend'" -ForegroundColor $Yellow
        exit 1
    }
}

Write-Host ""

# Check for Windows Terminal
$wtPath = Get-Command wt.exe -ErrorAction SilentlyContinue
if (-not $wtPath) {
    Write-Host "Error: Windows Terminal (wt.exe) not found" -ForegroundColor $Red
    Write-Host "Install from: https://aka.ms/terminal" -ForegroundColor $Yellow
    exit 1
}

# Verify worktrees exist and spawn agents
$spawned = 0
$missing = @()

foreach ($unit in $Units) {
    # Worktree naming convention: projectname-unitname
    $worktreeName = "$ProjectName-$unit"
    $worktreePath = Join-Path $ParentPath $worktreeName
    
    if (Test-Path $worktreePath) {
        if ($DryRun) {
            Write-Host "[DRY RUN] Would spawn: $unit -> $worktreePath" -ForegroundColor $Cyan
        } else {
            Write-Host "Spawning agent: $unit" -ForegroundColor $Green
            
            if ($AutoKickoff) {
                # Auto-kickoff mode: pipe command to claude (exits after)
                $kickoffCmd = "/swarm-kickoff $unit"
                wt -w 0 new-tab --title "Unit: $unit" -d $worktreePath powershell -NoExit -Command "Write-Host 'Auto-running: $kickoffCmd' -ForegroundColor Cyan; echo '$kickoffCmd' | claude"
            } else {
                # Interactive mode: just start claude
                wt -w 0 new-tab --title "Unit: $unit" -d $worktreePath powershell -NoExit -Command "claude"
            }
            
            $spawned++
            
            # Small delay to prevent race conditions
            Start-Sleep -Milliseconds 500
        }
    } else {
        $missing += $unit
        Write-Host "Worktree not found: $worktreePath" -ForegroundColor $Yellow
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor $Cyan

if ($DryRun) {
    Write-Host "DRY RUN COMPLETE" -ForegroundColor $Yellow
    Write-Host "Would spawn $($Units.Count - $missing.Count) agents" -ForegroundColor $Yellow
} else {
    Write-Host "Spawned $spawned agent(s)" -ForegroundColor $Green
}

if ($missing.Count -gt 0) {
    Write-Host ""
    Write-Host "Missing worktrees for: $($missing -join ', ')" -ForegroundColor $Yellow
    Write-Host "Run /swarm-spawn in your project first to create them" -ForegroundColor $Yellow
}

if (-not $DryRun -and $spawned -gt 0 -and -not $AutoKickoff) {
    Write-Host ""
    Write-Host "Next step in each tab:" -ForegroundColor $Cyan
    Write-Host "  /swarm-kickoff <unit-name>" -ForegroundColor $Cyan
    Write-Host ""
    Write-Host "Example:" -ForegroundColor $Yellow
    foreach ($unit in $Units | Select-Object -First 3) {
        Write-Host "  /swarm-kickoff $unit"
    }
}

Write-Host "========================================" -ForegroundColor $Cyan
Write-Host ""
