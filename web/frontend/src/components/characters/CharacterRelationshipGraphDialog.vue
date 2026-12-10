<template>
  <div v-if="modelValue" class="modal-overlay" @click.self="$emit('close')">
    <div
      class="modal-content gothic-card wide"
      role="dialog"
      aria-modal="true"
      aria-label="角色关系图"
    >
      <div class="modal-header">
        <h3>🔗 角色关系图</h3>
        <button class="close-btn" aria-label="关闭" @click="$emit('close')">
          ×
        </button>
      </div>
      <div v-if="nodes.length === 0" class="empty-hint">
        <p>
          暂无角色关系数据。在角色编辑中添加“关系”字段，格式为：角色名:关系类型;角色名:关系类型。
        </p>
      </div>
      <div v-else class="relationship-graph">
        <div class="graph-nodes">
          <div
            v-for="node in nodes"
            :key="node.id"
            class="graph-node"
            :class="node.role"
          >
            <span class="node-icon">{{ getRoleIcon(node.role) }}</span>
            <span class="node-name">{{ node.name }}</span>
          </div>
        </div>
        <div v-if="links.length > 0" class="graph-links">
          <h4>关系连线</h4>
          <div v-for="(link, index) in links" :key="index" class="graph-link">
            <span class="link-source">{{ getNodeName(link.source) }}</span>
            <span class="link-type">{{ link.type }}</span>
            <span class="link-target">{{ getNodeName(link.target) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  nodes: {
    type: Array,
    default: () => [],
  },
  links: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["close"]);

function getRoleIcon(role) {
  if (role === "protagonist") return "🦸";
  if (role === "antagonist") return "🦹";
  return "👤";
}

function getNodeName(nodeId) {
  const node = props.nodes.find((item) => item.id === nodeId);
  return node ? node.name : "未知";
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  width: 90%;
  max-width: 500px;
  max-height: 85vh;
  overflow-y: auto;
  padding: 24px;
}

.modal-content.wide {
  max-width: 700px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-gold);
}

.modal-header h3 {
  margin: 0;
  color: var(--cinnabar);
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.relationship-graph {
  padding: 10px;
}

.graph-nodes {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 20px;
}

.graph-node {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border-gold);
  border-radius: 20px;
  font-size: 13px;
}

.graph-node.protagonist {
  border-color: var(--gold-accent);
}

.graph-node.antagonist {
  border-color: var(--cinnabar);
}

.node-icon {
  font-size: 18px;
}

.node-name {
  color: var(--paper-white);
  font-weight: 600;
}

.graph-links h4 {
  color: var(--gold-accent);
  margin: 0 0 10px 0;
  font-size: 14px;
}

.graph-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  background: rgba(0, 0, 0, 0.15);
  border-radius: 4px;
  margin-bottom: 6px;
  font-size: 13px;
}

.link-source,
.link-target {
  color: var(--paper-white);
  font-weight: 600;
}

.link-type {
  color: var(--gold-light);
  padding: 1px 8px;
  background: rgba(212, 168, 67, 0.1);
  border-radius: 10px;
  font-size: 12px;
}

.empty-hint {
  color: var(--ink-light);
  text-align: center;
  padding: 30px;
  font-size: 14px;
}
</style>
