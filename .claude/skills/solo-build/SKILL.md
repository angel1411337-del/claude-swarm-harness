---
name: solo-build
description: Use this skill when the user asks to "build solo", "single agent build", or needs to execute a complete build workflow with a single agent.
version: 1.0.0
---

Architect and build a multi-component system using TDD — without swarm overhead.

**Use when:** You want structured design + TDD discipline, but don't need parallel execution.

## Arguments
$ARGUMENTS = description of what to build

## Comparison

| Aspect | `/tdd-design` | `/solo-build` | `/swarm-*` |
|--------|---------------|---------------|------------|
| Upfront design | ❌ | ✅ | ✅ |
| Multiple components | ❌ | ✅ | ✅ |
| TDD per component | ✅ | ✅ | ✅ |
| OOP review | ❌ | ✅ | ✅ |
| Parallel execution | ❌ | ❌ | ✅ |
| Worktrees | ❌ | ❌ | ✅ |
| Contract tests | ❌ | ❌ | ✅ |
| Setup time | 1 min | 5 min | 30 min |

---

## Process

### Phase 1: Architecture (5-10 minutes)

**1.1 Understand Requirements**

Ask clarifying questions if needed:
- What are the inputs/outputs?
- Any external dependencies (APIs, databases)?
- Performance constraints?
- Target environment?

**1.2 Identify Components**

Break the system into 2-5 components with single responsibilities:

```markdown
## Components

| Component | Responsibility | Dependencies |
|-----------|----------------|--------------|
| SensorSimulator | Generate sensor readings | None |
| AnomalyInjector | Inject anomalies into data | SensorSimulator |
| DataStore | Store and retrieve readings | None |
| Visualizer | Create charts from data | DataStore |
```

**1.3 Define Interfaces**

For each component, define its public interface:

```python
# interfaces.py (or document in architecture.md)

class SensorSimulator(Protocol):
    def generate_reading(self) -> SensorReading:
        """Generate a single sensor reading."""
        ...
    
    def generate_series(self, duration_hours: int) -> List[SensorReading]:
        """Generate readings over time period."""
        ...

class AnomalyInjector(Protocol):
    def inject(self, readings: List[SensorReading], anomaly_rate: float) -> List[SensorReading]:
        """Inject anomalies into readings."""
        ...
```

**1.4 Determine Build Order**

Order components by dependency (build dependencies first):

```
Build Order:
1. SensorReading (value object) - no dependencies
2. SensorSimulator - depends on SensorReading
3. AnomalyInjector - depends on SensorReading
4. DataStore - depends on SensorReading
5. Visualizer - depends on DataStore
6. Main/CLI - wires everything together
```

**1.5 Human Approval**

Present the architecture and get approval before building:

```
## Proposed Architecture

Components: [list]
Build order: [list]
Estimated time: [X minutes]

Proceed? (yes/adjust/stop)
```

---

### Phase 2: Build (TDD Loop per Component)

For each component in build order:

**2.1 Create Test File**

```python
# tests/test_sensor_simulator.py

import pytest
from sensors.simulator import SensorSimulator, SensorReading

class TestSensorSimulator:
    """Tests for SensorSimulator component."""
    
    def test_generate_reading_returns_sensor_reading(self):
        """Basic: returns correct type."""
        simulator = SensorSimulator()
        reading = simulator.generate_reading()
        assert isinstance(reading, SensorReading)
    
    def test_generate_reading_has_valid_temperature(self):
        """Temperature within expected range."""
        simulator = SensorSimulator(temp_range=(60, 80))
        reading = simulator.generate_reading()
        assert 60 <= reading.temperature <= 80
```

**2.2 Run Test (Red)**

```bash
pytest tests/test_sensor_simulator.py -v
# Should FAIL - class doesn't exist yet
```

**2.3 Implement Minimum to Pass (Green)**

```python
# sensors/simulator.py

@dataclass
class SensorReading:
    temperature: float
    rpm: int
    error_code: Optional[str]
    timestamp: datetime

class SensorSimulator:
    def __init__(self, temp_range: tuple[float, float] = (60, 80)):
        self._temp_range = temp_range
    
    def generate_reading(self) -> SensorReading:
        return SensorReading(
            temperature=random.uniform(*self._temp_range),
            rpm=random.randint(1000, 3000),
            error_code=None,
            timestamp=datetime.now()
        )
```

**2.4 Run Test (Green)**

```bash
pytest tests/test_sensor_simulator.py -v
# Should PASS
```

**2.5 Refactor if Needed**

- Extract value objects
- Improve naming
- Add type hints
- Keep tests green

**2.6 Add More Tests**

Continue TDD loop until component is complete:
- Edge cases
- Error handling
- Integration points

**2.7 Move to Next Component**

Repeat 2.1-2.6 for each component in build order.

---

### Phase 3: Integrate & Review

**3.1 Wire Components Together**

Create main entry point that connects all components:

```python
# main.py

def main():
    # Create components
    simulator = SensorSimulator(temp_range=(60, 80))
    injector = AnomalyInjector(anomaly_types=["spike", "dropout"])
    store = DataStore()
    visualizer = Visualizer()
    
    # Generate data
    readings = simulator.generate_series(duration_hours=24)
    readings_with_anomalies = injector.inject(readings, anomaly_rate=0.05)
    
    # Store and visualize
    store.save_all(readings_with_anomalies)
    visualizer.plot(store.get_all())
```

**3.2 Integration Test**

```python
# tests/test_integration.py

class TestIntegration:
    def test_full_pipeline(self):
        """End-to-end test of complete system."""
        simulator = SensorSimulator()
        injector = AnomalyInjector()
        store = DataStore()
        
        readings = simulator.generate_series(duration_hours=1)
        readings = injector.inject(readings, anomaly_rate=0.1)
        store.save_all(readings)
        
        retrieved = store.get_all()
        assert len(retrieved) == len(readings)
```

**3.3 OOP Review**

Run mental checklist (or invoke oop-enforcer agent):

- [ ] Single Responsibility: Each class has one reason to change
- [ ] Dependency Injection: Dependencies passed in, not created internally
- [ ] No primitive obsession: Values wrapped in meaningful types
- [ ] No god classes: Nothing doing too much
- [ ] Testable: All components can be tested in isolation

**3.4 Final Output**

```
## Solo Build Complete

✅ Architecture defined
✅ 5 components built with TDD
✅ 23 tests passing
✅ Integration verified
✅ OOP review passed

Files created:
  src/
    sensors/
      simulator.py
      anomaly.py
      reading.py
    storage/
      store.py
    visualization/
      charts.py
    main.py
  tests/
    test_simulator.py
    test_anomaly.py
    test_store.py
    test_charts.py
    test_integration.py
```

---

## Example Session

```
User: /solo-build "Sensor simulator with anomaly detection and 24-hour visualization"

Claude: ## Architecture Proposal

**Components:**
1. SensorReading (value object) - temperature, RPM, error_code, timestamp
2. SensorSimulator - generates realistic sensor data
3. AnomalyInjector - injects spikes, dropouts, drift
4. Visualizer - matplotlib chart with anomaly highlighting

**Build Order:** 1 → 2 → 3 → 4 → main.py

**Estimated Time:** 15-20 minutes

Proceed?

User: yes

Claude: ## Phase 2: Building Components

### Component 1: SensorReading

Starting with test...
[TDD loop]

### Component 2: SensorSimulator
[TDD loop]

...

## Complete!

✅ 4 components built
✅ 18 tests passing
✅ Ready to run: python main.py
```

---

## When to Use What

| Situation | Command |
|-----------|---------|
| "Fix this bug" | Regular Claude |
| "Write a quick script" | Regular Claude |
| "Build a single class properly" | `/tdd-design` |
| "Build a small system (2-5 components)" | `/solo-build` |
| "Build a large system with team simulation" | `/swarm-*` |
