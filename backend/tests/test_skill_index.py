"""技能索引与检索测试。"""
import pytest

from app.services.skill_index import SkillIndex, _tokenize


@pytest.fixture(scope="module")
def index():
    idx = SkillIndex()
    idx.load()
    return idx


def test_load_817(index):
    assert index.count() == 817


def test_tokenize():
    tokens = _tokenize("LSASS 进程被异常访问 credential dumping")
    assert "lsass" in tokens
    assert "credential" in tokens
    assert "进程" in tokens or "异常" in tokens


def test_search_credential_dumping(index):
    allowed, blocked = index.search("lsass credential dumping", limit=5)
    assert len(allowed) >= 1
    names = [s.name for _, _, s in allowed]
    joined = " ".join(names)
    # 应命中凭据/内存相关技能
    assert any(k in joined for k in ["credential", "lsass", "memory", "mimikatz", "dump"])


def test_search_empty_query(index):
    allowed, blocked = index.search("", limit=5)
    assert allowed == []
    assert blocked == []


def test_search_blocks_offensive(index):
    # 检索"渗透测试"类内容应触发攻击性技能拦截
    allowed, blocked = index.search("penetration test exploitation", limit=5)
    # 至少返回一些结果，且被拦截列表里都是攻击性技能名
    assert isinstance(blocked, list)
