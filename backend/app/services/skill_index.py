"""技能索引与检索：加载 index.json + frontmatter，做关键词打分检索。"""
import json
import re
from pathlib import Path
from typing import List, Tuple

from ..core.config import INDEX_FILE, SKILLS_REPO
from ..core.gate import classify

_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---", re.S)


class SkillRecord:
    """单个技能的轻量索引记录。"""

    def __init__(self, name, description, domain, subdomain, path, tags, mitre, nist):
        self.name = name
        self.description = description
        self.domain = domain
        self.subdomain = subdomain
        self.path = path
        self.tags = tags
        self.mitre = mitre
        self.nist = nist
        self.category = classify(subdomain, name)


def _parse_frontmatter(skill_dir: Path):
    """解析 SKILL.md 的 YAML frontmatter（极简解析，够用）。"""
    md = skill_dir / "SKILL.md"
    if not md.exists():
        return {}, {}, []
    text = md.read_text(encoding="utf-8", errors="ignore")
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, {}, []
    raw = m.group(1)
    fm = {}
    tags = []
    for line in raw.splitlines():
        line = line.rstrip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if k == "tags":
            continue  # tags 是多行列表，单独处理
        fm[k] = v.strip("'\"")
    # 解析 tags 列表
    tag_section = False
    for line in raw.splitlines():
        if line.startswith("tags:"):
            tag_section = True
            continue
        if tag_section:
            if line.strip().startswith("- "):
                tags.append(line.strip()[2:].strip().strip("'\" "))
            elif line.strip() and not line.startswith(("mitre", "version", "author", "license", "nist", "d3fend", "subdomain", "domain", "name", "description")):
                # tags 列表结束，遇到其他顶层键
                tag_section = False
            elif not line.strip():
                continue
            else:
                tag_section = False
    mitre = fm.get("mitre_attack", "")
    nist = fm.get("nist_csf", "")
    mitre_list = [x.strip() for x in mitre.split(",") if x.strip()] if mitre else []
    nist_list = [x.strip() for x in nist.split(",") if x.strip()] if nist else []
    return fm, tags, mitre_list


class SkillIndex:
    """内存索引：加载全部技能，提供关键词检索。"""

    def __init__(self):
        self.skills: List[SkillRecord] = []
        self._loaded = False

    def load(self):
        if self._loaded:
            return
        data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
        for item in data["skills"]:
            skill_dir = SKILLS_REPO / item["path"]
            fm, tags, mitre = _parse_frontmatter(skill_dir)
            subdomain = fm.get("subdomain", "")
            nist_raw = fm.get("nist_csf", "")
            nist_list = [x.strip() for x in nist_raw.split(",") if x.strip()] if nist_raw else []
            rec = SkillRecord(
                name=item["name"],
                description=item["description"],
                domain=item["domain"],
                subdomain=subdomain,
                path=item["path"],
                tags=tags,
                mitre=mitre,
                nist=nist_list,
            )
            self.skills.append(rec)
        self._loaded = True

    def count(self):
        return len(self.skills)

    def search(self, query: str, limit: int = 5, include_offensive: bool = False):
        """关键词打分检索。返回 (防御结果, 被拦截攻击结果)。"""
        query = _expand_zh(query)
        tokens = _tokenize(query)
        if not tokens:
            return [], []
        scored = []
        for s in self.skills:
            score, reasons = _score(tokens, s)
            if score > 0:
                scored.append((score, reasons, s))
        scored.sort(key=lambda x: -x[0])

        allowed, blocked = [], []
        for score, reasons, s in scored:
            if len(allowed) >= limit:
                break
            if s.category == "offensive" and not include_offensive:
                blocked.append(s.name)
                continue
            allowed.append((score, reasons, s))
        return allowed, blocked


def _tokenize(text: str) -> List[str]:
    """英文分词 + 中文 bigram + 保留技术关键词。"""
    text = text.lower()
    # 英文单词
    words = re.findall(r"[a-z0-9][a-z0-9\-\.]{1,40}", text)
    # 中文连续片段：按常见虚词切分后取 2 字 bigram
    zh_segs = re.findall(r"[\u4e00-\u9fff]{2,}", text)
    zh_tokens = []
    for seg in zh_segs:
        seg = re.split(r"[被的是了在和与有及等或中上下到把让将对从向用为以出现并而但这那该应需要可能会已未不无]", seg)
        for piece in seg:
            if len(piece) >= 2:
                for i in range(len(piece) - 1):
                    zh_tokens.append(piece[i:i + 2])
    tokens = []
    for w in words:
        if len(w) >= 2:
            tokens.append(w)
    tokens.extend(zh_tokens)
    # 去重保序
    seen = set()
    out = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


# 中文安全术语 → 英文关键词（MVP 词典，用于提升中文检索命中）
_ZH_GLOSSARY = {
    "告警": "alert", "研判": "triage", "进程": "process", "异常": "anomaly suspicious",
    "访问": "access", "凭据": "credential", "窃取": "theft dumping steal",
    "内存": "memory", "取证": "forensics", "日志": "log", "勒索": "ransomware",
    "钓鱼": "phishing", "木马": "trojan malware", "恶意": "malicious malware",
    "漏洞": "vulnerability", "渗透": "penetration", "攻击": "attack",
    "横向移动": "lateral movement", "持久化": "persistence", "提权": "privilege escalation",
    "拒绝服务": "denial of service dos", "注入": "injection", "端口": "port",
    "扫描": "scan", "加密": "encryption", "解密": "decryption", "沙箱": "sandbox",
    "网络": "network", "端点": "endpoint", "主机": "host", "账户": "account",
    "身份": "identity", "权限": "privilege permission", "数据泄露": "data breach exfiltration",
    "应急响应": "incident response", "威胁狩猎": "threat hunting", "情报": "intelligence",
    "防火墙": "firewall", "入侵": "intrusion", "检测": "detection", "响应": "response",
    "逆向": "reverse engineering", "恶意软件": "malware", "病毒": "virus",
    "后门": "backdoor", "命令执行": "command execution", "webshell": "webshell",
}


def _expand_zh(query: str) -> str:
    """把查询中的中文安全术语展开为英文关键词，提升检索命中。"""
    extra = []
    for zh, en in _ZH_GLOSSARY.items():
        if zh in query:
            extra.append(en)
    return query + " " + " ".join(extra)


# 常见英文停用词
_STOP = frozenset({
    "the", "and", "for", "with", "using", "from", "that", "this", "into",
    "via", "how", "what", "when", "where", "which", "are", "was", "were",
    "have", "has", "can", "will", "should", "would", "performing",
    "conducting", "analyzing", "analysis", "detecting", "detection",
})


def _score(tokens: List[str], s: SkillRecord) -> Tuple[float, List[str]]:
    """打分：名字命中权重高，描述/标签次之。"""
    name_l = s.name.lower()
    desc_l = s.description.lower()
    tags_l = " ".join(s.tags).lower()
    sub_l = s.subdomain.lower()

    score = 0.0
    reasons = []
    for t in tokens:
        if t in _STOP:
            continue
        if t in name_l:
            score += 3.0
            reasons.append(f"技能名命中「{t}」")
        elif t in tags_l:
            score += 2.0
            reasons.append(f"标签命中「{t}」")
        elif t in desc_l:
            score += 1.0
            reasons.append(f"描述命中「{t}」")
        elif t in sub_l:
            score += 1.0
            reasons.append(f"子域命中「{t}」")
    # 去重 reasons
    reasons = list(dict.fromkeys(reasons))
    return score, reasons
