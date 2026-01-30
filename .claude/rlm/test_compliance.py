"""
RLM+REPL Compliance Test Suite

Verifies paper-grounded requirements from RLM-COMPLIANCE-SPEC.md
Run: python test_compliance.py

Output: Pass/Fail for each requirement with evidence
"""

import sys
from pathlib import Path

# Add rlm to path
sys.path.insert(0, str(Path(__file__).parent))

from repl_runtime import create_repl_for_repo, Pointer


class ComplianceTest:
    """Base class for compliance tests"""

    def __init__(self, test_id, description, requirement):
        self.test_id = test_id
        self.description = description
        self.requirement = requirement
        self.passed = None
        self.error = None

    def run(self):
        """Execute test, return True if passed"""
        try:
            self.test_logic()
            self.passed = True
            return True
        except AssertionError as e:
            self.passed = False
            self.error = str(e)
            return False
        except Exception as e:
            self.passed = False
            self.error = f"EXCEPTION: {type(e).__name__}: {str(e)}"
            return False

    def test_logic(self):
        """Override in subclass"""
        raise NotImplementedError

    def report(self):
        """Return formatted test result"""
        status = "[PASS]" if self.passed else "[FAIL]"
        result = f"{status} {self.test_id}: {self.description}\n"
        result += f"    Requirement: {self.requirement}\n"
        if not self.passed and self.error:
            result += f"    Error: {self.error}\n"
        return result


# ==============================================================================
# CATEGORY 1: Core REPL Execution (R1)
# ==============================================================================

class T1_1_StructuredOutput(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T1.1",
            "Structured output with all required fields",
            "R1: REPL Execution Loop"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('42')

        assert result.success == True, f"Expected success=True, got {result.success}"
        assert result.output == 42, f"Expected output=42, got {result.output}"
        assert isinstance(result.stdout, str), f"stdout not str: {type(result.stdout)}"
        assert isinstance(result.stderr, str), f"stderr not str: {type(result.stderr)}"
        assert result.execution_time_ms >= 0, f"Negative execution time: {result.execution_time_ms}"


class T1_2_StdoutCapture(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T1.2",
            "Standard output capture",
            "R1: REPL Execution Loop"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('print("hello world")')

        assert result.success == True, f"Execution failed: {result.output}"
        assert 'hello world' in result.stdout, f"Expected 'hello world' in stdout, got: {result.stdout}"


class T1_3_ErrorCapture(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T1.3",
            "Error capture without crash",
            "R1: REPL Execution Loop"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('undefined_variable')

        assert result.success == False, "Expected failure for undefined variable"
        assert 'NameError' in str(result.output), f"Expected NameError, got: {result.output}"
        assert 'undefined_variable' in str(result.output), f"Error message incomplete: {result.output}"


# ==============================================================================
# CATEGORY 2: Persistent State (R2)
# ==============================================================================

class T2_1_VariablePersistence(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T2.1",
            "Variable persistence across calls",
            "R2: Persistent State"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')

        # Call 1: Set variable
        result1 = repl.execute('x = 100')

        # Call 2: Use variable from call 1
        result2 = repl.execute('x + 50')

        assert result2.success == True, f"Second call failed: {result2.output}"
        assert result2.output == 150, f"Expected 150, got {result2.output} (variable not persisted)"


class T2_2_AccumulationAcrossIterations(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T2.2",
            "State accumulation (paper's 'buffers' example)",
            "R2: Persistent State"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')

        repl.execute('buffer = []')
        repl.execute('buffer.append(1)')
        repl.execute('buffer.append(2)')
        result = repl.execute('len(buffer)')

        assert result.output == 2, f"Expected buffer length 2, got {result.output}"


# ==============================================================================
# CATEGORY 3: Recursive Sub-Calls (R3)
# ==============================================================================

class T3_1_LlmQueryAvailability(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T3.1",
            "llm_query conditional availability",
            "R3: Recursive Sub-Calls"
        )

    def test_logic(self):
        # WITHOUT llm_query_fn
        repl1 = create_repl_for_repo('.', llm_query_fn=None)
        result1 = repl1.execute('"llm_query" in dir()')
        assert result1.output == False, "llm_query should not exist without llm_query_fn"

        # WITH llm_query_fn
        def mock_llm(prompt, data):
            return f"Mock response"

        repl2 = create_repl_for_repo('.', llm_query_fn=mock_llm)
        result2 = repl2.execute('"llm_query" in dir()')
        assert result2.output == True, "llm_query should exist with llm_query_fn provided"


class T3_2_LlmQueryInvocation(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T3.2",
            "llm_query invocation and routing",
            "R3: Recursive Sub-Calls"
        )

    def test_logic(self):
        call_log = []

        def tracking_llm(prompt, data):
            call_log.append({'prompt': prompt, 'data': data})
            return "mock_response"

        repl = create_repl_for_repo('.', llm_query_fn=tracking_llm)
        result = repl.execute('llm_query("test prompt", {"key": "value"})')

        assert len(call_log) == 1, f"Expected 1 call, got {len(call_log)}"
        assert 'test prompt' in call_log[0]['prompt'], f"Prompt not passed correctly: {call_log[0]}"
        assert result.output == "mock_response", f"Expected 'mock_response', got {result.output}"


# ==============================================================================
# CATEGORY 4: Variable Returns (R4)
# ==============================================================================

class T4_1_SingleExpressionReturn(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T4.1",
            "Single expression returns object (not string)",
            "R4: Variable Returns"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('[1, 2, 3, 4, 5]')

        assert result.output == [1, 2, 3, 4, 5], f"Expected list object, got {result.output}"
        assert isinstance(result.output, list), f"Expected list type, got {type(result.output)}"


class T4_2_VariableBasedReturn(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T4.2",
            "Variable-based return (paper's mechanism)",
            "R4: Variable Returns"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        repl.execute('my_data = {"key": "value", "count": 42}')
        result = repl.execute('my_data')

        assert result.output == {"key": "value", "count": 42}, f"Expected dict from variable, got {result.output}"


class T4_3_ExplicitResultReturn(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T4.3",
            "Explicit _result return convention",
            "R4: Variable Returns"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('''
x = 10
y = 20
_result = x * y
''')

        assert result.output == 200, f"Expected 200 from _result, got {result.output}"


# ==============================================================================
# CATEGORY 5: Orchestrator Separation (R5)
# ==============================================================================

class T5_1_NoFinalParsing(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T5.1",
            "No FINAL protocol parsing in runtime",
            "R5: Orchestrator Separation"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('FINAL("This is my answer")')

        # Should fail with NameError (FINAL not defined)
        assert result.success == False, "FINAL should not be defined in runtime"
        assert 'NameError' in str(result.output), f"Expected NameError for FINAL, got {result.output}"


class T5_2_NoOutputProtocolEnforcement(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T5.2",
            "No output format enforcement",
            "R5: Orchestrator Separation"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')

        # Any output format is allowed
        result1 = repl.execute('"arbitrary string"')
        result2 = repl.execute('{"format": "json"}')
        result3 = repl.execute('123')

        assert result1.success == True, "String output should be allowed"
        assert result2.success == True, "Dict output should be allowed"
        assert result3.success == True, "Int output should be allowed"


# ==============================================================================
# CATEGORY 6: Multi-Line Expression Capture (E7, Enhancement)
# ==============================================================================

class T6_1_TrailingExpressionReturn(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T6.1",
            "Multi-line code with trailing expression returns value",
            "E7: Multi-line Expression Capture (Enhancement)"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('''
x = 10
y = 20
x + y
''')

        assert result.success == True, f"Execution failed: {result.output}"
        assert result.output == 30, f"Expected 30 from trailing expression, got {result.output}"


class T6_2_StatementOnlyReturnsNone(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T6.2",
            "Statement-only code returns None",
            "E7: Multi-line Expression Capture (Enhancement)"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('''
a = 100
b = 200
''')

        assert result.success == True, f"Execution failed: {result.output}"
        assert result.output is None, f"Expected None for statement-only code, got {result.output}"


# ==============================================================================
# CATEGORY 7: Pointer System (E6, Enhancement, Not Paper Mechanism)
# ==============================================================================

class T7_1_LargeOutputCreatesPointer(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T7.1",
            "Large output creates pointer (enhancement, not paper mechanism)",
            "E6: Pointer System (Enhancement)"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')
        result = repl.execute('''
large_data = {f"key_{i}": "value" * 100 for i in range(100)}
large_data
''')

        assert isinstance(result.output, Pointer), f"Expected Pointer for large output, got {type(result.output)}"
        assert result.output.size > 2000, f"Pointer size too small: {result.output.size}"


class T7_2_PointerResolution(ComplianceTest):
    def __init__(self):
        super().__init__(
            "T7.2",
            "Pointer resolution retrieves original data",
            "E6: Pointer System (Enhancement)"
        )

    def test_logic(self):
        repl = create_repl_for_repo('.')

        # Create large data
        result1 = repl.execute('''
large_data = {f"key_{i}": i for i in range(200)}
large_data
''')

        pointer = result1.output
        assert isinstance(pointer, Pointer), f"Expected Pointer, got {type(pointer)}"

        # Resolve pointer
        original_data = repl.context.memory.resolve(pointer.id)
        assert len(original_data) == 200, f"Expected 200 items, got {len(original_data)}"


# ==============================================================================
# TEST RUNNER
# ==============================================================================

def run_compliance_suite():
    """Execute all compliance tests and generate report"""

    # Define test suite
    tests = [
        # Category 1: R1 - Core REPL Execution
        T1_1_StructuredOutput(),
        T1_2_StdoutCapture(),
        T1_3_ErrorCapture(),

        # Category 2: R2 - Persistent State
        T2_1_VariablePersistence(),
        T2_2_AccumulationAcrossIterations(),

        # Category 3: R3 - Recursive Sub-Calls
        T3_1_LlmQueryAvailability(),
        T3_2_LlmQueryInvocation(),

        # Category 4: R4 - Variable Returns
        T4_1_SingleExpressionReturn(),
        T4_2_VariableBasedReturn(),
        T4_3_ExplicitResultReturn(),

        # Category 5: R5 - Orchestrator Separation
        T5_1_NoFinalParsing(),
        T5_2_NoOutputProtocolEnforcement(),

        # Category 6: E7 - Multi-line Expression (Enhancement)
        T6_1_TrailingExpressionReturn(),
        T6_2_StatementOnlyReturnsNone(),

        # Category 7: E6 - Pointer System (Enhancement)
        T7_1_LargeOutputCreatesPointer(),
        T7_2_PointerResolution(),
    ]

    # Run tests
    print("=" * 80)
    print("RLM+REPL COMPLIANCE TEST SUITE")
    print("=" * 80)
    print()

    results = {
        'total': len(tests),
        'passed': 0,
        'failed': 0,
        'errors': 0
    }

    failed_tests = []

    for test in tests:
        passed = test.run()
        print(test.report())

        if passed:
            results['passed'] += 1
        else:
            results['failed'] += 1
            failed_tests.append(test)
            if 'EXCEPTION' in (test.error or ''):
                results['errors'] += 1

    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total tests:  {results['total']}")
    print(f"Passed:       {results['passed']} ({results['passed']/results['total']*100:.1f}%)")
    print(f"Failed:       {results['failed']} ({results['failed']/results['total']*100:.1f}%)")
    if results['errors'] > 0:
        print(f"Errors:       {results['errors']}")
    print()

    # Requirement compliance
    print("=" * 80)
    print("REQUIREMENT COMPLIANCE")
    print("=" * 80)

    # Group by requirement
    req_results = {}
    for test in tests:
        req = test.requirement
        if req not in req_results:
            req_results[req] = {'passed': 0, 'total': 0}
        req_results[req]['total'] += 1
        if test.passed:
            req_results[req]['passed'] += 1

    for req, counts in req_results.items():
        status = "✓ COMPLIANT" if counts['passed'] == counts['total'] else "✗ NON-COMPLIANT"
        print(f"{status:15} {req}: {counts['passed']}/{counts['total']} tests passed")

    print()

    # Failed test details
    if failed_tests:
        print("=" * 80)
        print("FAILED TEST DETAILS")
        print("=" * 80)
        for test in failed_tests:
            print(f"{test.test_id}: {test.description}")
            print(f"  Error: {test.error}")
            print()

    # Overall verdict
    print("=" * 80)
    print("OVERALL VERDICT")
    print("=" * 80)

    if results['failed'] == 0:
        print("✓ FULLY COMPLIANT - All paper requirements verified")
    elif all(test.requirement.startswith('E') for test in failed_tests):
        print("✓ PAPER-COMPLIANT - Core requirements met, some enhancements failed")
    else:
        print("✗ NON-COMPLIANT - Core requirement failures detected")

    print()

    # Return exit code
    return 0 if results['failed'] == 0 else 1


if __name__ == "__main__":
    exit_code = run_compliance_suite()
    sys.exit(exit_code)
