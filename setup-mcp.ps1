#
# TDD-OOP Swarm Framework - MCP Server Setup (PowerShell)
# Installs and configures the 3 core MCP servers for automated swarm coordination
#

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Blue
Write-Host "║     TDD-OOP Swarm Framework - MCP Server Setup              ║" -ForegroundColor Blue
Write-Host "╚══════════════════════════════════════════════════════════════╝" -ForegroundColor Blue
Write-Host ""

#------------------------------------------------------------------------------
# Prerequisites Check
#------------------------------------------------------------------------------

Write-Host "[1/5] Checking prerequisites..." -ForegroundColor Yellow

# Check Node.js
try {
    $nodeVersion = node --version
    Write-Host "  ✓ Node.js installed: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Node.js not found" -ForegroundColor Red
    Write-Host "    Install: winget install OpenJS.NodeJS.LTS"
    exit 1
}

# Check npm
try {
    $npmVersion = npm --version
    Write-Host "  ✓ npm installed: $npmVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ npm not found" -ForegroundColor Red
    exit 1
}

# Check Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  ✓ Python installed: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ! Python not found (required for pytest runner)" -ForegroundColor Yellow
}

# Check uv
try {
    $uvVersion = uv --version 2>&1
    Write-Host "  ✓ uv installed: $uvVersion" -ForegroundColor Green
} catch {
    Write-Host "  ! uv not found - installing..." -ForegroundColor Yellow
    try {
        pip install uv
        Write-Host "  ✓ uv installed" -ForegroundColor Green
    } catch {
        Write-Host "  ! Failed to install uv. Install manually: pip install uv" -ForegroundColor Yellow
    }
}

# Check Git
try {
    $gitVersion = git --version
    Write-Host "  ✓ Git installed: $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Git not found (required for git-mcp-server)" -ForegroundColor Red
    exit 1
}

Write-Host ""

#------------------------------------------------------------------------------
# Install Git MCP Server
#------------------------------------------------------------------------------

Write-Host "[2/5] Installing Git MCP Server (@cyanheads/git-mcp-server)..." -ForegroundColor Yellow
Write-Host "      Provides: worktree management, conflict detection, merge coordination"

$gitInstalled = npm list -g @cyanheads/git-mcp-server 2>&1
if ($gitInstalled -match "git-mcp-server") {
    Write-Host "  ✓ Already installed" -ForegroundColor Green
} else {
    try {
        npm install -g @cyanheads/git-mcp-server
        Write-Host "  ✓ Installed successfully" -ForegroundColor Green
    } catch {
        Write-Host "  ✗ Installation failed" -ForegroundColor Red
    }
}

Write-Host ""

#------------------------------------------------------------------------------
# Install Pytest MCP Runner
#------------------------------------------------------------------------------

Write-Host "[3/5] Installing Pytest MCP Runner (mcp-pytest-runner)..." -ForegroundColor Yellow
Write-Host "      Provides: test discovery, structured results, contract test enforcement"

try {
    $uvxTest = uvx mcp-pytest-runner --help 2>&1
    Write-Host "  ✓ Available via uvx" -ForegroundColor Green
} catch {
    Write-Host "  ! Will be auto-installed on first use via uvx" -ForegroundColor Yellow
}

Write-Host ""

#------------------------------------------------------------------------------
# Install GitHub MCP Server (Optional)
#------------------------------------------------------------------------------

Write-Host "[4/5] Installing GitHub MCP Server (@github/mcp-server)..." -ForegroundColor Yellow
Write-Host "      Provides: PR automation, issue tracking, CI/CD integration"

$githubInstalled = npm list -g @github/mcp-server 2>&1
if ($githubInstalled -match "mcp-server") {
    Write-Host "  ✓ Already installed" -ForegroundColor Green
} else {
    try {
        npm install -g @github/mcp-server
        Write-Host "  ✓ Installed successfully" -ForegroundColor Green
    } catch {
        Write-Host "  ! Installation failed (optional - PR automation won't work)" -ForegroundColor Yellow
    }
}

Write-Host ""

#------------------------------------------------------------------------------
# Configure GitHub Token (Optional)
#------------------------------------------------------------------------------

Write-Host "[5/5] Checking GitHub Token configuration..." -ForegroundColor Yellow

if ($env:GITHUB_TOKEN) {
    Write-Host "  ✓ GITHUB_TOKEN is set" -ForegroundColor Green
} else {
    Write-Host "  ! GITHUB_TOKEN not set (required for PR automation)" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  To enable GitHub features, create a token at:"
    Write-Host "    https://github.com/settings/tokens"
    Write-Host ""
    Write-Host "  Required scopes: " -NoNewline
    Write-Host "repo" -ForegroundColor Blue -NoNewline
    Write-Host ", " -NoNewline
    Write-Host "workflow" -ForegroundColor Blue
    Write-Host ""
    Write-Host "  Then set in PowerShell profile or session:"
    Write-Host '    $env:GITHUB_TOKEN = "ghp_your_token_here"'
    Write-Host ""
    Write-Host "  Or add to system environment variables via:"
    Write-Host "    System Properties > Environment Variables > User variables"
}

Write-Host ""

#------------------------------------------------------------------------------
# Installation Summary
#------------------------------------------------------------------------------

Write-Host "╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Blue
Write-Host "║                    Installation Summary                      ║" -ForegroundColor Blue
Write-Host "╚══════════════════════════════════════════════════════════════╝" -ForegroundColor Blue
Write-Host ""

Write-Host "MCP Server                      Status"
Write-Host "────────────────────────────────────────────────────"

# Git MCP
$gitCheck = npm list -g @cyanheads/git-mcp-server 2>&1
if ($gitCheck -match "git-mcp-server") {
    Write-Host "@cyanheads/git-mcp-server       " -NoNewline
    Write-Host "✓ Ready" -ForegroundColor Green
} else {
    Write-Host "@cyanheads/git-mcp-server       " -NoNewline
    Write-Host "✗ Not installed" -ForegroundColor Red
}

# Pytest MCP
try {
    $uvCheck = Get-Command uvx -ErrorAction Stop
    Write-Host "mcp-pytest-runner               " -NoNewline
    Write-Host "✓ Ready (via uvx)" -ForegroundColor Green
} catch {
    Write-Host "mcp-pytest-runner               " -NoNewline
    Write-Host "✗ uvx not available" -ForegroundColor Red
}

# GitHub MCP
$githubCheck = npm list -g @github/mcp-server 2>&1
if ($githubCheck -match "mcp-server") {
    if ($env:GITHUB_TOKEN) {
        Write-Host "@github/mcp-server              " -NoNewline
        Write-Host "✓ Ready (token set)" -ForegroundColor Green
    } else {
        Write-Host "@github/mcp-server              " -NoNewline
        Write-Host "! Ready (no token)" -ForegroundColor Yellow
    }
} else {
    Write-Host "@github/mcp-server              " -NoNewline
    Write-Host "! Not installed (optional)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "────────────────────────────────────────────────────"
Write-Host ""

#------------------------------------------------------------------------------
# Test Commands
#------------------------------------------------------------------------------

Write-Host "Test your installation with Claude Code:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  # Test git-mcp"
Write-Host "  Use MCP git server to check status of current repo" -ForegroundColor Blue
Write-Host ""
Write-Host "  # Test pytest-mcp"
Write-Host "  Use MCP pytest server to discover tests" -ForegroundColor Blue
Write-Host ""
Write-Host "  # Test github-mcp (if token set)"
Write-Host "  Use MCP github server to list open PRs" -ForegroundColor Blue
Write-Host ""

#------------------------------------------------------------------------------
# Framework Integration
#------------------------------------------------------------------------------

Write-Host "MCP servers are now configured for TDD-OOP Swarm Framework." -ForegroundColor Green
Write-Host ""
Write-Host "The framework will automatically use MCP when available."
Write-Host "Manual bash commands remain as fallback."
Write-Host ""
Write-Host "To disable MCP and use manual mode:"
Write-Host '  $env:SWARM_MCP_DISABLED = "true"'
Write-Host ""
