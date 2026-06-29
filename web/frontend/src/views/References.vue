<template>
  <ReferencePageShell
    ref="pageShellRef"
    :dialog-events="dialogEvents"
    :dialog-props="dialogProps"
    :library-events="libraryEvents"
    :library-props="libraryProps"
  />
</template>

<script setup>
import ReferencePageShell from "../components/references/ReferencePageShell.vue";
import { useReferencesPage } from "../composables/useReferencesPage";

const { dialogEvents, dialogProps, libraryEvents, libraryProps, pageShellRef } =
  useReferencesPage();
</script>
