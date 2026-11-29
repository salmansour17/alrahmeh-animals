// The staff Messages tab's small rules, kept apart from the page so they can
// be tested: how a topic is labelled, the "Shop orders" filter, and which
// catalogue product a shop order names.
//
// The filter works in the browser on the page of messages already loaded (the
// newest MESSAGES_PAGE_SIZE), because the enquiries service has no topic
// filter of its own; the page says so rather than pretending to search all.

export const MESSAGES_PAGE_SIZE = 50;

const TOPIC_LABELS = Object.freeze({
  volunteer: "Volunteer",
  question: "Question",
  shop_order: "Shop order",
  other: "Other",
});

export const SHOP_ORDER = "shop_order";

export const TOPIC_FILTERS = Object.freeze([
  Object.freeze({ value: "all", label: "All topics" }),
  Object.freeze({ value: SHOP_ORDER, label: "Shop orders" }),
]);

export function topicLabel(topic) {
  return Object.hasOwn(TOPIC_LABELS, topic) ? TOPIC_LABELS[topic] : "Message";
}

export function filterByTopic(messages, filter) {
  return filter === SHOP_ORDER ? messages.filter((m) => m.topic === SHOP_ORDER) : messages;
}

// A shop order's subject starts as "Order: <product name>" (the contact form
// fills it in from the catalogue); the visitor may have edited it, so an
// unmatched subject simply names no product.
export function orderedProduct(subject, products) {
  if (typeof subject !== "string") return null;
  const match = /^Order: (.+)$/.exec(subject.trim());
  if (!match) return null;
  const name = match[1].trim();
  return products.find((p) => p.name === name) ?? null;
}

export function emptyText(filter, handled) {
  const which = handled ? "handled" : "waiting";
  return filter === SHOP_ORDER
    ? `No shop orders among the ${MESSAGES_PAGE_SIZE} newest ${which} messages.`
    : `No ${which} messages.`;
}
