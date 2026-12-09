"""A failed replacement interpreter cannot erase reports or become a gate pass."""
from queue import Queue
from types import SimpleNamespace

import pytest

from dev.test_control.store import Owner
from dev.test_hosts.live import LivePool
from test_remote_test_hosts import Node, Reply


@pytest.fixture
def starting_pool(tmp_path):
    row = dict(host='host', budget=2, spec='popen')
    pool = LivePool(SimpleNamespace(_sr_host_profile=dict(
        format_version=2, workers={'gw0': row})))
    pool.owner = Owner(tmp_path / 'apply', {'host': 2}, {'host': 2},
                       home=tmp_path / 'state')
    node = Node('gw0')
    launches, scheduled = [], []
    failure = [None]

    def allocate(spec):
        spec.id = 'gw' + str(len(launches) + 1)

    def setup(spec, callback):
        launches.append(spec.id)
        if failure[0] is not None:
            raise failure[0]
        return Node(spec.id)

    sched = SimpleNamespace(collection=['a', 'b'], pending=[1],
        reclaimed=set(), has_pending=True, node2pending={node: [0]},
        node2collection={node: ['a', 'b']},
        denies_reclaimed=lambda *args: False, check_schedule=lambda: scheduled.append(True))
    pool.ds = SimpleNamespace(sched=sched, _active_nodes={node},
        shuttingdown=False, shouldstop=False, queue=Queue(),
        nodemanager=SimpleNamespace(group=SimpleNamespace(allocate_id=allocate), setup_node=setup))
    try:
        yield pool, node, failure, launches, scheduled
    finally:
        pool.close()


def test_workers_only_launch_for_unassigned_tests(starting_pool):
    pool, worker, _, launches, _ = starting_pool
    sched = pool.ds.sched
    sched.pending.clear()
    sched.node2pending[worker] = [0, 1]
    pool.reconcile()
    assert not launches and pool.ds._active_nodes == {worker}

    # The worker finishes its predecessor and returns one unstarted item.
    pool.ds._active_nodes.remove(worker)
    sched.node2pending.pop(worker)
    sched.pending.append(1)
    pool.reconcile()
    pool.reconcile()  # gw1 is still collecting
    assert launches == ['gw1'] and sched.pending == [1]


@pytest.mark.parametrize('failure_kind', ['handshake', 'eof', 'disk', 'contract'])
@pytest.mark.parametrize('event', ['tick', 'permit'])
def test_replacement_failure_stops_gate_without_replaying_attempts(starting_pool, failure_kind, event):
    pool, node, failure, launches, scheduled = starting_pool
    failure[0] = {'handshake': AssertionError(), 'eof': EOFError(),
        'disk': OSError(28, 'fixture storage exhausted'),
        'contract': ValueError('fixture invalid worker binding')}[failure_kind]
    old_grants = [{'index': 0, 'slot': 0}]
    pool.grants['retired'] = list(old_grants)
    if event == 'tick':
        pool.tick()
    else:
        reply = Reply()
        pool.permit(node, reply, dict(sequence=1, index=0, slot=0))
        assert reply.replies[-1]['allowed'] is False
    assert pool.ds.shouldstop and pool.errors
    assert launches == ['gw1'] and not scheduled
    assert pool.ds._active_nodes == {node}
    assert pool.grants == {'retired': old_grants} and not pool.active
    assert pool.ds.sched.pending == [1]
    assert pool.ds.sched.node2pending == {node: [0]}
    # Even before xdist processes its shutdown, a second reconciliation must
    # not launch another interpreter or silently replay selected work.
    pool.reconcile()
    assert launches == ['gw1'] and pool.ds.shouldstop


def test_successful_replacement_keeps_native_scheduling(starting_pool):
    pool, node, failure, launches, scheduled = starting_pool
    pool.tick()
    assert not pool.errors and not pool.ds.shouldstop
    assert launches == ['gw1'] and scheduled == [True]
    assert {n.gateway.id for n in pool.ds._active_nodes} == {'gw0', 'gw1'}
    assert pool.rows['gw1'] == pool.rows['gw0']


def test_handshake_error_retains_original_cause(starting_pool):
    pool, node, failure, launches, scheduled = starting_pool
    failure[0] = AssertionError()
    with pytest.raises(ValueError) as caught:
        pool.reconcile()
    assert caught.value.__cause__ is failure[0]
    assert pool.ds._active_nodes == {node} and launches == ['gw1']


def test_unrelated_programming_error_is_not_reclassified(starting_pool):
    pool, node, failure, launches, scheduled = starting_pool
    failure[0] = RuntimeError('fixture programming error')
    with pytest.raises(RuntimeError) as caught:
        pool.tick()
    assert caught.value is failure[0]
    assert not pool.errors and not pool.ds.shouldstop
