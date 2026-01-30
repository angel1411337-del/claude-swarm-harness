# TDD-OOP Swarm Framework v3.1 - Quick Start

## Most Used Commands

### Understand Existing Code (v3.1 RLM)
```
/swarm-inspect                           # Full repo map + diagrams
/swarm-inspect --scope src/module/       # Specific module
/swarm-inspect --impact "change X to Y"  # What breaks if...?
/swarm-inspect --drift                   # Doc vs code alignment
```

### Build New Features
```
/solo-build "description"                # 2-5 components, no swarm
/swarm-architect "description"           # Plan parallel work
/swarm-spawn                             # Create worktrees
/swarm-kickoff unit-name                 # Start unit work
```

### Sync & Ship
```
/swarm-sync                              # Quick status
/swarm-sync --rlm                        # Semantic drift detection
/swarm-integrate                         # Merge all units
/swarm-verify --rlm                      # Full verification + diagrams
```

### Quality
```
/review-oop                              # OOP compliance check
/tdd-design ClassName                    # Design single class via TDD
/enable-guards devops dataops            # Enable domain guards
```

## Workflow Cheat Sheet

**Brownfield (existing code):**
```
/swarm-inspect -> /swarm-architect -> /swarm-spawn -> work -> /swarm-sync --rlm -> /swarm-verify --rlm
```

**Greenfield (new project):**
```
/swarm-init -> /swarm-architect -> /swarm-spawn -> work -> /swarm-sync -> /swarm-verify
```

**Small project (2-5 components):**
```
/solo-build "description"
```

## Files Reference

- `.claude/agents/` - Specialized AI agents
- `.claude/skills/` - Command definitions
- `.claude/docs/` - Project documentation
- `.claude/analysis/` - RLM inspection outputs
- `.claude/templates/` - Document templates
- `.claude/rlm/` - RLM REPL runtime (v3.1)
