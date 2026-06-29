import { describe, expect, it } from "vitest";
import {
  createForeshadowPayload,
  urgentForeshadowsParams,
} from "../utils/novelForeshadows";

describe("novel foreshadow payload utils", () => {
  it("builds urgent query params and create payloads", () => {
    expect(urgentForeshadowsParams([{ id: 1 }, { id: 2 }])).toEqual({
      current_chapter: 2,
    });
    expect(
      createForeshadowPayload({
        novelId: 9,
        foreshadow: { description: "门牌倒置", importance: "high" },
      }),
    ).toEqual({
      novel_id: 9,
      description: "门牌倒置",
      importance: "high",
    });
  });
});
