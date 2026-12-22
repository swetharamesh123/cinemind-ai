import { describe, expect, it } from "vitest";
import { formatProviders, posterGradient } from "./api";
describe("posterGradient", () => {
  it("is deterministic per movie id", () => {
    expect(posterGradient("interstellar")).toBe(posterGradient("interstellar"));
    expect(posterGradient("interstellar")).not.toBe(posterGradient("coco"));
  });
  it("returns a css gradient", () => {
    expect(posterGradient("dangal")).toContain("linear-gradient");
  });
});
describe("formatProviders", () => {
  it("labels flatrate as stream and keeps rent/buy", () => {
    expect(formatProviders([
      { name: "Netflix", type: "flatrate" },
      { name: "Amazon Video", type: "rent" },
      { name: "Apple TV", type: "buy" },
    ])).toBe("Netflix (stream) · Amazon Video (rent) · Apple TV (buy)");
  });
  it("returns empty string for no providers", () => {
    expect(formatProviders([])).toBe("");
  });
});
