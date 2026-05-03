from web.api.services.anti_slop import AntiSlopChecker, SLOP_WORDS_ZH, SLOP_PATTERNS, GENRE_SLOP_OVERRIDES


class TestAntiSlopChecker:

    def test_filler_detection(self):
        checker = AntiSlopChecker()
        content = "他不禁感叹，竟然如此厉害，居然做到了，赫然发现，陡然转身，蓦然回首，骤然变化，猛然出击，霍然开朗，顿然醒悟。" * 5
        issues = checker.check(content)
        filler_issues = [i for i in issues if i["type"] == "slop_filler"]
        assert len(filler_issues) > 0, "应检测到填充词密度过高"

    def test_emotion_tell_detection(self):
        checker = AntiSlopChecker()
        content = "他感到一阵心悸，心中一紧，心中一动，不由得叹息，忍不住流泪，情不自禁地笑了。" * 5
        issues = checker.check(content)
        emotion_issues = [i for i in issues if i["type"] == "slop_emotion_tell"]
        assert len(emotion_issues) > 0, "应检测到情感直述密度过高"

    def test_action_cliche_detection(self):
        checker = AntiSlopChecker()
        content = "他嘴角微微上扬，眼中闪过一丝寒意，深吸一口气，缓缓开口道，轻声说道，微微颔首。" * 5
        issues = checker.check(content)
        cliche_issues = [i for i in issues if i["type"] == "slop_action_cliche"]
        assert len(cliche_issues) > 0, "应检测到动作陈词密度过高"

    def test_genre_banned_words(self):
        checker = AntiSlopChecker(genre="都市")
        content = "他的丹田中灵气涌动，修为突破到了金丹期，功法运转之下，法宝飞出。"
        issues = checker.check(content)
        banned_issues = [i for i in issues if i["type"] == "slop_genre_banned"]
        assert len(banned_issues) > 0, "都市题材应检测到修仙禁忌词"

    def test_genre_xuanxuan_banned(self):
        checker = AntiSlopChecker(genre="玄幻")
        content = "他的量子计算机运行着纳米芯片中的程序代码，数据库和网络系统全面升级。"
        issues = checker.check(content)
        banned_issues = [i for i in issues if i["type"] == "slop_genre_banned"]
        assert len(banned_issues) > 0, "玄幻题材应检测到科技禁忌词"

    def test_clean_content_no_issues(self):
        checker = AntiSlopChecker()
        content = "林轩站在山巅，远处的云海翻涌如潮。他握紧手中的长剑，目光坚定地望向远方。身后传来脚步声，是苏婉儿来了。"
        issues = checker.check(content)
        assert len(issues) == 0, "干净内容不应触发任何检测"

    def test_slop_score_zero_for_clean(self):
        checker = AntiSlopChecker()
        content = "清晨的阳光洒在庭院中，老槐树下的石桌上摆着一壶清茶。"
        score = checker.get_slop_score(content)
        assert score == 0, "干净内容的slop_score应为0"

    def test_slop_score_positive_for_sloppy(self):
        checker = AntiSlopChecker()
        content = "他不禁感叹，竟然如此，居然做到了，赫然发现，陡然转身。" * 10
        score = checker.get_slop_score(content)
        assert score > 0, "AI痕迹重的slop_score应大于0"

    def test_custom_banned_words(self):
        checker = AntiSlopChecker(custom_banned_words=["禁止词A", "禁止词B"])
        content = "这段文本包含禁止词A和禁止词B。"
        issues = checker.check(content)
        banned = [i for i in issues if i["type"] == "banned_word"]
        assert len(banned) == 2, "应检测到2个自定义禁用词"

    def test_show_dont_tell_pattern(self):
        checker = AntiSlopChecker()
        content = ""
        for i in range(6):
            content += f"他感到一阵恐惧袭来，她觉得事情不对劲，他心想这次完了，她暗想不可能。"
        issues = checker.check(content)
        sdt_issues = [i for i in issues if "show_dont_tell" in i.get("type", "")]
        assert len(sdt_issues) > 0, "应检测到Show-don't-Tell违规"

    def test_all_slop_categories_have_words(self):
        for category, config in SLOP_WORDS_ZH.items():
            assert "words" in config, f"{category}缺少words字段"
            assert "base_threshold" in config or "threshold" in config, f"{category}缺少threshold字段"
            assert "label" in config, f"{category}缺少label字段"
            assert len(config["words"]) > 0, f"{category}的words为空"

    def test_all_genre_overrides_have_banned(self):
        for genre, overrides in GENRE_SLOP_OVERRIDES.items():
            assert "extra_banned" in overrides, f"{genre}缺少extra_banned"
            assert len(overrides["extra_banned"]) > 0, f"{genre}的extra_banned为空"
