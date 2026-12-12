"""Opt-in Linux microbenchmark for one gate. Run each size/method in a fresh process."""
import argparse
import gc
import hashlib
import json
import resource
import time
import tracemalloc

from specroad.graph.relations import SourceRelations
from specroad.validation import GateContext, ModelGate
from specroad.validation.dependency_scope import DependencyScope
from specroad.validation.production import _dependencies
from .model_validation import artifact, doc
from .reference_dependency_scope import ReferenceDependencyScope, dense_dependencies, dense_targets


def measure(documents, subjects, method, *, full=False, trace=False):
    records = tuple(SourceRelations(item.content, path=item.path) for item in documents)
    ids = {record.identity.id for record in records}
    seeds = sorted(ids) if full else [min(ids)]
    gate = ModelGate("evidence_currentness", "benchmark-v1", _dependencies, lambda c: c.result())
    context = GateContext._create(records, documents, None, subjects, gate, "dependencies", "0" * 64)
    scope_class = DependencyScope if method == "compact" else ReferenceDependencyScope
    gc.collect()
    if trace:
        tracemalloc.start()
    initial_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    start = time.perf_counter()
    scope = scope_class(ids, seeds)
    if method == "compact":
        observed = gate.dependencies(context)
        targets = context.dependency_targets(observed)
    else:
        observed = dense_dependencies(context)
        targets = dense_targets(context, observed)
    scope.add_dependencies(subjects, targets)
    reached = scope.reached()
    elapsed = time.perf_counter() - start
    peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    allocation_peak = None
    if trace:
        allocation_peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
    assert reached == ids
    return dict(method=method, model_ids=len(ids), subjects=len(subjects), checked=len(reached),
                selection="full" if full else "single", seconds=elapsed,
                baseline_rss_kib=initial_rss, peak_rss_kib=peak_rss,
                additional_hwm_kib=peak_rss - initial_rss, traced_peak_bytes=allocation_peak,
                checked_sha256=hashlib.sha256("\n".join(sorted(reached)).encode()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--method", choices=("dense", "compact"), required=True)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    if args.size < 1:
        parser.error("--size must be positive")
    values = [artifact(number=i) for i in range(args.size)]
    subjects = tuple(value["id"] for value in values[:max(1, args.size * 15 // 16)])
    print(json.dumps(measure(tuple(map(doc, values)), subjects, args.method,
                             full=args.full, trace=args.trace), sort_keys=True))
