import { vi } from "vitest";

export class MockWebSocket {
  constructor(url) {
    this.url = url;
  }

  close() {}
}

export function mockGeneratorBrowserApis() {
  Object.defineProperty(globalThis.URL, "createObjectURL", {
    value: vi.fn(() => "blob:generator-export"),
    configurable: true,
  });
  Object.defineProperty(globalThis.URL, "revokeObjectURL", {
    value: vi.fn(),
    configurable: true,
  });
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
}
