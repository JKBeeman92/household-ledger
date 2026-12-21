"""Dependency and container hygiene: workflows pin actions to SHAs, PR jobs are read-only, compose hardens the app container."""
from __future__ import annotations
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.yml"))
SHA_USE = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def steps(doc):
    for job in doc["jobs"].values():
        yield from job.get("steps", [])


def test_every_action_is_pinned_to_a_sha_with_a_version_comment():
    assert WORKFLOWS
    for wf in WORKFLOWS:
        text = wf.read_text()
        for st in steps(yaml.safe_load(text)):
            use = st.get("uses")
            if use and not use.startswith("./"):
                assert SHA_USE.match(use), f"{wf.name}: {use} is not pinned to a full commit SHA"
        for line in text.splitlines():
            if re.search(r"uses: .+@[0-9a-f]{40}", line):
                assert re.search(r"# v\d+(\.\d+)*\s*$", line), f"{wf.name}: no version comment on: {line.strip()}"


def test_workflow_permissions_are_scoped_per_job():
    doc = yaml.safe_load((ROOT / ".github/workflows/build.yml").read_text())
    assert doc["permissions"] == {"contents": "read"}
    jobs = doc["jobs"]
    for name in ("test", "image-check"):
        assert jobs[name]["permissions"] == {"contents": "read"}
    assert jobs["release"]["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert jobs["image"]["permissions"] == {"contents": "read", "packages": "write"}
    # pull requests only; an edit to the title or description reruns the tests (#166) but changes no file, so no image is built for it
    assert jobs["image-check"]["if"] == "github.event_name == 'pull_request' && github.event.action != 'edited'"
    assert "pull_request" not in jobs["image"]["if"]


def test_pr_check_scans_the_loaded_image_with_trivy():
    jobs = yaml.safe_load((ROOT / ".github/workflows/build.yml").read_text())["jobs"]
    st = jobs["image-check"]["steps"]
    build = next(s for s in st if s.get("uses", "").startswith("docker/build-push-action@"))
    assert build["with"]["load"] is True and build["with"]["push"] is False
    trivy = next(s for s in st if s.get("uses", "").startswith("aquasecurity/trivy-action@"))
    assert trivy["with"]["image-ref"] == build["with"]["tags"] and trivy["with"]["exit-code"] == "1"
    assert st.index(trivy) > st.index(build)
    # the image itself is checked for pip, between the build and the scan (#218)
    nopip = next(s for s in st if "find_spec('pip')" in s.get("run", ""))
    assert build["with"]["tags"] in nopip["run"] and st.index(build) < st.index(nopip) < st.index(trivy)


def test_the_debian_security_layer_is_not_served_stale_from_the_build_cache():
    # the gha layer cache kept `apt-get -y upgrade` from an old build while the line was unchanged, so the PR scan failed on
    # Debian fixes that had already shipped: the build date is a build arg the upgrade layer reads, so it reruns at least daily
    df = (ROOT / "Dockerfile").read_text()
    upgrade = next(l for l in df.splitlines() if "apt-get -y upgrade" in l)
    assert "${APT_REFRESH}" in upgrade
    assert df.index("ARG APT_REFRESH") < df.index(upgrade)
    jobs = yaml.safe_load((ROOT / ".github/workflows/build.yml").read_text())["jobs"]
    for name in ("image", "image-check"):
        st = jobs[name]["steps"]
        day = next(s for s in st if s.get("id") == "day")
        build = next(s for s in st if s.get("uses", "").startswith("docker/build-push-action@"))
        assert "APT_REFRESH=${{ steps.day.outputs.day }}" in build["with"]["build-args"]
        assert st.index(day) < st.index(build)


def test_compose_app_container_is_hardened():
    svc = yaml.safe_load((ROOT / "docker-compose.yml").read_text())["services"]["ledger"]
    assert svc["read_only"] is True
    assert svc["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in svc["security_opt"]
    assert any(t.split(":")[0] == "/tmp" for t in svc["tmpfs"])


def test_dockerfile_forwarded_allow_ips_is_env_configurable_with_todays_default():
    df = (ROOT / "Dockerfile").read_text()
    assert "FORWARDED_ALLOW_IPS='*'" in df
    # since #111 the app applies X-Forwarded-* itself (app/main.py), from the same variable, and uvicorn's own handling is off
    assert "--no-proxy-headers" in df
    assert 'os.environ.get("FORWARDED_ALLOW_IPS"' in (ROOT / "app" / "config.py").read_text()
    assert "trusted_hosts=settings.forwarded_allow_ips" in (ROOT / "app" / "main.py").read_text()


def test_the_image_drops_pip_and_its_bundled_copy_after_installing():
    # pip's vendored msgpack/urllib3/setuptools are what the PR image scan flagged (#218); nothing in the image runs pip
    df = (ROOT / "Dockerfile").read_text()
    install = next(l for l in df.split("\nRUN ") if l.startswith("pip install"))
    assert "pip uninstall -y pip" in install and "ensurepip/_bundled" in install


def test_dependabot_titles_make_only_runtime_updates_releasable():
    # release-please cuts a patch release for `fix` and nothing for `chore` or `ci`
    updates = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text())["updates"]
    msg = {u["package-ecosystem"]: u["commit-message"] for u in updates}
    assert msg == {
        "pip": {"prefix": "fix(deps)", "prefix-development": "chore(deps)"},
        "github-actions": {"prefix": "ci(deps)"},
        "docker": {"prefix": "fix(deps)"},
    }


def test_dependabot_does_not_group_minor_bumps_of_zero_x_packages():
    groups = next(u for u in yaml.safe_load((ROOT / ".github/dependabot.yml").read_text())["updates"] if u["package-ecosystem"] == "pip")["groups"]
    # requirements-dev.txt too: ruff (0.x) was missed there and its 0.16 -> 0.17 bump rode in the minor+patch group (#320)
    reqs = "\n".join((ROOT / f).read_text() for f in ("requirements.txt", "requirements-dev.txt"))
    zero = {re.sub(r"\[.*\]", "", p) for p in re.findall(r"^([A-Za-z0-9_.\[\]-]+)==0\.", reqs, re.M)}
    assert zero
    for name, grp in groups.items():
        if "minor" in grp["update-types"]:
            pats = set(grp["patterns"])
            covered = zero - set(grp.get("exclude-patterns", [])) if "*" in pats else zero & pats
            assert not covered, f"group {name} bundles minor bumps of 0.x packages {covered}"
    assert zero <= set(groups["python-0x-patch"]["patterns"])
