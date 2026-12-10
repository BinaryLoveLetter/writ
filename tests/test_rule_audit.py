from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.chapter_rule_audit import rule_based_audit


class TestRuleBasedAudit:

    def _make_context(self, characters=None, genre_profile=None, novel=None):
        characters = characters or []
        genre_profile = genre_profile or {}
        novel = novel or {}
        return {
            'truth_files': {'character_matrix': {'characters': characters}},
            'genre_profile': genre_profile,
            'novel': novel
        }

    def test_dead_character_active(self):
        characters = [
            {"name": "张三", "status": "死亡"},
        ]
        context = self._make_context(characters=characters)
        content = "张三说道：'我们走吧。'然后张三站起身来。"
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        dead_issues = [i for i in issues if i["type"] == "dead_character_active"]
        assert len(dead_issues) > 0, "应检测到死亡角色的主动行为"

    def test_alive_character_no_false_positive(self):
        characters = [
            {"name": "李四", "status": "活跃"},
        ]
        context = self._make_context(characters=characters)
        content = "李四说道：'我们走吧。'然后李四站起身来。"
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        dead_issues = [i for i in issues if i["type"] == "dead_character_active"]
        assert len(dead_issues) == 0, "活跃角色不应触发死亡角色检测"

    def test_genre_taboo_words(self):
        genre_profile = {"taboo": ["丹田", "灵气", "修为"]}
        context = self._make_context(genre_profile=genre_profile)
        content = "他的丹田中灵气涌动，修为突破到了新的境界。"
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        taboo_issues = [i for i in issues if i["type"] == "genre_taboo"]
        assert len(taboo_issues) >= 2, "应检测到题材禁忌词"

    def test_protagonist_name_variant(self):
        characters = [
            {"name": "林轩", "is_protagonist": True},
            {"name": "林轮", "role": "配角"},
        ]
        context = self._make_context(characters=characters)
        content = "林轮说道：'这件事交给我。'"
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        variant_issues = [i for i in issues if i["type"] == "protagonist_name_variant"]
        assert len(variant_issues) > 0, "应检测到主角名变体"

    def test_meta_info_leak(self):
        context = self._make_context()
        content = "以下是生成的内容：他走进了房间。```json\n{\"key\": \"value\"}\n```"
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        meta_issues = [i for i in issues if i["type"] == "meta_info_leak"]
        assert len(meta_issues) > 0, "应检测到元信息泄露"

    def test_word_count_abnormal(self):
        context = self._make_context()
        content = "太短了。"
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        wc_issues = [i for i in issues if i["type"] == "word_count_abnormal"]
        assert len(wc_issues) > 0, "应检测到字数过少"

    def test_clean_content_no_issues(self):
        characters = [{"name": "林轩", "status": "活跃", "is_protagonist": True}]
        context = self._make_context(characters=characters)
        content = "林轩站在山巅，远处的云海翻涌如潮。他握紧手中的长剑，目光坚定地望向远方。身后传来脚步声，是苏婉儿来了。两人对视一眼，默契地向山下走去。这一路上，他们遇到了不少困难，但都一一克服了。最终，他们来到了目的地——一座古老的石殿前。殿门紧闭，上面刻满了岁月的痕迹。林轩深吸一口气，伸手推开了大门。" * 3
        issues = ChapterGenerationEngine._rule_based_audit(content, context)
        critical_issues = [i for i in issues if i["severity"] == "critical"]
        assert len(critical_issues) == 0, "干净内容不应有critical问题"

    def test_rule_audit_module_matches_legacy_engine_entrypoint(self):
        context = self._make_context(
            characters=[{"name": "张三", "status": "死亡"}],
            genre_profile={"taboo": ["灵气"]},
        )
        content = "张三说道：'灵气正在复苏。'以下是生成的内容。"

        assert rule_based_audit(content, context) == ChapterGenerationEngine._rule_based_audit(content, context)

    def test_sentence_uniformity_warning(self):
        context = self._make_context()
        content = "。".join(["林轩站在山门之前凝神等待"] * 12)

        issues = rule_based_audit(content, context)
        uniformity = [i for i in issues if i["type"] == "sentence_uniformity"]

        assert len(uniformity) == 1
        assert uniformity[0]["severity"] == "warning"

    def test_qidian_publish_risk_is_in_rule_audit_flow(self):
        context = self._make_context()
        context["chapter_number"] = 1
        context["chapter_title"] = "第一章 风起"
        content = "林轩推开石门。"

        issues = rule_based_audit(content, context)
        qidian_issues = [i for i in issues if i["type"] == "qidian_first_chapter_too_short"]

        assert len(qidian_issues) == 1
        assert qidian_issues[0]["severity"] == "critical"

    def test_story_scale_quality_audit_is_in_rule_audit_flow(self):
        context = self._make_context(novel={"target_chapters": 12})
        context["chapter_number"] = 11
        context["story_scale_context_pack_meta"] = {
            "mode": "short_form",
            "total_chapters": 12,
        }
        content = "真正的秘密尚未揭开。无人知道更大的秘密，这只是开始。"

        issues = rule_based_audit(content, context)
        scale_issues = [
            i for i in issues
            if i["type"] == "story_scale_short_closure_risk"
        ]

        assert len(scale_issues) == 1
        assert scale_issues[0]["category"] == "story_scale_quality"

    def test_observation_audit_flags_pseudo_academic_without_source(self):
        context = self._make_context(novel={
            "genre": "纪实",
            "writing_style": "纪实白描",
            "target_chapters": 210,
        })
        content = (
            "课间铃响了，他把橡皮攥在手心，教室后排的灯管闪了一下。"
            "研究表明，儿童都会通过占有物品确认权力。"
            "这告诉我们，人生就是一场筛选。"
            "成年人的世界从来不会等人。"
        )

        issues = rule_based_audit(content, context)
        issue_types = {i["type"] for i in issues}

        assert "observation_pseudo_academic_claim" in issue_types
        assert "observation_sermonizing_tone" in issue_types
        assert "observation_short_video_slogan" in issue_types

    def test_observation_audit_accepts_source_backed_concept_cards(self):
        context = self._make_context(novel={
            "genre": "纪实",
            "writing_style": "纪实白描",
            "target_chapters": 210,
        })
        context["concept_cards"] = [
            {
                "concept_name": "同伴排斥",
                "source_refs": ["Harris, J. R. (1995). Where is the child's environment?"],
            }
        ]
        content = (
            "课间铃响了，他把橡皮攥在手心，教室后排的灯管闪了一下。"
            "研究表明，儿童会通过占有物品确认边界。"
        )

        issues = rule_based_audit(content, context)
        issue_types = {i["type"] for i in issues}

        assert "observation_pseudo_academic_claim" not in issue_types

    def test_observation_audit_does_not_treat_default_cards_as_sources(self):
        from web.api.services.observation_concept_cards import DEFAULT_OBSERVATION_CONCEPT_CARDS

        context = self._make_context(novel={
            "genre": "纪实",
            "writing_style": "纪实白描",
            "target_chapters": 210,
        })
        context["concept_cards"] = DEFAULT_OBSERVATION_CONCEPT_CARDS
        content = "研究表明，儿童都会通过占有物品确认权力。"

        issues = rule_based_audit(content, context)
        issue_types = {i["type"] for i in issues}

        assert "observation_pseudo_academic_claim" in issue_types
