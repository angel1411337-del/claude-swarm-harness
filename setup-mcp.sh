#!/bin/bash
#
# TDD-OOP Swarm Framework - MCP Server Setup
# Installs and configures the 3 core MCP servers for automated swarm coordination
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║     TDD-OOP Swarm Framework - MCP Server Setup              ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Track installation status
INSTALL_STATUS=()

#------------------------------------------------------------------------------
# Prerequisites Check
#------------------------------------------------------------------------------

echo -e "${YELLOW}[1/5] Checking prerequisites...${NC}"

# Check Node.js
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    echo -e "  ${GREEN}✓${NC} Node.js installed: $NODE_VERSION"
else
    echo -e "  ${RED}✗${NC} Node.js not found"
    echo -e "    Install: https://nodejs.org/ or:"
    echo -e "      macOS:  brew install node"
    echo -e "      Ubuntu: sudo apt install nodejs npm"
    exit 1
fi

# Check npm
if command -v npm &> /dev/null; then
    NPM_VERSION=$(npm --version)
    echo -e "  ${GREEN}✓${NC} npm installed: $NPM_VERSION"
else
    echo -e "  ${RED}✗${NC} npm not found"
    exit 1
fi

# Check Python (for pytest runner)
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "  ${GREEN}✓${NC} Python installed: $PYTHON_VERSION"
else
    echo -e "  ${YELLOW}!${NC} Python3 not found (required for pytest runner)"
fi

# Check uv (for pytest runner)
if command -v uv &> /dev/null; then
    UV_VERSION=$(uv --version 2>/dev/null || echo "installed")
    echo -e "  ${GREEN}✓${NC} uv installed: $UV_VERSION"
else
    echo -e "  ${YELLOW}!${NC} uv not found - installing..."
    pip install uv 2>/dev/null || pip3 install uv 2>/dev/null || {
        echo -e "  ${RED}✗${NC} Failed to install uv. Install manually: pip install uv"
    }
fi

# Check Git
if command -v git &> /dev/null; then
    GIT_VERSION=$(git --version)
    echo -e "  ${GREEN}✓${NC} Git installed: $GIT_VERSION"
else
    echo -e "  ${RED}✗${NC} Git not found (required for git-mcp-server)"
    exit 1
fi

echo ""

#------------------------------------------------------------------------------
# Install Git MCP Server
#------------------------------------------------------------------------------

echo -e "${YELLOW}[2/5] Installing Git MCP Server (@cyanheads/git-mcp-server)...${NC}"
echo -e "      Provides: worktree management, conflict detection, merge coordination"

if npm list -g @cyanheads/git-mcp-server &> /dev/null; then
    echo -e "  ${GREEN}✓${NC} Already installed"
    INSTALL_STATUS+=("git:already_installed")
else
    npm install -g @cyanheads/git-mcp-server 2>&1 | while read line; do
        echo -e "  $line"
    done
    if [ $? -eq 0 ]; then
        echo -e "  ${GREEN}✓${NC} Installed successfully"
        INSTALL_STATUS+=("git:installed")
    else
        echo -e "  ${RED}✗${NC} Installation failed"
        INSTALL_STATUS+=("git:failed")
    fi
fi

echo ""

#------------------------------------------------------------------------------
# Install Pytest MCP Runner
#------------------------------------------------------------------------------

echo -e "${YELLOW}[3/5] Installing Pytest MCP Runner (mcp-pytest-runner)...${NC}"
echo -e "      Provides: test discovery, structured results, contract test enforcement"

# Test if uvx can run mcp-pytest-runner
if uvx mcp-pytest-runner --help &> /dev/null; then
    echo -e "  ${GREEN}✓${NC} Available via uvx"
    INSTALL_STATUS+=("pytest:available")
else
    echo -e "  ${YELLOW}!${NC} Will be auto-installed on first use via uvx"
    INSTALL_STATUS+=("pytest:uvx_managed")
fi

echo ""

#------------------------------------------------------------------------------
# Install GitHub MCP Server (Optional)
#------------------------------------------------------------------------------

echo -e "${YELLOW}[4/5] Installing GitHub MCP Server (@github/mcp-server)...${NC}"
echo -e "      Provides: PR automation, issue tracking, CI/CD integration"

if npm list -g @github/mcp-server &> /dev/null; then
    echo -e "  ${GREEN}✓${NC} Already installed"
    INSTALL_STATUS+=("github:already_installed")
else
    npm install -g @github/mcp-server 2>&1 | while read line; do
        echo -e "  $line"
    done
    if [ $? -eq 0 ]; then
        echo -e "  ${GREEN}✓${NC} Installed successfully"
        INSTALL_STATUS+=("github:installed")
    else
        echo -e "  ${YELLOW}!${NC} Installation failed (optional - PR automation won't work)"
        INSTALL_STATUS+=("github:failed")
    fi
fi

echo ""

#------------------------------------------------------------------------------
# Configure GitHub Token (Optional)
#------------------------------------------------------------------------------

echo -e "${YELLOW}[5/5] Checking GitHub Token configuration...${NC}"

if [ -n "$GITHUB_TOKEN" ]; then
    echo -e "  ${GREEN}✓${NC} GITHUB_TOKEN is set"
else
    echo -e "  ${YELLOW}!${NC} GITHUB_TOKEN not set (required for PR automation)"
    echo ""
    echo -e "  To enable GitHub features, create a token at:"
    echo -e "    https://github.com/settings/tokens"
    echo ""
    echo -e "  Required scopes: ${BLUE}repo${NC}, ${BLUE}workflow${NC}"
    echo ""
    echo -e "  Then add to your shell profile (~/.bashrc, ~/.zshrc):"
    echo -e "    export GITHUB_TOKEN=ghp_your_token_here"
fi

echo ""

#------------------------------------------------------------------------------
# Verify Installation
#------------------------------------------------------------------------------

echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                    Installation Summary                      ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "MCP Server                      Status"
echo -e "────────────────────────────────────────────────────"

# Git MCP
if npm list -g @cyanheads/git-mcp-server &> /dev/null; then
    echo -e "@cyanheads/git-mcp-server       ${GREEN}✓ Ready${NC}"
else
    echo -e "@cyanheads/git-mcp-server       ${RED}✗ Not installed${NC}"
fi

# Pytest MCP
if command -v uvx &> /dev/null; then
    echo -e "mcp-pytest-runner               ${GREEN}✓ Ready (via uvx)${NC}"
else
    echo -e "mcp-pytest-runner               ${RED}✗ uvx not available${NC}"
fi

# GitHub MCP
if npm list -g @github/mcp-server &> /dev/null; then
    if [ -n "$GITHUB_TOKEN" ]; then
        echo -e "@github/mcp-server              ${GREEN}✓ Ready (token set)${NC}"
    else
        echo -e "@github/mcp-server              ${YELLOW}! Ready (no token)${NC}"
    fi
else
    echo -e "@github/mcp-server              ${YELLOW}! Not installed (optional)${NC}"
fi

echo ""
echo -e "────────────────────────────────────────────────────"
echo ""

#------------------------------------------------------------------------------
# Test Commands
#------------------------------------------------------------------------------

echo -e "${YELLOW}Test your installation with Claude Code:${NC}"
echo ""
echo -e "  # Test git-mcp"
echo -e "  ${BLUE}Use MCP git server to check status of current repo${NC}"
echo ""
echo -e "  # Test pytest-mcp"
echo -e "  ${BLUE}Use MCP pytest server to discover tests${NC}"
echo ""
echo -e "  # Test github-mcp (if token set)"
echo -e "  ${BLUE}Use MCP github server to list open PRs${NC}"
echo ""

#------------------------------------------------------------------------------
# Framework Integration
#------------------------------------------------------------------------------

echo -e "${GREEN}MCP servers are now configured for TDD-OOP Swarm Framework.${NC}"
echo ""
echo -e "The framework will automatically use MCP when available."
echo -e "Manual bash commands remain as fallback."
echo ""
echo -e "To disable MCP and use manual mode:"
echo -e "  export SWARM_MCP_DISABLED=true"
echo ""
