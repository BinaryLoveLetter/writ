from web.api.services.publishing import _safe_filename


class TestPublishingSafety:

    def test_safe_filename_normal(self):
        result = _safe_filename("我的小说", "abc12345", "epub")
        assert result == "我的小说_abc12345.epub"

    def test_safe_filename_path_traversal(self):
        result = _safe_filename("../../etc/passwd", "abc12345", "epub")
        assert "../" not in result, "路径遍历字符应被清除"

    def test_safe_filename_special_chars(self):
        result = _safe_filename("小说<>*?:|\"test", "abc12345", "epub")
        for ch in '<>*?:|"':
            assert ch not in result, f"特殊字符{ch}应被清除"

    def test_safe_filename_long_title(self):
        long_title = "非常长的小说标题" * 20
        result = _safe_filename(long_title, "abc12345", "epub")
        title_part = result.split("_")[0]
        assert len(title_part) <= 30, "标题部分应被截断到30字符"

    def test_safe_filename_chinese_preserved(self):
        result = _safe_filename("天章云锦录", "abc12345", "pdf")
        assert "天章云锦录" in result, "中文字符应被保留"
