from pathlib import Path

from config_scanner.discovery import discover_services
from config_scanner.report import analyze, render
from config_scanner.schema import build_schema

FIXTURES = Path(__file__).parent / "fixtures"


def _scan(root=FIXTURES):
    service_files = discover_services(root)
    result = build_schema(service_files)
    return result, analyze(result)


def test_discovers_all_services():
    result, _ = _scan()
    assert result.services == ["auth", "billing", "inventory", "notifications", "payments"]


def test_flags_missing_redis_url_in_auth():
    _, findings = _scan()
    messages = [f.message for f in findings if f.level == "CRITICAL"]
    assert any("REDIS_URL" in m and "auth" in m for m in messages)


def test_flags_timeout_type_mismatch():
    _, findings = _scan()
    messages = [f.message for f in findings if f.level == "WARNING"]
    assert any("TIMEOUT" in m and "payments" in m and "duration" in m for m in messages)


def test_flags_db_url_as_orphaned():
    _, findings = _scan()
    messages = [f.message for f in findings if f.level == "INFO"]
    assert any("DB_URL" in m and "orphaned" in m for m in messages)


def test_port_is_consistent_across_all_services():
    _, findings = _scan()
    ok = [f for f in findings if f.level == "OK"]
    assert len(ok) == 1
    assert "5 services" in ok[0].message


def test_render_output_matches_expected_shape():
    _, findings = _scan()
    output = render(findings)
    assert "❌ CRITICAL:" in output
    assert "⚠️ WARNING:" in output
    assert "✅ OK :" in output


def test_multi_container_compose_does_not_collapse_drift(tmp_path):
    # One compose file, three containers. REDIS_URL is set on two of them but
    # missing on 'worker'; TIMEOUT is an int on two but a duration string on
    # 'worker'. Before the fix, all three containers were flattened into one
    # bucket per repo and the last writer silently won — this data loss
    # produced no WARNING/CRITICAL at all. Each container must now be its
    # own row so this drift is actually caught.
    orders = tmp_path / "orders"
    orders.mkdir()
    (orders / "docker-compose.yml").write_text(
        "services:\n"
        "  api:\n"
        "    environment:\n"
        "      - REDIS_URL=redis://cache:6379/0\n"
        "      - TIMEOUT=30\n"
        "  scheduler:\n"
        "    environment:\n"
        "      - REDIS_URL=redis://cache:6379/0\n"
        "      - TIMEOUT=30\n"
        "  worker:\n"
        "    environment:\n"
        "      - TIMEOUT=300s\n"
    )

    result, findings = _scan(tmp_path)

    assert result.services == ["orders:api", "orders:scheduler", "orders:worker"]

    critical = [f.message for f in findings if f.level == "CRITICAL"]
    assert any("orders:worker" in m and "REDIS_URL" in m for m in critical)

    warnings = [f.message for f in findings if f.level == "WARNING"]
    assert any("TIMEOUT" in m and "orders:worker" in m and "duration" in m for m in warnings)


def test_single_container_compose_still_merges_into_repo_name(tmp_path):
    gateway = tmp_path / "gateway"
    gateway.mkdir()
    (gateway / "docker-compose.yml").write_text(
        "services:\n"
        "  gateway:\n"
        "    environment:\n"
        "      - PORT=3000\n"
    )

    result, _ = _scan(tmp_path)

    assert result.services == ["gateway"]
    assert result.entries["PORT"][0].service == "gateway"
