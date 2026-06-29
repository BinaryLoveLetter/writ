/* eslint-disable no-console */
import axios from "../utils/axios";
import {
  appendFilesToFormData,
  appendSupportedDropFiles,
  errorDetail,
  multipartUploadOptions,
  referenceImportResponseData,
  uploadResultsFromResponse,
  uploadToastLevel,
  uploadToastMessage,
} from "../utils/referenceImport";
import { showToast } from "../utils/toast";

export function useReferenceUploadHandlers({
  actionBarRef,
  importing,
  refreshReferences,
  refreshStats,
  singleUploadResult,
  uploadResults,
}) {
  function triggerFileUpload() {
    actionBarRef?.value?.fileInput?.click?.();
  }

  async function handleFileUpload(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    importing.value = true;
    const formData = appendFilesToFormData(new FormData(), files);

    try {
      const response = await axios.post(
        "/references/batch-upload-txt",
        formData,
        multipartUploadOptions(),
      );
      const data = referenceImportResponseData(response);

      showToast(uploadToastMessage(data), uploadToastLevel(data));
      refreshReferences();
    } catch (error) {
      console.error("上传失败:", error);
      showToast("上传失败: " + errorDetail(error), "error");
    } finally {
      importing.value = false;
      event.target.value = "";
    }
  }

  async function handleBatchUpload(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    importing.value = true;
    uploadResults.value = [];

    const formData = appendFilesToFormData(new FormData(), files);

    try {
      const response = await axios.post(
        "/references/batch-upload-txt",
        formData,
        multipartUploadOptions(),
      );
      const data = referenceImportResponseData(response);

      uploadResults.value = uploadResultsFromResponse(response);
      showToast(uploadToastMessage(data), uploadToastLevel(data));
      refreshReferences();
    } catch (error) {
      console.error("上传失败:", error);
      showToast("上传失败", "error");
    } finally {
      importing.value = false;
      event.target.value = "";
    }
  }

  function handleDrop(event) {
    const files = event.dataTransfer?.files;
    if (!files || files.length === 0) return;

    const formData = appendSupportedDropFiles(new FormData(), files);

    if (!formData.has("files")) {
      showToast(
        "请上传支持的文件格式（txt/epub/pdf/mobi/azw3/html）",
        "warning",
      );
      return;
    }

    importing.value = true;
    uploadResults.value = [];

    axios
      .post("/references/batch-upload-txt", formData, multipartUploadOptions())
      .then((response) => {
        const data = referenceImportResponseData(response);
        uploadResults.value = uploadResultsFromResponse(response);
        showToast(uploadToastMessage(data), uploadToastLevel(data));
        refreshReferences();
      })
      .catch(() => {
        showToast("上传失败", "error");
      })
      .finally(() => {
        importing.value = false;
      });
  }

  async function handleSingleUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    importing.value = true;
    singleUploadResult.value = null;
    const formData = appendFilesToFormData(new FormData(), [file], "file");

    try {
      const response = await axios.post(
        "/references/upload-txt",
        formData,
        multipartUploadOptions({ timeout: 300000 }),
      );
      const data = referenceImportResponseData(response);
      singleUploadResult.value = data;
      showToast(uploadToastMessage(data), "success");
      refreshReferences();
      refreshStats();
    } catch (error) {
      showToast("上传失败: " + errorDetail(error), "error");
    } finally {
      importing.value = false;
      event.target.value = "";
    }
  }

  function handleSingleDrop(event) {
    const file = event.dataTransfer?.files?.[0];
    if (!file) return;

    importing.value = true;
    singleUploadResult.value = null;
    const formData = appendFilesToFormData(new FormData(), [file], "file");

    axios
      .post(
        "/references/upload-txt",
        formData,
        multipartUploadOptions({ timeout: 300000 }),
      )
      .then((response) => {
        const data = referenceImportResponseData(response);
        singleUploadResult.value = data;
        showToast(uploadToastMessage(data), "success");
        refreshReferences();
        refreshStats();
      })
      .catch((error) => {
        showToast("上传失败: " + errorDetail(error), "error");
      })
      .finally(() => {
        importing.value = false;
      });
  }

  return {
    handleBatchUpload,
    handleDrop,
    handleFileUpload,
    handleSingleDrop,
    handleSingleUpload,
    triggerFileUpload,
  };
}
