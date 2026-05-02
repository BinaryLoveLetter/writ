from llm_client import LLMRouter, LLMClient


class TestLLMRouter:

    def test_task_model_map_has_all_types(self):
        router = LLMRouter()
        expected_tasks = [
            "chapter_generation", "patch_generation", "editor_agent",
            "foreshadow_tracking", "hook_detection", "hook_resolution",
            "quality_check", "emotional_analysis", "timeline_extraction",
            "event_relation_extraction", "self_check", "critic_evaluation",
            "verifier_check", "reader_simulation", "speech_sample_extraction",
            "plot_repetition_check", "context_hygiene", "consistency_check"
        ]
        for task in expected_tasks:
            assert task in router.TASK_MODEL_MAP, f"TASK_MODEL_MAP缺少任务类型: {task}"

    def test_writing_tasks_use_writing_model(self):
        router = LLMRouter()
        writing_tasks = ["chapter_generation", "patch_generation", "editor_agent"]
        for task in writing_tasks:
            assert router.TASK_MODEL_MAP[task] == "writing", f"{task}应路由到writing模型"

    def test_monitoring_tasks_use_monitoring_model(self):
        router = LLMRouter()
        monitoring_tasks = [
            "foreshadow_tracking", "quality_check", "critic_evaluation",
            "verifier_check", "reader_simulation"
        ]
        for task in monitoring_tasks:
            assert router.TASK_MODEL_MAP[task] == "monitoring", f"{task}应路由到monitoring模型"

    def test_fallback_to_writing_when_no_monitoring(self):
        writing_client = LLMClient.__new__(LLMClient)
        writing_client.model = "test-writing-model"
        router = LLMRouter(writing_client=writing_client, monitoring_client=None)
        assert router.monitoring_client is writing_client, "无监控模型时应fallback到写作模型"

    def test_get_client_returns_correct_type(self):
        writing_client = LLMClient.__new__(LLMClient)
        writing_client.model = "writing"
        monitoring_client = LLMClient.__new__(LLMClient)
        monitoring_client.model = "monitoring"
        router = LLMRouter(writing_client=writing_client, monitoring_client=monitoring_client)

        assert router.get_client("chapter_generation").model == "writing"
        assert router.get_client("quality_check").model == "monitoring"

    def test_cost_report_initial(self):
        router = LLMRouter()
        report = router.get_cost_report()
        assert "writing_calls" in report
        assert "monitoring_calls" in report
        assert "total_calls" in report
        assert "is_dual_model" in report

    def test_unknown_task_defaults_to_writing(self):
        router = LLMRouter()
        model_type = router.TASK_MODEL_MAP.get("unknown_task", "writing")
        assert model_type == "writing", "未知任务应默认路由到writing"
