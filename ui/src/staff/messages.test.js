import { describe, expect, it } from "vitest";
import { orderPrefill } from "../shop/order.js";
import { emptyText, filterByTopic, orderedProduct, SHOP_ORDER, topicLabel } from "./messages.js";

const PRODUCTS = [
  { slug: "cat-coffee-mug", name: "The Cat Coffee Mug", price: "15 JOD" },
  { slug: "canaan-paw-hoodie", name: "Canaan Paw Hoodie", price: "25 JOD" },
];

const MESSAGES = [
  { id: 1, topic: "question", subject: "Opening hours" },
  { id: 2, topic: SHOP_ORDER, subject: "Order: The Cat Coffee Mug" },
  { id: 3, topic: "volunteer", subject: "Volunteering" },
  { id: 4, topic: SHOP_ORDER, subject: "two hoodies please" },
];

describe("topic labels", () => {
  it("names every topic the service accepts", () => {
    expect(["volunteer", "question", "shop_order", "other"].map(topicLabel)).toEqual([
      "Volunteer",
      "Question",
      "Shop order",
      "Other",
    ]);
  });

  it("falls back for a topic it does not know, never echoing it", () => {
    expect(topicLabel("<img src=x>")).toBe("Message");
    expect(topicLabel("toString")).toBe("Message");
    expect(topicLabel(undefined)).toBe("Message");
  });
});

describe("the shop orders filter", () => {
  it("keeps only shop orders, in their order", () => {
    expect(filterByTopic(MESSAGES, SHOP_ORDER).map((m) => m.id)).toEqual([2, 4]);
  });

  it("keeps everything for all topics", () => {
    expect(filterByTopic(MESSAGES, "all")).toBe(MESSAGES);
  });

  it("says the filter only looked at the loaded page when it finds nothing", () => {
    expect(emptyText(SHOP_ORDER, false)).toBe("No shop orders among the 50 newest waiting messages.");
    expect(emptyText("all", true)).toBe("No handled messages.");
  });
});

describe("the product a shop order names", () => {
  it("finds a catalogue product from the subject the form filled in", () => {
    expect(orderedProduct("Order: The Cat Coffee Mug", PRODUCTS)?.price).toBe("15 JOD");
    expect(orderedProduct("  Order: Canaan Paw Hoodie  ", PRODUCTS)?.slug).toBe("canaan-paw-hoodie");
  });

  it("names no product for an edited or unknown subject", () => {
    expect(orderedProduct("two hoodies please", PRODUCTS)).toBeNull();
    expect(orderedProduct("Order: A Hoodie", PRODUCTS)).toBeNull();
    expect(orderedProduct(null, PRODUCTS)).toBeNull();
  });
});

describe("the contact form's order prefill", () => {
  it("fills in the subject from the catalogue for a known slug", () => {
    expect(orderPrefill(PRODUCTS, "cat-coffee-mug")).toEqual({
      product: PRODUCTS[0],
      subject: "Order: The Cat Coffee Mug",
    });
  });

  it("ignores anything that is not a catalogue slug", () => {
    for (const slug of ["", "unknown", "__proto__", "constructor", "<script>alert(1)</script>", "Cat Coffee Mug"]) {
      expect(orderPrefill(PRODUCTS, slug)).toBeNull();
    }
    expect(orderPrefill(PRODUCTS, null)).toBeNull();
    expect(orderPrefill(PRODUCTS, ["cat-coffee-mug"])).toBeNull();
  });
});
