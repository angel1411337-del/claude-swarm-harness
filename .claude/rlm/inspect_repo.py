"""
Comprehensive repository inspection script using RLM REPL
"""
import sys
import json
sys.path.insert(0, '.claude/rlm')
from repl_runtime import create_repl_for_repo

def inspect_repository():
    """Execute comprehensive codebase inspection"""
    repl = create_repl_for_repo('.')

    # Analysis code
    code = '''
import re

# ============ 1. REPOSITORY STRUCTURE ============
modules = {}
test_coverage = {}
for path in files.keys():
    # Skip rlm runtime itself
    if '.claude' in path and 'rlm' in path:
        continue

    parts = path.replace('\\\\', '/').split('/')
    if len(parts) >= 2:
        if parts[0] == 'src':
            module = '/'.join(parts[:2]) if len(parts) > 2 else parts[0]
            modules.setdefault(module, {'files': [], 'lines': 0})
            modules[module]['files'].append(path)
            modules[module]['lines'] += files[path].count('\\n') + 1
        elif parts[0] == 'tests':
            module = '/'.join(parts[:2]) if len(parts) > 2 else parts[0]
            test_coverage.setdefault(module, {'files': [], 'lines': 0})
            test_coverage[module]['files'].append(path)
            test_coverage[module]['lines'] += files[path].count('\\n') + 1

# ============ 2. CLASS & INTERFACE ANALYSIS ============
class_index = build_class_index()
interfaces = extract_interfaces()

# Count classes per module
class_distribution = {}
for class_name, class_info in class_index.items():
    # Skip REPL classes
    if '.claude' in class_info['file']:
        continue
    path_parts = class_info['file'].replace('\\\\', '/').split('/')
    if len(path_parts) >= 2 and path_parts[0] == 'src':
        module = '/'.join(path_parts[:2])
        class_distribution.setdefault(module, []).append({
            'name': class_name,
            'file': class_info['file'],
            'line': class_info['line'],
            'methods': len(class_info['methods']),
            'bases': class_info['bases']
        })

# ============ 3. INTERFACE COVERAGE ============
interface_coverage = []
for iface_name, iface_def in interfaces.items():
    impls = find_implementations(iface_name)
    interface_coverage.append({
        'interface': iface_name,
        'file': iface_def['file'],
        'line': iface_def['line'],
        'methods': len(iface_def['methods']),
        'implementations': len(impls),
        'impl_list': [impl['class'] for impl in impls]
    })

# ============ 4. DOCUMENTATION ANALYSIS ============
doc_analysis = {}
for doc_path, content in docs.items():
    doc_analysis[doc_path] = {
        'size': len(content),
        'lines': content.count('\\n') + 1,
        'has_interfaces': bool(re.findall(r'[I][A-Z]\\w+', content)),
        'has_diagrams': 'mermaid' in content.lower() or '```' in content,
        'sections': len(re.findall(r'^#+\\s+', content, re.MULTILINE))
    }

# ============ 5. IMPORT GRAPH ============
import_graph = build_import_graph()
external_deps = set()
internal_imports = {}
for path, imports in import_graph.items():
    if '.claude' in path:
        continue
    for imp in imports:
        if imp.startswith('src.') or imp.startswith('tests.'):
            internal_imports.setdefault(path, []).append(imp)
        else:
            external_deps.add(imp)

# ============ 6. DRIFT DETECTION ============
# Extract documented interfaces
doc_interfaces = set()
for doc_path, content in docs.items():
    matches = re.findall(r'`(I[A-Z]\\w+)`', content)
    doc_interfaces.update(matches)

code_interfaces = set(interfaces.keys())

drift = {
    'documented_not_implemented': sorted(list(doc_interfaces - code_interfaces)),
    'implemented_not_documented': sorted(list(code_interfaces - doc_interfaces)),
    'aligned': sorted(list(doc_interfaces & code_interfaces))
}

# ============ FINAL REPORT ============
{
    'structure': {
        'modules': {k: {'file_count': len(v['files']), 'lines': v['lines']} for k, v in modules.items()},
        'test_modules': {k: {'file_count': len(v['files']), 'lines': v['lines']} for k, v in test_coverage.items()},
    },
    'classes': {
        'total': len([c for c in class_index if '.claude' not in class_index[c]['file']]),
        'distribution': {k: len(v) for k, v in class_distribution.items()},
        'detailed': class_distribution
    },
    'interfaces': {
        'total': len(interfaces),
        'coverage': interface_coverage
    },
    'documentation': doc_analysis,
    'dependencies': {
        'external_count': len(external_deps),
        'external_list': sorted(list(external_deps))[:20],
        'internal_imports_count': sum(len(v) for v in internal_imports.values())
    },
    'drift': drift
}
'''

    result = repl.execute(code)

    if result.success:
        return result.output
    else:
        return {'error': str(result.output)}

if __name__ == "__main__":
    report = inspect_repository()
    print(json.dumps(report, indent=2))
