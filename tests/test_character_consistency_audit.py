"""
M118 测试：人物一致性审计 — 死亡角色/称呼混乱/关系反转/能力跳级/性格突变
"""

import pytest
from unittest.mock import MagicMock, patch


def _make_context(characters=None):
    """构造标准测试 context"""
    ctx = {
        "truth_files": {
            "character_matrix": {
                "characters": characters or [],
            },
        },
        "novel": {"id": "test-novel"},
    }
    return ctx


class TestDeadCharacterAudit:
    def test_dead_character_active_triggers_critical(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "莫长老", "status": "死亡"},
            {"name": "林枫", "status": "存活"},
        ])
        content = "林枫来到大殿，莫长老笑道：'你来了。'莫长老点头示意。"

        result = audit_character_consistency(content, ctx)
        critical = [r for r in result if r["severity"] == "critical"]
        assert len(critical) >= 1
        assert any("莫长老" in r["description"] for r in critical)

    def test_dead_character_not_in_content_no_issue(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "莫长老", "status": "死亡"},
            {"name": "林枫", "status": "存活"},
        ])
        content = "林枫独自前行，四周空无一人。"

        result = audit_character_consistency(content, ctx)
        critical = [r for r in result if r.get("type") == "dead_character_active"]
        assert len(critical) == 0

    def test_missing_character_active_triggers_critical(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "秦雨", "status": "失踪"},
            {"name": "林枫", "status": "存活"},
        ])
        content = "秦雨走出来，秦雨说道：'我回来了。'"

        result = audit_character_consistency(content, ctx)
        critical = [r for r in result if r["severity"] == "critical"]
        assert len(critical) >= 1
        assert any("秦雨" in r["description"] for r in critical)


class TestPersonalityMutationAudit:
    def test_cold_character_acting_warm(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "冷锋", "personality": "冷酷无情，沉默寡言，从不流露情感"},
        ])
        content = (
            "冷锋走上前，热情地拥抱了老友。"
            "冷锋温柔地说道：'我一直很想你。'\n"
            "冷锋感动不已，热泪盈眶。"
        )

        result = audit_character_consistency(content, ctx)
        mut = [r for r in result if r["type"] == "personality_mutation"]
        assert len(mut) >= 1
        assert "冷锋" in mut[0]["description"]

    def test_impulsive_character_acting_calm(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "雷猛", "personality": "冲动暴躁，做事从不考虑后果"},
        ])
        content = (
            "雷猛冷静分析局势，沉着地制定计划。\n"
            "雷猛从容不迫，再三考虑后选择了最稳妥的方案。"
        )

        result = audit_character_consistency(content, ctx)
        mut = [r for r in result if r["type"] == "personality_mutation"]
        assert len(mut) >= 1
        assert "雷猛" in mut[0]["description"]

    def test_personality_matches_expected_no_issue(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "冷锋", "personality": "冷酷无情"},
        ])
        content = "冷锋冷笑一声，冰冷的目光扫过众人。冷锋漠然转身离去。"

        result = audit_character_consistency(content, ctx)
        mut = [r for r in result if r["type"] == "personality_mutation"]
        assert len(mut) == 0

    def test_no_personality_field_skips_audit(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "无名", "personality": ""},
        ])
        content = "无名说了一大堆话，表现很热情。"

        result = audit_character_consistency(content, ctx)
        assert len(result) == 0


class TestAbilityJumpAudit:
    def test_sudden_breakthrough_warning(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "power_level": "筑基期", "power_ceiling": "金丹期"},
        ])
        content = "林枫盘膝而坐，体内的灵力骤然爆发，他突破到了新的境界！"

        result = audit_character_consistency(content, ctx)
        jump = [r for r in result if r["type"] == "ability_sudden_jump"]
        assert len(jump) >= 1
        assert "林枫" in jump[0]["description"]

    def test_multi_jump_critical(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "power_level": "筑基期"},
        ])
        content = "林枫的实力暴涨，连破三层境界，修为突飞猛进！"

        result = audit_character_consistency(content, ctx)
        critical = [r for r in result if r["severity"] == "critical"]
        assert len(critical) >= 1
        assert "林枫" in critical[0]["description"]

    def test_single_power_surge_is_warning_not_critical(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "power_level": "筑基期"},
        ])
        content = "林枫握紧剑柄，旧碑灵光涌入经脉，他的气息暴涨，却仍被阵法压回原地。"

        result = audit_character_consistency(content, ctx)
        surge = [r for r in result if r["type"] == "ability_sudden_jump"]
        multi = [r for r in result if r["type"] == "ability_multi_jump"]
        assert surge
        assert surge[0]["severity"] == "warning"
        assert multi == []

    def test_no_power_level_no_issue(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "power_level": ""},
        ])
        content = "林枫突破了境界。"

        result = audit_character_consistency(content, ctx)
        jump = [r for r in result if "ability" in r.get("type", "")]
        assert len(jump) == 0

    def test_power_character_not_in_content(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "power_level": "筑基期", "power_ceiling": "金丹期"},
        ])
        content = "秦雨突破了境界。"

        result = audit_character_consistency(content, ctx)
        jump = [r for r in result if "ability" in r.get("type", "")]
        assert len(jump) == 0


class TestRelationshipReversalAudit:
    def test_ally_suddenly_betrays(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "relationships": "秦雨:盟友"},
            {"name": "秦雨", "relationships": "林枫:盟友"},
        ])
        content = "林枫看着秦雨，难以置信道：'你竟然背叛了我！'秦雨冷笑不语。"

        result = audit_character_consistency(content, ctx)
        rev = [r for r in result if r["type"] == "relationship_reversal_no_foreshadowing"]
        assert len(rev) >= 1

    def test_enemy_suddenly_reconciles(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "冷锋", "relationships": "林枫:死敌"},
        ])
        content = "冷锋与林枫握手言和，两人化解了多年的仇怨。"

        result = audit_character_consistency(content, ctx)
        rev = [r for r in result if r["type"] == "relationship_reversal_no_foreshadowing"]
        assert len(rev) >= 1

    def test_no_relationship_field_no_issue(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "relationships": ""},
            {"name": "秦雨", "relationships": ""},
        ])
        content = "秦雨背叛了林枫。"

        result = audit_character_consistency(content, ctx)
        rev = [r for r in result if r["type"] == "relationship_reversal_no_foreshadowing"]
        assert len(rev) == 0


class TestNameConfusionAudit:
    def test_similar_names_in_proximity(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "role": "protagonist"},
            {"name": "林霜", "role": "supporting"},
            {"name": "秦雨", "role": "supporting"},
        ])
        content = "林枫看向林霜，林霜点头回应。林枫与林霜一同出发。" * 5

        result = audit_character_consistency(content, ctx)
        conf = [r for r in result if r["type"] == "similar_name_proximity"]
        assert len(conf) >= 1


class TestEmptyContentAndEdgeCases:
    def test_empty_characters_list(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([])
        content = "漫长的一天过去了。"

        result = audit_character_consistency(content, ctx)
        assert result == []

    def test_empty_content(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "林枫", "personality": "冷酷", "power_level": "筑基期",
             "relationships": "秦雨:盟友", "status": "存活"},
        ])
        result = audit_character_consistency("", ctx)
        assert result == []

    def test_no_truth_files_fallback(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = {"characters": [
            {"name": "莫长老", "status": "死亡"},
            {"name": "林枫", "status": "存活"},
        ]}
        content = "莫长老笑道：'你来了。'"

        result = audit_character_consistency(content, ctx)
        critical = [r for r in result if r["severity"] == "critical"]
        assert len(critical) >= 1

    def test_mixed_severity_levels(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "莫长老", "status": "死亡"},
            {"name": "林枫", "personality": "冷酷无情", "relationships": "秦雨:盟友",
             "power_level": "筑基期", "power_ceiling": "元婴期"},
            {"name": "林霜", "role": "supporting"},
            {"name": "秦雨", "relationships": "林枫:盟友"},
        ])
        content = (
            "莫长老笑道：'你来了。'莫长老点头。"
            "林枫热情地拥抱老友，林枫感动不已。林霜站在一旁。"
            "林枫连破三层境界，实力暴涨。秦雨背叛了林枫。"
        )

        result = audit_character_consistency(content, ctx)
        critical = [r for r in result if r["severity"] == "critical"]
        warning = [r for r in result if r["severity"] == "warning"]

        assert len(critical) >= 1, "应有至少一个 critical 问题"
        assert len(warning) >= 1, "应有至少一个 warning 问题"
        assert len(result) >= 3, f"预期至少3个问题，实际 {len(result)} 个"

        types = {r["type"] for r in result}
        assert "dead_character_active" in types
        assert "ability_multi_jump" in types


class TestRuleAuditIntegration:
    """验证 rule_based_audit 正确集成了人物一致性审计"""
    def test_rule_audit_includes_character_issues(self):
        from web.api.services.chapter_rule_audit import rule_based_audit

        ctx = _make_context([
            {"name": "莫长老", "status": "死亡"},
            {"name": "林枫", "status": "存活"},
        ])
        content = "莫长老笑道：'你来了。'莫长老点头。"

        result = rule_based_audit(content, ctx)
        assert len(result) >= 1
        types = {r.get("type", "") for r in result}
        assert "dead_character_active" in types


class TestDynamicStateConflict:
    """M117&M118 衔接：动态状态冲突检测"""
    def test_wounded_character_recovers_too_fast(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "秦雨", "status": "存活"},
        ])
        ctx["character_dynamic_states"] = {
            "秦雨": {"ability_status": "受伤"}
        }
        content = "秦雨已经完全恢复了，她的伤势痊愈了。"

        result = audit_character_consistency(content, ctx)
        conf = [r for r in result if r["type"] == "dynamic_state_conflict"]
        assert len(conf) >= 1

    def test_no_dynamic_states_no_issue(self):
        from web.api.services.chapter_character_audit import audit_character_consistency

        ctx = _make_context([
            {"name": "秦雨", "status": "存活"},
        ])
        content = "秦雨已经完全恢复了。"

        result = audit_character_consistency(content, ctx)
        conf = [r for r in result if r["type"] == "dynamic_state_conflict"]
        assert len(conf) == 0
