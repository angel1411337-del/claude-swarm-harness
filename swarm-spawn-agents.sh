#!/bin/bash
# swarm-spawn-agents.sh
# Opens terminal tabs/windows, each with Claude Code in a worktree
#
# Usage:
#   ./swarm-spawn-agents.sh                          # Auto-detect from tasks.md
#   ./swarm-spawn-agents.sh /path/to/project         # Specify project
#   ./swarm-spawn-agents.sh . models api frontend    # Specify units manually
#
# Prerequisites:
#   - Claude Code CLI installed
#   - Git worktrees already created via /swarm-spawn
#   - One of: iTerm2 (Mac), gnome-terminal, or tmux

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo ""
echo -e "${CYAN}========================================${NC}"
echo -e "${CYAN}  TDD-OOP Swarm Agent Spawner${NC}"
echo -e "${CYAN}========================================${NC}"
echo ""

# Parse arguments
PROJECT_PATH="${1:-.}"
shift 2>/dev/null || true
UNITS=("$@")

# Resolve project path
PROJECT_PATH=$(cd "$PROJECT_PATH" && pwd)
PROJECT_NAME=$(basename "$PROJECT_PATH")
PARENT_PATH=$(dirname "$PROJECT_PATH")

echo -e "${GREEN}Project: $PROJECT_NAME${NC}"
echo -e "${GREEN}Path: $PROJECT_PATH${NC}"
echo ""

# If no units specified, read from tasks.md
if [ ${#UNITS[@]} -eq 0 ]; then
    TASKS_FILE="$PROJECT_PATH/.claude/docs/tasks.md"
    
    if [ -f "$TASKS_FILE" ]; then
        echo -e "${YELLOW}Reading units from tasks.md...${NC}"
        
        # Extract unit names from tasks.md
        UNITS=($(grep -E "^### Unit [0-9]+: " "$TASKS_FILE" | \
                 sed 's/^### Unit [0-9]*: //' | \
                 tr '[:upper:]' '[:lower:]' | \
                 tr ' ' '-' | \
                 tr -cd '[:alnum:]-\n'))
        
        if [ ${#UNITS[@]} -gt 0 ]; then
            echo -e "${GREEN}Found ${#UNITS[@]} units: ${UNITS[*]}${NC}"
        else
            echo -e "${YELLOW}No units found in tasks.md${NC}"
            echo "Define units with /swarm-architect first"
            exit 1
        fi
    else
        echo -e "${RED}tasks.md not found at: $TASKS_FILE${NC}"
        echo ""
        echo -e "${YELLOW}Either:${NC}"
        echo "  1. Run /swarm-architect first to create tasks.md"
        echo "  2. Specify units manually: ./swarm-spawn-agents.sh . models api frontend"
        exit 1
    fi
fi

echo ""

# Detect terminal emulator
spawn_terminal() {
    local title="$1"
    local dir="$2"
    local cmd="$3"
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v osascript &> /dev/null && [ -d "/Applications/iTerm.app" ]; then
            # iTerm2
            osascript -e "
                tell application \"iTerm\"
                    tell current window
                        create tab with default profile
                        tell current session
                            write text \"cd '$dir' && $cmd\"
                        end tell
                    end tell
                end tell
            "
        elif command -v osascript &> /dev/null; then
            # Default Terminal.app
            osascript -e "
                tell application \"Terminal\"
                    do script \"cd '$dir' && $cmd\"
                    activate
                end tell
            "
        fi
    elif command -v gnome-terminal &> /dev/null; then
        # GNOME Terminal
        gnome-terminal --tab --title="$title" -- bash -c "cd '$dir' && $cmd; exec bash"
    elif command -v tmux &> /dev/null; then
        # tmux (fallback)
        if [ -z "$TMUX" ]; then
            echo -e "${YELLOW}Starting tmux session...${NC}"
            tmux new-session -d -s swarm -n "$title" "cd '$dir' && $cmd"
            TMUX_STARTED=1
        else
            tmux new-window -n "$title" "cd '$dir' && $cmd"
        fi
    else
        echo -e "${RED}No supported terminal emulator found${NC}"
        echo "Supported: iTerm2 (Mac), Terminal.app (Mac), gnome-terminal, tmux"
        exit 1
    fi
}

# Spawn agents
SPAWNED=0
MISSING=()

for unit in "${UNITS[@]}"; do
    WORKTREE_NAME="$PROJECT_NAME-$unit"
    WORKTREE_PATH="$PARENT_PATH/$WORKTREE_NAME"
    
    if [ -d "$WORKTREE_PATH" ]; then
        echo -e "${GREEN}Spawning agent: $unit${NC}"
        spawn_terminal "Unit: $unit" "$WORKTREE_PATH" "claude"
        ((SPAWNED++))
        sleep 0.5
    else
        MISSING+=("$unit")
        echo -e "${YELLOW}Worktree not found: $WORKTREE_PATH${NC}"
    fi
done

echo ""
echo -e "${CYAN}========================================${NC}"
echo -e "${GREEN}Spawned $SPAWNED agent(s)${NC}"

if [ ${#MISSING[@]} -gt 0 ]; then
    echo ""
    echo -e "${YELLOW}Missing worktrees for: ${MISSING[*]}${NC}"
    echo "Run /swarm-spawn in your project first to create them"
fi

if [ $SPAWNED -gt 0 ]; then
    echo ""
    echo -e "${CYAN}Next step in each terminal:${NC}"
    echo "  /swarm-kickoff <unit-name>"
    echo ""
    echo -e "${YELLOW}Example:${NC}"
    for unit in "${UNITS[@]:0:3}"; do
        echo "  /swarm-kickoff $unit"
    done
    
    if [ -n "$TMUX_STARTED" ]; then
        echo ""
        echo -e "${CYAN}Attach to tmux session:${NC}"
        echo "  tmux attach -t swarm"
    fi
fi

echo -e "${CYAN}========================================${NC}"
echo ""
