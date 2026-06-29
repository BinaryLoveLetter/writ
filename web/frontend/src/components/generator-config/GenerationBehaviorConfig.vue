<template>
  <div>
    <BehaviorCreativityControl
      :creativity="config.creativity"
      @update-creativity="updateConfig({ creativity: $event })"
    />

    <GenerationModeConfig
      :sequential-generation="config.sequential_generation"
      :max-concurrent="config.max_concurrent"
      @update-max-concurrent="updateConfig({ max_concurrent: $event })"
      @update-sequential-generation="
        updateConfig({ sequential_generation: $event })
      "
    />

    <div class="form-group">
      <label>📎 上下文窗口　当前：{{ config.context_window }}章</label>
      <input
        type="range"
        :value="config.context_window"
        min="1"
        max="20"
        step="1"
        @input="updateConfig({ context_window: Number($event.target.value) })"
      />
      <div class="param-explain">
        <p>💡 <b>上下文窗口 = AI的"记忆长度"</b></p>
        <ul>
          <li>
            <b>1-3章：</b>AI只记得最近几章，适合快节奏爽文，但可能出现前后不一致
          </li>
          <li>
            <b>5-8章：</b>AI能记住较多前文，人物和情节更连贯 ← <b>推荐</b>
          </li>
          <li>
            <b>10-20章：</b>AI记忆最深，连贯性最好，但消耗更多Token（费用更高）
          </li>
        </ul>
        <p>
          ⚠️
          窗口越大，每次生成消耗的Token越多，成本越高。短篇建议3章，长篇建议5-8章即可。
        </p>
      </div>
    </div>

    <div class="form-group">
      <label>单章超时保护</label>
      <input
        type="number"
        :value="config.chapter_timeout_seconds"
        min="60"
        max="3600"
        step="60"
        placeholder="例如：600"
        class="input-gothic"
        @input="
          updateConfig({ chapter_timeout_seconds: Number($event.target.value) })
        "
      />
      <small>
        60-3600 秒；当前约
        {{ Math.round((config.chapter_timeout_seconds || 600) / 60) }}
        分钟
      </small>
    </div>

    <GenerationBehaviorToggles
      :auto-retry="config.auto_retry"
      :enable-quality-check="config.enable_quality_check"
      :strict-publish-gate="config.strict_publish_gate"
      :long-serial-mode="config.long_serial_mode"
      :enable-volume-summary="config.enable_volume_summary"
      @update-auto-retry="updateConfig({ auto_retry: $event })"
      @update-enable-quality-check="
        updateConfig({ enable_quality_check: $event })
      "
      @update-strict-publish-gate="
        updateConfig({ strict_publish_gate: $event })
      "
      @update-long-serial-mode="updateConfig({ long_serial_mode: $event })"
      @update-enable-volume-summary="
        updateConfig({ enable_volume_summary: $event })
      "
    />
  </div>
</template>

<script setup>
import BehaviorCreativityControl from "./BehaviorCreativityControl.vue";
import GenerationBehaviorToggles from "./GenerationBehaviorToggles.vue";
import GenerationModeConfig from "./GenerationModeConfig.vue";

const props = defineProps({
  config: { type: Object, required: true },
});

const emit = defineEmits(["update:config"]);

function updateConfig(patch) {
  emit("update:config", { ...props.config, ...patch });
}
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 8px;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 1px;
}

.form-group input[type="number"] {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 14px;
  font-family: var(--font-primary);
}

.form-group input[type="number"]:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}

.form-group small {
  display: block;
  color: var(--ink-light);
  margin-top: 4px;
  font-size: 12px;
}

.param-explain {
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(212, 168, 67, 0.05);
  border-left: 3px solid var(--gold-accent);
  border-radius: 0 6px 6px 0;
}

.param-explain p {
  margin: 6px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.7;
}

.param-explain ul {
  margin: 6px 0;
  padding-left: 18px;
}

.param-explain li {
  margin: 5px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.6;
}

.param-explain b {
  color: var(--gold-light);
}
</style>
