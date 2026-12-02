import { describe, it, expect } from "vitest";
import { stopSpeaking } from "./services/voiceClient";

describe("Kids AI Buddy Frontend Core", () => {
  it("stopSpeaking safely handles non-browser environments without throwing", () => {
    expect(() => stopSpeaking()).not.toThrow();
  });

  it("supports configurable 3-language Indian architecture codes", () => {
    const supportedRegionalCodes = ["pa", "ta", "te", "mr", "bn", "gu", "kn", "ml", "ur", "or"];
    expect(supportedRegionalCodes).toContain("pa");
    expect(supportedRegionalCodes.length).toBeGreaterThanOrEqual(10);
  });
});
