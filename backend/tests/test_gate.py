"""授权 Gate 分类测试。"""
from app.core.gate import classify


def test_offensive_subdomain():
    assert classify("red-teaming", "doing-whatever") == "offensive"
    assert classify("penetration-testing", "doing-whatever") == "offensive"
    assert classify("offensive-security", "doing-whatever") == "offensive"


def test_defensive_detection_not_blocked():
    # 名字带 attack 但以防御动词开头，不应误拦
    assert classify("threat-hunting", "detecting-kerberoasting-attacks") == "defensive"
    assert classify("threat-hunting", "hunting-for-dcsync-attacks") == "defensive"
    assert classify("api-security", "detecting-api-enumeration-attacks") == "defensive"


def test_offensive_exploit():
    assert classify("api-security", "exploiting-jwt-algorithm-confusion-attack") == "offensive"
    assert classify("identity-access-management", "attacking-entra-id-with-roadtools") == "offensive"


def test_soc2_audit_is_defensive():
    # 回归：soc2-type2 不应因 c2 关键字被误拦
    assert classify("governance-risk-compliance", "performing-soc2-type2-audit-preparation") == "defensive"


def test_incident_response_is_defensive():
    assert classify("incident-response", "conducting-malware-incident-response") == "defensive"
