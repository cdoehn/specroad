"""Actual native Git commits must be accepted by the manual CI selector."""
from hashlib import sha256
import subprocess

import pytest

import select_bundle_ci
from verification_support.bundle_apply import NativeApply
from verification_support.ci_package_runtime import execution_context


@pytest.mark.parametrize("count", [1, 2, 3])
def test_actual_native_stage_commits_are_selectable_in_manual_ci(tmp_path, monkeypatch, count):
    root = tmp_path / "apply-fixture"
    root.mkdir()
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, check=True,
                              capture_output=True, text=True).stdout.strip()
    git("init", "-b", "dev")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    git("config", "commit.gpgsign", "false")
    (root / "sample.py").write_text("VALUE = 0\n")
    git("add", "sample.py")
    git("commit", "-m", "fixture base")
    release = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", release)
    stages = [{"commit_id": "CI-FIX." + phase} for phase in "WRC"[-count:]]
    history = []
    data = {"bundle_number": "592", "stages": stages, "branch": "dev",
            "apply_repository": str(root)}
    monkeypatch.chdir(root)
    monkeypatch.setattr(select_bundle_ci, "ROOT", root)
    backend = NativeApply(data)
    for index, stage in enumerate(stages):
        head = backend.head()
        raw = ("VALUE = " + str(index + 1) + "\n").encode()
        (root / "sample.py").write_bytes(raw)
        stage.update(message="OFF-PLAN " + stage["commit_id"] + " fixture change",
                     after={"sample.py": sha256(raw).hexdigest()})
        committed = backend.commit(stage, head, {"selection_sha256": "a" * 64})
        git("update-ref", "refs/remotes/origin/dev", committed)
        selection = select_bundle_ci.resolve_selection({
            "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/dev",
            "GITHUB_SHA": committed, "SR_CI_RUNNER": "github-hosted"})
        assert selection["run_full"] and selection["commit_sha"] == committed
        assert selection["bundle_number"] == 592
        assert selection["bundle_final"] is (index == len(stages) - 1)
        assert git("show", "-s", "--format=%P", committed) == head
        assert not git("status", "--porcelain")
        history.append(committed)
    # Manual CI may deliberately select a proved earlier stage of the same history.
    selection = select_bundle_ci.resolve_selection({
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/dev",
        "GITHUB_SHA": history[-1], "SR_COMMIT_SHA": history[0],
        "SR_CI_RUNNER": "github-hosted"})
    assert selection["commit_sha"] == history[0]
    assert selection["bundle_final"] is (count == 1)

    git("switch", "--detach", release)
    main_env = {
        "GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "cdoehn/specroad",
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
        "GITHUB_SHA": release, "GITHUB_RUN_ID": "51", "GITHUB_RUN_ATTEMPT": "1",
        "SR_TEST_SHA": release, "SR_CI_RUNNER": "github-hosted",
    }
    main_selection = select_bundle_ci.resolve_selection(main_env)
    assert main_selection["run_full"] and main_selection["commit_sha"] == release
    context = execution_context(root, main_env)
    assert context["branch"] == "main" and context["test_commit_sha"] == release
    with pytest.raises(subprocess.CalledProcessError):
        select_bundle_ci.resolve_selection({**main_env, "SR_COMMIT_SHA": history[0]})
