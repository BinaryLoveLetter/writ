import { describe, it, expect, beforeEach } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import { useToastStore } from "../stores/toast";

describe("Toast Store", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("should add toast with show()", () => {
    const store = useToastStore();
    store.show("test message", "info");
    expect(store.toasts.length).toBe(1);
    expect(store.toasts[0].message).toBe("test message");
    expect(store.toasts[0].type).toBe("info");
  });

  it("should remove toast by id", () => {
    const store = useToastStore();
    store.show("msg1", "info");
    store.show("msg2", "error");
    const id = store.toasts[0].id;
    store.remove(id);
    expect(store.toasts.length).toBe(1);
    expect(store.toasts[0].message).toBe("msg2");
  });

  it("should create success/error/warning/info shortcuts", () => {
    const store = useToastStore();
    store.success("ok");
    store.error("fail");
    store.warning("warn");
    store.info("info");
    expect(store.toasts.length).toBe(4);
    expect(store.toasts[0].type).toBe("success");
    expect(store.toasts[1].type).toBe("error");
    expect(store.toasts[2].type).toBe("warning");
    expect(store.toasts[3].type).toBe("info");
  });
});
