<template>
  <EditorPageFrame v-bind="frameProps" v-on="frameEvents">
    <EditorWorkspaceLayout v-bind="workspaceProps" v-on="workspaceEvents" />
  </EditorPageFrame>
</template>

<script setup>
import EditorPageFrame from "../components/editor/EditorPageFrame.vue";
import EditorWorkspaceLayout from "../components/editor/EditorWorkspaceLayout.vue";
import { useEditorPage } from "../composables/useEditorPage";

const { frameEvents, frameProps, workspaceEvents, workspaceProps } =
  useEditorPage();
</script>
