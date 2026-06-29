<template>
  <div class="custom-api-page">
    <h2 class="title-gothic">⚙️ 自定义API配置</h2>

    <div class="api-config-container">
      <CustomApiConnectionForm
        :config="config"
        :detected-provider="detectedProvider"
        :show-key="showKey"
        :testing="testing"
        :test-result="testResult"
        @detect-provider="autoDetectProvider"
        @save="saveConfig"
        @select-model="selectModel"
        @test="testConnection"
        @toggle-key="showKey = !showKey"
        @update-config="updateConfigField"
      />

      <CustomApiProviderList
        :loading="loadingProviders"
        :providers="providers"
        @select-provider="quickFill"
      />
    </div>

    <CustomApiMultiKeyPanel
      :parallel-info="parallelInfo"
      :show-multi-keys="showMultiKeys"
      :slot-list="slotList"
      :total-throughput="totalThroughput"
      :valid-slot-count="validSlotCount"
      @add-slot="addSlot"
      @remove-slot="removeSlot"
      @provider-change="onProviderChange"
      @save="saveCrossProviderConfig"
    />
  </div>
</template>

<script setup>
import CustomApiConnectionForm from "../components/custom-api/CustomApiConnectionForm.vue";
import CustomApiMultiKeyPanel from "../components/custom-api/CustomApiMultiKeyPanel.vue";
import CustomApiProviderList from "../components/custom-api/CustomApiProviderList.vue";
import { useCustomApiPage } from "../composables/useCustomApiPage";

const {
  addSlot,
  autoDetectProvider,
  config,
  detectedProvider,
  loadingProviders,
  onProviderChange,
  parallelInfo,
  providers,
  quickFill,
  removeSlot,
  saveConfig,
  saveCrossProviderConfig,
  selectModel,
  showKey,
  showMultiKeys,
  slotList,
  testConnection,
  testResult,
  testing,
  totalThroughput,
  updateConfigField,
  validSlotCount,
} = useCustomApiPage();
</script>

<style scoped>
.custom-api-page {
  animation: fadeIn 0.6s ease-in;
}

.api-config-container {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 20px;
  margin-top: 20px;
}

@media (max-width: 1200px) {
  .api-config-container {
    grid-template-columns: 1fr;
  }
}
</style>
