import { reactive } from "vue";

const state = reactive({
  visible: false,
  title: "确认操作",
  message: "",
  confirmText: "确认",
  cancelText: "取消",
  type: "warning",
  resolve: null,
});

export function useConfirm() {
  function confirm(message, options = {}) {
    return new Promise((resolve) => {
      state.visible = true;
      state.title = options.title || "确认操作";
      state.message = message;
      state.confirmText = options.confirmText || "确认";
      state.cancelText = options.cancelText || "取消";
      state.type = options.type || "warning";
      state.resolve = resolve;
    });
  }

  function handleConfirm() {
    state.visible = false;
    if (state.resolve) {
      state.resolve(true);
      state.resolve = null;
    }
  }

  function handleCancel() {
    state.visible = false;
    if (state.resolve) {
      state.resolve(false);
      state.resolve = null;
    }
  }

  return { confirmState: state, confirm, handleConfirm, handleCancel };
}
