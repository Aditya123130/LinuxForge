"""Bash lab scripts (S06, SCR-01...25): syntax, ShellCheck, positive and negative behaviour.

Every script is executed through the same bounded path the ``bash_lab_run`` operation uses
(``BoundedExecutor.run_packaged_script``) inside a pytest temporary directory. Account and cron
scripts are only exercised here for their *refusals* (outside the lab container they must not act);
their positive paths run in the lab container (tests/docker/test_lab_session.py).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from linuxforge.core.errors import SafetyViolation
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.operations.bash_lab import _results, bash_lab_dir, script_path

pytestmark = pytest.mark.integration

SCRIPTS = sorted(p.name for p in bash_lab_dir().glob("*.sh"))
CONTAINER_ONLY = {"user_create.sh", "user_modify.sh", "user_lock.sh", "cron_demo.sh"}
SHELLCHECK = Path(__file__).resolve().parents[2] / ".venv" / "bin" / "shellcheck"


def run(name: str, *args: str, cwd: Path, stdin: bytes | None = None, timeout: float = 30) -> ExecResult:
    return BoundedExecutor().run_packaged_script(
        script_path(name), list(args), bash_lab_dir(), timeout=timeout, cwd=str(cwd), stdin_data=stdin
    )


def kv(res: ExecResult) -> dict[str, str]:
    return _results(res.text())


def test_catalogue_of_scripts_is_complete() -> None:
    assert len(SCRIPTS) == 27
    for name in SCRIPTS:
        p = bash_lab_dir() / name
        assert p.stat().st_mode & 0o111, f"{name} is not executable"
        head = p.read_text().splitlines()
        assert head[0] == "#!/usr/bin/env bash" and "set -euo pipefail" in head


@pytest.mark.parametrize("name", SCRIPTS)
def test_bash_syntax(name: str) -> None:
    res = subprocess.run(["bash", "-n", str(bash_lab_dir() / name)], capture_output=True, text=True, timeout=10)
    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize("name", SCRIPTS)
def test_shellcheck_clean(name: str) -> None:
    exe = str(SHELLCHECK) if SHELLCHECK.exists() else shutil.which("shellcheck")
    if exe is None:
        pytest.skip("shellcheck not installed in .venv")
    res = subprocess.run([exe, str(bash_lab_dir() / name)], capture_output=True, text=True, timeout=30)
    assert res.returncode == 0, res.stdout


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("delete_lines.sh", []),
        ("delete_lines.sh", ["x", "/etc/passwd"]),
        ("delete_lines.sh", ["x", "../escape.txt"]),
        ("even_odd.sh", ["abc"]),
        ("even_odd.sh", []),
        ("logged_in_users.sh", ["extra"]),
        ("health_report.sh", ["extra"]),
        ("job_control.sh", ["extra"]),
        ("file_attributes.sh", []),
        ("process_attributes.sh", ["notapid"]),
        ("awk_count.sh", []),
        ("awk_fibonacci.sh", ["0"]),
        ("awk_fibonacci.sh", ["79"]),
        ("awk_patterns.sh", []),
        ("awk_patterns.sh", ["spiral", "3"]),
        ("awk_patterns.sh", ["triangle", "21"]),
        ("sci_calc.sh", ["frobnicate", "1"]),
        ("sci_calc.sh", ["add", "1;id", "2"]),
        ("cpu_monitor.sh", ["9"]),
        ("cpu_monitor.sh", ["1", "101"]),
        ("mem_monitor.sh", ["x"]),
        ("disk_monitor.sh", ["/", "abc"]),
        ("connectivity_check.sh", ["8.8.8.8", "53"]),
        ("connectivity_check.sh", ["127.0.0.1", "99999"]),
        ("connectivity_check.sh", ["10.0.0.1", "22"]),  # D2-DEF-002: no LAN probing from the host
        ("connectivity_check.sh", ["172.16.0.1", "80"]),
        ("service_health.sh", ["bad unit;"]),
        ("permission_check.sh", []),
        ("integrity_check.sh", ["explode", "m"]),
        ("backup.sh", ["/etc", "out.tar.gz"]),
        ("restore.sh", ["missing.tar.gz", "../out"]),
        ("package_report.sh", ["bad;name"]),
        ("cleanup.sh", ["/", "*"]),
        ("cleanup.sh", ["data", "*.log;rm"]),
        ("cleanup.sh", ["data", "*.log", "--force"]),
        ("cron_demo.sh", ["10"]),
        ("user_create.sh", ["root"]),
        ("user_create.sh", ["lfx", "extra"]),
        ("user_modify.sh", ["lfx", "lfg", "/usr/bin/python3"]),
        ("user_lock.sh", ["explode", "lfx"]),
    ],
)
@pytest.mark.regression
def test_invalid_input_is_a_usage_error(tmp_path: Path, name: str, args: list[str]) -> None:
    (tmp_path / "data").mkdir()
    res = run(name, *args, cwd=tmp_path)
    assert res.returncode == 2, (res.returncode, res.text(), res.text("stderr"))
    assert res.text("stderr").strip(), "a usage error must explain itself on stderr"


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("user_create.sh", ["lfprobe"]),
        ("user_modify.sh", ["lfprobe", "lfgroup", "/bin/sh"]),
        ("user_lock.sh", ["status", "lfprobe"]),
        ("cron_demo.sh", ["65"]),
    ],
)
def test_account_and_cron_scripts_refuse_outside_the_lab_container(tmp_path: Path, name: str, args: list[str]) -> None:
    res = run(name, *args, cwd=tmp_path)
    assert res.returncode == 3 and "refused" in res.text("stderr")
    assert res.text() == ""


def test_scr01_logged_in_users(tmp_path: Path) -> None:
    r = kv(run("logged_in_users.sh", cwd=tmp_path))
    assert int(r["sessions"]) >= 0 and int(r["distinct_users"]) <= int(r["sessions"])
    assert r["me_logged_in"] in {"yes", "no"}


def test_scr05_delete_lines_with_word(tmp_path: Path) -> None:
    f = tmp_path / "notes.txt"
    f.write_text("keep one\nremove ERROR here\nkeep two\nERROR again\n")
    r = kv(run("delete_lines.sh", "ERROR", "notes.txt", cwd=tmp_path))
    assert r["removed"] == "2" and r["remaining"] == "2"
    assert f.read_text() == "keep one\nkeep two\n"


def test_scr05_word_is_literal_not_a_regex(tmp_path: Path) -> None:
    f = tmp_path / "n.txt"
    f.write_text("a.c\nabc\n")
    r = kv(run("delete_lines.sh", "a.c", "n.txt", cwd=tmp_path))
    assert r["removed"] == "1" and f.read_text() == "abc\n"
    assert run("delete_lines.sh", "x", "missing.txt", cwd=tmp_path).returncode == 1


def test_scr06_even_odd(tmp_path: Path) -> None:
    res = run("even_odd.sh", "0", "7", "-4", "-3", cwd=tmp_path)
    assert res.text().splitlines()[:4] == ["0 is even", "7 is odd", "-4 is even", "-3 is odd"]
    assert (kv(res)["evens"], kv(res)["odds"]) == ("2", "2")


def test_scr07_file_attributes(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_text("12345")
    (tmp_path / "f.txt").chmod(0o640)
    r = kv(run("file_attributes.sh", "f.txt", cwd=tmp_path))
    assert r["type"] == "regular" and r["size"] == "5" and r["octal"] == "640"
    assert r["symbolic"] == "-rw-r-----" and r["owned_by_me"] == "yes"
    assert (r["can_r"], r["can_w"], r["can_x"]) == ("yes", "yes", "no")
    (tmp_path / "link").symlink_to("f.txt")
    assert kv(run("file_attributes.sh", "link", cwd=tmp_path))["type"] == "symlink"
    assert run("file_attributes.sh", "missing", cwd=tmp_path).returncode == 1


def test_scr08_process_attributes_of_itself(tmp_path: Path) -> None:
    r = kv(run("process_attributes.sh", cwd=tmp_path))
    assert r["child_ppid"] == r["shell_pid"] and r["child_of_shell"] == "yes"
    assert r["child_comm"] == "sleep" and r["child_terminated"] == "yes"


def test_scr09_awk_count(tmp_path: Path) -> None:
    (tmp_path / "t.txt").write_text("one two\nthree\n\nfour five six\n")
    r = kv(run("awk_count.sh", "t.txt", cwd=tmp_path))
    assert (r["lines"], r["words"], r["chars"]) == ("4", "6", "29")
    assert kv(run("awk_count.sh", "-", cwd=tmp_path, stdin=b"a b\n"))["words"] == "2"


@pytest.mark.parametrize(("n", "last"), [("1", "0"), ("10", "34"), ("78", "5527939700884757")])
def test_scr10_awk_fibonacci(tmp_path: Path, n: str, last: str) -> None:
    r = kv(run("awk_fibonacci.sh", n, cwd=tmp_path))
    assert r["count"] == n and r["last"] == last


@pytest.mark.parametrize(
    ("kind", "lines", "key", "total"),
    [
        ("triangle", ["*", "**", "***"], "stars", "6"),
        ("pyramid", ["  *", " ***", "*****"], "stars", "9"),
        ("numbers", ["1", "1 2", "1 2 3"], "numbers", "6"),
    ],
)
def test_scr11_awk_patterns(tmp_path: Path, kind: str, lines: list[str], key: str, total: str) -> None:
    res = run("awk_patterns.sh", kind, "3", cwd=tmp_path)
    assert res.text().splitlines()[:3] == lines and kv(res)[key] == total


@pytest.mark.parametrize(
    ("args", "result"),
    [
        (["add", "2", "3"], "5.000000"),
        (["div", "1", "3"], "0.333333"),
        (["sqrt", "2"], "1.414214"),
        (["sin", "30"], "0.500000"),
        (["pow", "2", "-1"], "0.500000"),
        (["fact", "20"], "2432902008176640000"),
        (["mod", "17", "5"], "2"),
    ],
)
def test_scr12_scientific_calculator(tmp_path: Path, args: list[str], result: str) -> None:
    assert kv(run("sci_calc.sh", *args, cwd=tmp_path))["result"] == result


def test_scr12_division_by_zero_is_an_error(tmp_path: Path) -> None:
    res = run("sci_calc.sh", "div", "1", "0", cwd=tmp_path)
    assert res.returncode == 1 and "result" not in kv(res)


def test_scr13_to_15_monitors(tmp_path: Path) -> None:
    cpu = kv(run("cpu_monitor.sh", "1", "100", cwd=tmp_path, timeout=20))
    assert 0 <= int(cpu["cpu_busy_percent"]) <= 100 and cpu["status"] == "ok"
    mem = kv(run("mem_monitor.sh", cwd=tmp_path))
    assert int(mem["mem_total_kb"]) > int(mem["mem_available_kb"]) > 0
    disk = kv(run("disk_monitor.sh", ".", "100", cwd=tmp_path))
    assert 0 <= int(disk["filesystem_use_percent"]) <= 100 and disk["status"] == "ok"
    assert kv(run("disk_monitor.sh", ".", "1", cwd=tmp_path))["status"] == "warn"
    assert run("disk_monitor.sh", "missing-dir", cwd=tmp_path).returncode == 1


def test_scr16_connectivity_loopback_only(tmp_path: Path) -> None:
    res = run("connectivity_check.sh", "127.0.0.1", "1", "1", cwd=tmp_path)
    assert res.returncode == 1 and kv(res)["reachable"] == "no"


def test_scr17_service_health_reports_missing_unit(tmp_path: Path) -> None:
    if shutil.which("systemctl") is None:
        pytest.skip("systemctl not available")
    res = run("service_health.sh", "linuxforge-no-such-unit", cwd=tmp_path)
    assert res.returncode == 1 and kv(res)["healthy"] == "no"


def test_scr18_permission_check_flags_world_writable(tmp_path: Path) -> None:
    (tmp_path / "a").write_text("a")
    (tmp_path / "b").write_text("b")
    (tmp_path / "a").chmod(0o644)
    assert run("permission_check.sh", "a", cwd=tmp_path).returncode == 0
    (tmp_path / "b").chmod(0o666)
    res = run("permission_check.sh", "a", "b", cwd=tmp_path)
    assert res.returncode == 1 and kv(res)["world_writable"] == "1" and "b 666" in res.text()


def test_scr19_integrity_detects_modification(tmp_path: Path) -> None:
    (tmp_path / "a").write_text("a")
    (tmp_path / "b").write_text("b")
    assert run("integrity_check.sh", "create", "m.sha256", "a", "b", cwd=tmp_path).returncode == 0
    assert kv(run("integrity_check.sh", "verify", "m.sha256", cwd=tmp_path))["status"] == "intact"
    (tmp_path / "b").write_text("tampered")
    res = run("integrity_check.sh", "verify", "m.sha256", cwd=tmp_path)
    assert res.returncode == 1 and kv(res)["status"] == "modified" and kv(res)["failed"] == "1"


def test_scr20_21_backup_restore_roundtrip_and_tamper(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "x.txt").write_text("payload")
    r = kv(run("backup.sh", "data", "bk.tar.gz", cwd=tmp_path))
    assert r["members"] == "2" and len(r["sha256"]) == 64
    assert kv(run("restore.sh", "bk.tar.gz", "out", cwd=tmp_path))["verified"] == "yes"
    assert (tmp_path / "out" / "data" / "x.txt").read_text() == "payload"
    with (tmp_path / "bk.tar.gz").open("ab") as fh:
        fh.write(b"x")
    res = run("restore.sh", "bk.tar.gz", "out2", cwd=tmp_path)
    assert res.returncode == 1 and not (tmp_path / "out2").exists()


def test_scr22_health_report(tmp_path: Path) -> None:
    r = kv(run("health_report.sh", cwd=tmp_path, timeout=20))
    assert r["kernel"] and int(r["cores"]) >= 1 and r["status"] in {"ok", "warn"}


def test_scr24_package_report(tmp_path: Path) -> None:
    r = kv(run("package_report.sh", "bash", "lfnosuchpkg", cwd=tmp_path))
    assert int(r["installed"]) > 0 and r["version_bash"] != "missing" and r["version_lfnosuchpkg"] == "missing"


def test_scr25_cleanup_is_dry_run_by_default(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    for n in ("a.log", "b.log", "keep.txt"):
        (tmp_path / "data" / n).write_text(n)
    r = kv(run("cleanup.sh", "data", "*.log", cwd=tmp_path))
    assert (r["matched"], r["deleted"], r["mode"]) == ("2", "0", "dry-run")
    assert len(list((tmp_path / "data").iterdir())) == 3
    r = kv(run("cleanup.sh", "data", "*.log", "--apply", cwd=tmp_path))
    assert r["deleted"] == "2" and sorted(p.name for p in (tmp_path / "data").iterdir()) == ["keep.txt"]


def test_bash_constructs(tmp_path: Path) -> None:
    r = kv(run("bash_constructs.sh", "Ada", "6", cwd=tmp_path))
    assert r["name_upper"] == "ADA" and r["evens"] == "2 4 6" and r["sum"] == "21"
    assert r["grep_status"] == "1" and r["argc"] == "2"


def test_job_control(tmp_path: Path) -> None:
    r = kv(run("job_control.sh", cwd=tmp_path, timeout=30))
    assert r["job1_state_after_stop"] == "T" and r["jobs_stopped"] == "1"
    assert r["job2_finished"] == "yes" and r["jobs_left"] == "0"


def test_scripts_cannot_be_named_outside_the_package(tmp_path: Path) -> None:
    for bad in ("../../Makefile", "nosuch.sh"):
        with pytest.raises(SafetyViolation):
            script_path(bad)
    foreign = tmp_path / "evil.sh"
    foreign.write_text("echo pwned\n")
    with pytest.raises(SafetyViolation):
        BoundedExecutor().run_packaged_script(foreign, [], bash_lab_dir(), timeout=5)
    link = tmp_path / "link.sh"
    link.symlink_to(bash_lab_dir() / "even_odd.sh")
    with pytest.raises(SafetyViolation):
        BoundedExecutor().run_packaged_script(link, ["2"], tmp_path, timeout=5)


def test_scr16_connectivity_reachable_local_listener(tmp_path: Path) -> None:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = str(srv.getsockname()[1])
        res = run("connectivity_check.sh", "127.0.0.1", port, "2", cwd=tmp_path)
    assert res.returncode == 0 and kv(res)["reachable"] == "yes" and kv(res)["target"] == f"127.0.0.1:{port}"


def test_scr17_service_health_reports_an_active_unit(tmp_path: Path) -> None:
    if shutil.which("systemctl") is None:
        pytest.skip("systemctl not available")
    probe = subprocess.run(["systemctl", "is-active", "dbus"], capture_output=True, text=True, timeout=10)
    if probe.stdout.strip() != "active":
        pytest.skip("no active dbus unit to observe on this host")
    r = kv(run("service_health.sh", "dbus", cwd=tmp_path))
    assert (r["active"], r["healthy"]) == ("active", "yes")


# ---------------------------------------------------------------- hardening campaign (2026-12-08): awkward names
@pytest.mark.regression
def test_hrd_017_awk_count_reads_a_file_named_like_an_assignment(tmp_path: Path) -> None:
    (tmp_path / "n=1").write_text("a b\nc\n")
    res = run("awk_count.sh", "n=1", cwd=tmp_path)
    assert res.returncode == 0 and kv(res) == {"lines": "2", "words": "3", "chars": "6"}


@pytest.mark.regression
def test_hrd_018_delete_lines_handles_leading_hyphen_and_spaces(tmp_path: Path) -> None:
    (tmp_path / "-v.txt").write_text("keep\ndrop me\n")
    (tmp_path / "my file.txt").write_text("drop\nkeep\n")
    for name in ("-v.txt", "my file.txt"):
        res = run("delete_lines.sh", "drop", name, cwd=tmp_path)
        assert res.returncode == 0 and kv(res) == {"removed": "1", "remaining": "1"}, res.text("stderr")
        assert (tmp_path / name).read_text() == "keep\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["-v.txt", "my file.txt"]  # no temp file left


@pytest.mark.regression
def test_hrd_019_backup_and_restore_with_hyphen_and_space_names(tmp_path: Path) -> None:
    (tmp_path / "-src dir").mkdir()
    (tmp_path / "-src dir" / "f.txt").write_text("hello\n")
    res = run("backup.sh", "-src dir", "-a b.tar.gz", cwd=tmp_path)
    out = kv(res)
    assert res.returncode == 0 and len(out["sha256"]) == 64, res.text("stderr")
    res = run("restore.sh", "-a b.tar.gz", "-dest", cwd=tmp_path)
    assert res.returncode == 0 and kv(res) == {"verified": "yes", "restored": "2"}, res.text("stderr")
    assert (tmp_path / "-dest" / "-src dir" / "f.txt").read_text() == "hello\n"


@pytest.mark.regression
def test_hrd_020_restore_refuses_a_dotdot_member_hidden_behind_a_space(tmp_path: Path) -> None:
    import hashlib
    import io
    import tarfile

    with tarfile.open(tmp_path / "evil.tar.gz", "w:gz") as tar:
        for name, data in (("ok ../../escaped.txt", b"ESCAPED\n"), ("fine.txt", b"ok\n")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    digest = hashlib.sha256((tmp_path / "evil.tar.gz").read_bytes()).hexdigest()
    (tmp_path / "evil.tar.gz.sha256").write_text(f"{digest}  evil.tar.gz\n")
    res = run("restore.sh", "evil.tar.gz", "out", cwd=tmp_path)
    assert res.returncode == 1 and "unsafe member path" in res.text("stderr")
    assert not (tmp_path / "out").exists()  # refused before anything was extracted
    assert not list(tmp_path.parent.rglob("escaped.txt"))


def test_cleanup_handles_a_directory_named_like_a_find_predicate(tmp_path: Path) -> None:
    (tmp_path / "-newer").mkdir()
    (tmp_path / "-newer" / "a.log").write_text("x")
    res = run("cleanup.sh", "-newer", "*.log", "--apply", cwd=tmp_path)
    assert res.returncode == 0 and kv(res)["deleted"] == "1", res.text("stderr")
    assert not (tmp_path / "-newer" / "a.log").exists()
