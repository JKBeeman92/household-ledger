"""The public interface (#166, docs/INTERFACE.md), recorded in tests/fixtures/interface.json and checked on every run.

Each section of the snapshot maps a name (a dataset, an MCP tool, a webhook event, a command) to the sorted names under it (its fields,
arguments, payload fields, flags). The test fails on any difference:

- **A removal or rename** (a name gone from a section, or from under a name) is a breaking change. It fails unless the pull request's
  title carries a breaking marker: `!:` (`feat!: …`) or `BREAKING CHANGE`. CI passes the title in PR_TITLE; on a pull request it also
  compares against the base branch's snapshot (GITHUB_BASE_REF), so regenerating the snapshot does not hide a removal.
- **An addition** fails until the snapshot is regenerated: `UPDATE_INTERFACE=1 python -m pytest tests/test_interface.py`, then read
  `git diff tests/fixtures/interface.json` and commit it with the change. Regenerating drops a name only with the breaking marker set
  (`PR_TITLE='feat!: …' UPDATE_INTERFACE=1 …`).

Dataset fields come from the sample household's build (what a first-time user loads), plus a small second build of the reconciliation
fixture with one item mapped `verify`, which fills the datasets a clean household leaves empty (`verify`, `reconciliation`); a review
is saved over MCP so `review` has rows too. Fields are the top-level keys of a dataset's rows, the union over all rows."""
from __future__ import annotations
import argparse, ast, asyncio, io, json, os, re, subprocess, zipfile

import pytest

from conftest import GOLDEN, RECON_FAIL, ROOT, SAMPLE

SNAPSHOT = ROOT / "tests" / "fixtures" / "interface.json"
DOC = ROOT / "docs" / "INTERFACE.md"
REGENERATE = "UPDATE_INTERFACE=1 python -m pytest tests/test_interface.py"
SECTIONS = [{"heading": "The month in one line", "text": "A steady month at Bagshot Row."}]


# ------------------------------------------------------------------------------------------------------------- comparing

def breaking_marked(title: str | None = None) -> bool:
    """True when the pull request title says the change is breaking: `type!:` / `type(scope)!:`, or `BREAKING CHANGE` anywhere."""
    t = os.environ.get("PR_TITLE", "") if title is None else title
    return "!:" in t or "BREAKING CHANGE" in t


def diff(old: dict, new: dict) -> tuple[list[str], list[str]]:
    """(removed, added) between two snapshots, each as `section: name` or `section: name: member`."""
    removed, added = [], []
    for sec in sorted(set(old) | set(new)):
        o, n = old.get(sec, {}), new.get(sec, {})
        removed += [f"{sec}: {k}" for k in sorted(set(o) - set(n))]
        added += [f"{sec}: {k}" for k in sorted(set(n) - set(o))]
        for k in sorted(set(o) & set(n)):
            removed += [f"{sec}: {k}: {m}" for m in sorted(set(o[k]) - set(n[k]))]
            added += [f"{sec}: {k}: {m}" for m in sorted(set(n[k]) - set(o[k]))]
    return removed, added


def problems(current: dict, snapshot: dict, base: dict | None = None, title: str | None = None) -> list[str]:
    """What is wrong with `current` against the committed snapshot (and the base branch's, when known). Empty means it passes."""
    removed, added = diff(snapshot, current)
    if base is not None:
        removed = sorted(set(removed) | set(diff(base, current)[0]))
    out = []
    if removed and not breaking_marked(title):
        out.append("Removed or renamed, which is a breaking change (docs/INTERFACE.md): " + "; ".join(removed) + ". Keep them, or "
                   "mark the pull request as breaking: a title with `!:` (`feat!: ...`) or `BREAKING CHANGE` (PR_TITLE locally).")
    if current != snapshot:
        out.append("The interface differs from tests/fixtures/interface.json" + (" (added: " + "; ".join(added) + ")" if added else "") +
                   f". If that is intended, regenerate it with `{REGENERATE}`" + (" and PR_TITLE set to the breaking title" if removed else "") +
                   ", read `git diff tests/fixtures/interface.json` and commit it with the change.")
    return out


def base_snapshot() -> dict | None:
    """The snapshot on the pull request's base branch (CI fetches it), or None outside a pull request."""
    ref = os.environ.get("GITHUB_BASE_REF")
    if not ref:
        return None
    p = subprocess.run(["git", "show", f"origin/{ref}:tests/fixtures/interface.json"], cwd=ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        if "exists on disk, but not in" in p.stderr or "does not exist in" in p.stderr:
            return None   # the base branch predates the snapshot
        raise AssertionError(f"GITHUB_BASE_REF={ref} but origin/{ref} is not fetched (the test job fetches it): {p.stderr.strip()}")
    return json.loads(p.stdout)


def dump(snapshot: dict) -> str:
    return json.dumps(snapshot, indent=1, sort_keys=True) + "\n"


# ------------------------------------------------------------------------------------------------------------- collecting

def _keys(rows) -> list[str]:
    if isinstance(rows, dict):
        return sorted(rows)
    return sorted({k for r in rows or [] if isinstance(r, dict) for k in r})


def rules_keys() -> list[str]:
    def walk(s: dict, path: str) -> list[str]:
        out = []
        for k, sub in (s.get("properties") or {}).items():
            p = f"{path}.{k}" if path else k
            out += [p, *walk(sub, p)]
        if isinstance(s.get("items"), dict):
            out += walk(s["items"], path + "[]")
        return out
    return sorted(walk(json.loads((ROOT / "app" / "schemas" / "rules.schema.json").read_text()), ""))


def cli_surface() -> dict:
    """Every command path of `python -m app.admin` -> its flags, positionals (`<dest>`) and choices (`flag=choice`)."""
    from app import admin
    out = {}

    def walk(p: argparse.ArgumentParser, path: list[str]) -> None:
        members, subs = [], None
        for a in p._actions:
            if isinstance(a, argparse._HelpAction):
                continue
            if isinstance(a, argparse._SubParsersAction):
                subs = a
                continue
            name = "/".join(a.option_strings) if a.option_strings else f"<{a.dest}>"
            members += [name, *(f"{name}={c}" for c in (a.choices or ()))]
        if path:
            out[" ".join(path)] = sorted(members)
        for n, sp in (subs.choices.items() if subs else ()):
            walk(sp, path + [n])
    walk(admin.build_parser(), [])
    return out


def env_vars() -> list[str]:
    return sorted({m.group(1) for line in (ROOT / ".env.example").read_text().splitlines() if (m := re.match(r"#?\s*([A-Z][A-Z0-9_]*)=", line))})


def webhook_events() -> dict[str, list[str]]:
    """Every event the app sends (found at the calls that send one) -> the extra fields that call adds."""
    idx = {"notify": 0, "notify_async": 1, "build_payload": 1}
    found: dict[str, set] = {}
    for path in (ROOT / "app").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", None)
            if fn in idx and len(node.args) > idx[fn] and isinstance(ev := node.args[idx[fn]], ast.Constant) and isinstance(ev.value, str):
                found.setdefault(ev.value, set()).update(k.arg for k in node.keywords if k.arg)
    return {e: sorted(x) for e, x in found.items()}


def mcp_tools() -> dict[str, list[str]]:
    from app import mcp_endpoint
    tools = asyncio.run(mcp_endpoint.build_server().list_tools())
    return {t.name: sorted(t.input_schema.get("properties", {})) for t in tools}


def static_sections() -> dict:
    """The sections that need no database."""
    from app import settings_export
    return {"rules_json": {"rules.json": rules_keys()}, "cli": cli_surface(), "env": {".env.example": env_vars()},
            "mcp_tools": mcp_tools(), "settings_zip_files": {"settings.zip": sorted([*settings_export.FILES, "manifest.json"])}}


def collect(client, reset_db) -> dict:
    from app import db, hooks, mcp_endpoint
    from pipeline import import_exports
    from pipeline.run_pipeline import import_dir
    from test_api_tokens import make_token
    from test_mcp import call

    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    tok = make_token(scope="read+review")
    results = {}
    err, months = call(tok, "list_months")
    assert not err, months
    m = months[0]["month"]
    for name, args in [("list_months", {}), ("save_review", {"m": m, "sections": SECTIONS}), ("review", {"m": m}), ("month_summary", {"m": m}),
                       ("goals", {}), ("review_instructions", {})]:
        err, res = call(tok, name, args)
        assert not err, (name, res)
        results[name] = [] if isinstance(res, str) else _keys(res)
    err, summ = call(tok, "month_summary", {"m": m})
    err, res = call(tok, "category_trend", {"category": summ["categories"][0]["category"], "months": 3})
    assert not err, res
    results["category_trend"] = _keys(res)

    first = client.get("/api/datasets").json()
    with db.pool.connection() as conn:
        extra = {"sections": 1, "mode": "month", "steps": {}, "months": [m], "note": "x"}
        events = {}
        for ev, kw in webhook_events().items():
            p = hooks.build_payload(conn, ev, None, **{k: extra.get(k, "x") for k in kw})
            events[ev] = sorted([*p, *(f"{k}.{s}" for k, v in p.items() if k not in kw and isinstance(v, dict) for s in v)])
    health = client.get("/healthz")
    assert health.status_code == 200
    metrics = sorted({ln.split()[2] for ln in client.get("/metrics").text.splitlines() if ln.startswith("# TYPE ")})
    ledger_cols = client.get("/export/ledger.csv").text.splitlines()[0].split(",")
    zip_files = sorted(zipfile.ZipFile(io.BytesIO(client.get("/export/settings.zip").content)).namelist())
    zip_datasets = sorted(zipfile.ZipFile(io.BytesIO(client.get("/export/datasets.zip").content)).namelist())
    assert zip_datasets == sorted(f"{n}.json" for n in first), "datasets.zip and /api/datasets name different datasets"

    reset_db(GOLDEN)   # the second build: reconciliation problems and a `verify` item
    with db.pool.connection() as conn:
        conn.execute("UPDATE item_mapping SET flow='verify' WHERE item='Electric'")
        conn.commit()
        import_dir(conn, RECON_FAIL / "exports")
    second = client.get("/api/datasets").json()

    datasets = {n: sorted(set(_keys(first.get(n))) | set(_keys(second.get(n)))) for n in sorted(set(first) | set(second))}
    empty = [n for n, f in datasets.items() if not f]
    assert not empty, f"no rows in either build, so no fields to record: {empty}"
    public = {n: sorted({k for r in (first.get(n) or []) + (second.get(n) or []) for k in mcp_endpoint.PUBLIC.get(n, lambda r: r)(r)})
              for n in mcp_endpoint.DATASETS}
    snap = static_sections()
    assert sorted(zip_files) == snap["settings_zip_files"]["settings.zip"]
    return {**snap, "datasets": datasets, "mcp_datasets": public, "mcp_results": results, "webhooks": events,
            "metrics": {"/metrics": metrics}, "ledger_csv": {"ledger.csv": ledger_cols}, "http": {"/healthz": _keys(health.json())}}


# ------------------------------------------------------------------------------------------------------------- the tests

def test_interface_matches_snapshot(client, reset_db):
    current = collect(client, reset_db)
    snapshot = json.loads(SNAPSHOT.read_text()) if SNAPSHOT.exists() else {}
    if os.environ.get("UPDATE_INTERFACE") == "1":
        removed, _ = diff(snapshot, current)
        assert not removed or breaking_marked(), ("Not regenerated: these would be removed, a breaking change: " + "; ".join(removed) +
                                                  ". Set PR_TITLE to the pull request's breaking title (`feat!: ...`) to record it.")
        SNAPSHOT.write_text(dump(current))
        pytest.skip("UPDATE_INTERFACE=1: snapshot rewritten, review `git diff tests/fixtures/interface.json` and run again without it")
    found = problems(current, snapshot, base_snapshot())
    assert not found, "\n".join(found)


def test_the_snapshot_is_written_as_the_test_writes_it():
    """Sorted, one name per line: a hand edit that reorders or reformats it shows up here, and a diff stays readable."""
    snap = json.loads(SNAPSHOT.read_text())
    assert SNAPSHOT.read_text() == dump(snap)
    assert all(v == sorted(v) or sec == "ledger_csv" for sec, d in snap.items() for v in d.values())


def test_the_sections_without_a_database_match_the_snapshot():
    """Runs without DATABASE_URL too: the commands, MCP tools, rules keys, env vars and settings.zip files."""
    snap = json.loads(SNAPSHOT.read_text())
    cur = static_sections()
    found = problems(cur, {k: snap[k] for k in cur}, None, title="")
    assert not found, "\n".join(found)


def test_a_removed_dataset_field_fails_without_the_breaking_marker_and_passes_with_it(monkeypatch):
    snap = json.loads(SNAPSHOT.read_text())
    field = snap["datasets"]["monthly"][0]
    shrunk = json.loads(json.dumps(snap))
    shrunk["datasets"]["monthly"].remove(field)

    # the code drops the field and the snapshot is left as it was
    monkeypatch.setenv("PR_TITLE", "feat: tidy the monthly dataset")
    (found,) = [p for p in problems(shrunk, snap) if p.startswith("Removed")]
    assert f"datasets: monthly: {field}" in found
    monkeypatch.setenv("PR_TITLE", "feat!: drop a field from the monthly dataset")
    found = problems(shrunk, snap)
    assert len(found) == 1 and found[0].startswith("The interface differs") and "PR_TITLE" in found[0]   # only: regenerate

    # the snapshot is regenerated too: the base branch's snapshot still catches the removal
    monkeypatch.setenv("PR_TITLE", "fix: monthly")
    assert any(f"datasets: monthly: {field}" in p for p in problems(shrunk, shrunk, base=snap))
    for title in ("feat!: drop a field from the monthly dataset", "refactor(datasets)!: monthly", "feat: monthly\n\nBREAKING CHANGE: a field is gone"):
        monkeypatch.setenv("PR_TITLE", title)
        assert problems(shrunk, shrunk, base=snap) == [], title
    monkeypatch.delenv("PR_TITLE")
    assert problems(shrunk, shrunk, base=snap)


def test_an_addition_fails_until_the_snapshot_is_regenerated(monkeypatch):
    monkeypatch.delenv("PR_TITLE", raising=False)
    snap = json.loads(SNAPSHOT.read_text())
    grown = json.loads(json.dumps(snap))
    grown["datasets"]["monthly"] = sorted([*grown["datasets"]["monthly"], "a_new_field"])
    (found,) = problems(grown, snap)
    assert "datasets: monthly: a_new_field" in found and REGENERATE in found
    assert problems(grown, grown, base=snap) == []   # additive is minor: no marker needed once recorded


def test_the_doc_names_everything_the_snapshot_records():
    """docs/INTERFACE.md lists the interface exhaustively: every dataset, MCP tool, webhook event, command, setting, file and metric
    the snapshot holds, and the HTTP endpoint it records (`/healthz`), is named in it (fields and flags are in the snapshot, which the doc points to)."""
    snap, doc = json.loads(SNAPSHOT.read_text()), DOC.read_text()
    names = [*snap["datasets"], *snap["mcp_tools"], *snap["webhooks"], *(c.split()[0] for c in snap["cli"]), *snap["env"][".env.example"],
             *snap["settings_zip_files"]["settings.zip"], *snap["metrics"]["/metrics"], *snap["http"]]
    missing = sorted({n for n in names if f"`{n}`" not in doc})
    assert not missing, f"docs/INTERFACE.md does not name: {missing}"


def test_the_doc_names_the_volume_layout_docker_compose_mounts():
    """The Configuration row's directories under LEDGER_DATA, and where each mounts, are the ones docker-compose.yml uses."""
    mounts = dict(re.findall(r"\$\{LEDGER_DATA[^}]*\}/(\w+):(/[^\s:]+)", (ROOT / "docker-compose.yml").read_text()))
    row = next(line for line in DOC.read_text().splitlines() if line.startswith("| Configuration |"))
    listed = re.search(r"under `LEDGER_DATA` \(([^)]*)\)", row).group(1)
    assert sorted(re.findall(r"`(\w+)/`", listed)) == sorted(mounts)
    for d, path in mounts.items():
        assert f"`{d}/` at `{path}`" in row, f"docs/INTERFACE.md does not say {d}/ mounts at {path}"


def test_ci_reruns_the_check_when_the_title_is_edited():
    """The breaking marker is read from the title, so a retitled pull request must rerun the test (#166); the image is not rebuilt."""
    import yaml
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "build.yml").read_text())
    on = wf.get("on", wf.get(True))   # YAML 1.1 reads a bare `on` key as True
    assert "edited" in on["pull_request"]["types"]
    steps = wf["jobs"]["test"]["steps"]
    assert any(s.get("run") == "python -m pytest -q" and "PR_TITLE" in s.get("env", {}) for s in steps)
    assert "edited" in wf["jobs"]["image-check"]["if"]


def test_every_token_scope_is_named_with_what_it_reads():
    """#300 (eng-backend-1): the scopes are part of the interface; INTERFACE.md names each and says a read token reads account names."""
    from app import auth
    doc = (ROOT / "docs" / "INTERFACE.md").read_text()
    line = re.search(r"\*\*API token scopes\*\*: (.*)", doc).group(1)
    assert re.findall(r"`([a-z+]+)`", line.split(" (")[0]) == list(auth.SCOPES)
    assert "account names included" in doc and "only the datasets `get_dataset` serves" in doc
