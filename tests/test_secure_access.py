import json

import pytest

import secure_access as sa

CSV_ROWS = """RowNumber,CustomerId,Surname,CreditScore,Geography,Gender,Age,Tenure,Balance,NumOfProducts,HasCrCard,IsActiveMember,EstimatedSalary,Exited,Complain,Satisfaction Score,Card Type,Point Earned
1,15634602,Hargrave,619,France,Female,42,2,0,1,1,1,101348.88,1,1,2,DIAMOND,464
2,15647311,Hill,608,Spain,Female,41,1,83807.86,1,0,1,112542.58,0,1,3,DIAMOND,456
3,15619304,Onio,502,France,Female,42,8,159660.8,3,1,0,113931.57,1,1,3,DIAMOND,377
"""


@pytest.fixture()
def csv_path(tmp_path):
    p = tmp_path / "bank.csv"
    p.write_text(CSV_ROWS, encoding="utf-8")
    return str(p)


@pytest.fixture()
def audit(tmp_path):
    return str(tmp_path / "audit.jsonl")


def run(sql, role, csv_path, audit, **kw):
    con = sa.open_role_connection(role, csv_path)
    try:
        return sa.run_query(sql, role, con=con, audit_path=audit, **kw)
    finally:
        con.close()


def test_admin_sees_raw_identifiers(csv_path, audit):
    r = run("SELECT Surname, CustomerId FROM customers ORDER BY CustomerId", "admin", csv_path, audit)
    assert r.status == "ALLOWED"
    assert ("Hargrave", 15634602) in r.rows


def test_analyst_sees_masked_identifiers(csv_path, audit):
    r = run("SELECT CustomerRef, SurnameMasked FROM customers", "analyst", csv_path, audit)
    assert r.status == "ALLOWED"
    assert all(s.endswith("***") and len(s) == 4 for _, s in r.rows)
    assert all(len(ref) == 8 for ref, _ in r.rows)


@pytest.mark.parametrize("sql", ["SELECT Surname FROM customers", "SELECT CustomerId FROM customers"])
def test_analyst_and_viewer_cannot_read_raw_identifiers(sql, csv_path, audit):
    for role in ("analyst", "viewer"):
        assert run(sql, role, csv_path, audit).status == "ERROR"


def test_viewer_has_no_identifier_columns(csv_path, audit):
    r = run("SELECT * FROM customers", "viewer", csv_path, audit)
    assert r.status == "ALLOWED"
    assert not set(sa.IDENTIFIER_COLUMNS) & set(r.columns)
    assert "CreditScore" in r.columns


def test_raw_table_is_gone(csv_path, audit):
    r = run("SELECT * FROM _raw", "admin", csv_path, audit)
    assert r.status == "ERROR"


@pytest.mark.parametrize("sql", [
    "DROP TABLE customers",
    "DELETE FROM customers",
    "SELECT 1; SELECT 2",
    "SELECT * FROM read_csv_auto('/etc/passwd')",
])
def test_dangerous_sql_never_succeeds(sql, csv_path, audit):
    assert run(sql, "admin", csv_path, audit).status in {"BLOCKED", "ERROR"}


def test_unknown_role_is_blocked(csv_path, audit):
    r = sa.run_query("SELECT 1", "hacker", audit_path=audit)
    assert r.status == "BLOCKED"
    with pytest.raises(sa.AccessDenied):
        sa.open_role_connection("hacker", csv_path)


def test_row_cap(csv_path, audit, monkeypatch):
    monkeypatch.setattr(sa, "MAX_ROWS", 2)
    r = run("SELECT * FROM customers", "admin", csv_path, audit)
    assert r.status == "ALLOWED" and len(r.rows) == 2 and r.truncated


def test_timeout_stops_heavy_query(csv_path, audit, monkeypatch):
    monkeypatch.setattr(sa, "TIMEOUT_SECONDS", 0.5)
    r = run("SELECT COUNT(*) FROM range(100000000000) a", "admin", csv_path, audit)
    assert r.status == "TIMEOUT"


def test_every_attempt_is_audited_without_result_data(csv_path, audit):
    run("SELECT COUNT(*) FROM customers", "viewer", csv_path, audit, user="asha", question="how many?")
    run("DROP TABLE customers", "viewer", csv_path, audit, user="asha")
    lines = [json.loads(x) for x in open(audit, encoding="utf-8")]
    assert [x["status"] for x in lines] == ["ALLOWED", "BLOCKED"]
    assert lines[0]["user"] == "asha" and lines[0]["question"] == "how many?"
    assert "Hargrave" not in json.dumps(lines)


def test_only_admin_reads_audit_log(csv_path, audit):
    run("SELECT 1", "viewer", csv_path, audit)
    assert len(sa.read_audit("admin", path=audit)) == 1
    for role in ("viewer", "analyst", "nobody"):
        with pytest.raises(sa.AccessDenied):
            sa.read_audit(role, path=audit)
