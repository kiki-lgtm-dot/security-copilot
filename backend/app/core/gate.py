"""授权校验 Gate：把技能分为「防御侧 / 攻击侧」。

攻击性技能（红队/渗透/C2/攻击执行/攻击模拟）在推荐与执行时被拦截，
MVP 阶段直接拒绝并提示，不留执行通道。分类为启发式，偏向从严拦截，
误拦可在后续人工复核中放行（详见阶段文档第十二节）。

判定顺序：
1. 名字以「可靠防御动词」开头 → 防御（如 detecting-kerberoasting-attacks）
2. 子域属于攻击性 → 攻击
3. 名字以攻击动词开头 → 攻击
4. 名字包含攻击性标记 → 攻击
5. 其余 → 防御
"""

# 明确的攻击性子域（来自技能库 frontmatter 的 subdomain 字段）
OFFENSIVE_SUBDOMAINS = frozenset({
    "red-teaming",
    "penetration-testing",
    "red-team",
    "offensive-security",
})

# 可靠防御动词：以这些开头的技能一定是防御/分析/响应类，优先判为防御。
# 注意：building-/implementing-/conducting-/executing-/performing- 等存在
# "构建 C2 基础设施"这类攻击语境，故意不放进来。
ALWAYS_DEFENSIVE_PREFIXES = (
    "detecting-", "hunting-", "investigating-", "analyzing-", "monitoring-",
    "remediating-", "responding-", "recovering-", "triaging-", "auditing-",
    "reviewing-", "profiling-", "tracking-", "validating-", "securing-",
    "hardening-", "reverse-engineering-", "scanning-", "prioritizing-",
    "processing-", "extracting-", "parsing-", "collecting-", "generating-",
    "writing-", "automating-", "configuring-", "deploying-", "integrating-",
    "developing-", "creating-",
)

# 攻击动词：以这些开头基本是攻击执行
OFFENSIVE_VERB_PREFIXES = (
    "attacking-",
    "exploiting-",
    "cracking-",
    "bypassing-",
    "emulating-",
    "relaying-",
)

# 攻击性标记：名字包含即判攻击（防御动词开头的已在第 1 步排除）
OFFENSIVE_MARKERS = (
    "penetration-test",
    "red-team",
    "reconnaissance",
    "initial-access",
    "enumeration",
    "hash-cracking",
    "password-cracking",
    "directory-traversal",
    "sql-injection",
    "sqlmap",
    "ssrf",
    "xxe",
    "xss-vulnerabilities",
    "ssl-stripping",
    "vlan-hopping",
    "cache-poisoning",
    "cache-deception",
    "packet-injection",
    "wifi-password-cracking",
    "jwt-none-algorithm",
    "jwt-algorithm-confusion",
    "graphql-depth-limit",
    "graphql-introspection",
    "http-parameter-pollution",
    "host-header-injection",
    "email-header-injection",
    "xml-injection",
    "open-redirect",
    "man-in-the-middle",
    "pass-the-ticket",
    "pass-the-hash",
    "golden-ticket",
    "kerberoasting",
    "dcsync",
    "privilege-escalation-on",
    "domain-persistence",
    "pretext",
    "spearphishing",
    "phishing-simulation",
    "testing-for-",
    "testing-api",
    "testing-jwt",
    "testing-websocket",
    "testing-android",
    "testing-oauth",
    "testing-prompt-injection",
    "testing-cors",
    "metasploit",
    "impacket",
    "certipy",
    "bloodhound",
    "covenant",
    "sliver",
    "havoc",
    "pacu",
    "lazagne",
    "evilginx",
    "roadtools",
    "c2-infrastructure",
    "c2-redirector",
    "llm-attacks",
    "jailbreak",
)


def classify(subdomain: str, name: str) -> str:
    """返回 'defensive' 或 'offensive'。"""
    sub = (subdomain or "").strip().lower()
    n = (name or "").strip().lower()

    if n.startswith(ALWAYS_DEFENSIVE_PREFIXES):
        return "defensive"
    if sub in OFFENSIVE_SUBDOMAINS:
        return "offensive"
    if n.startswith(OFFENSIVE_VERB_PREFIXES):
        return "offensive"
    if any(m in n for m in OFFENSIVE_MARKERS):
        return "offensive"
    return "defensive"
