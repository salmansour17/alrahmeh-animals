// What the contact form fills in when a visitor clicks "Order" in the gift
// shop. The address bar only names a product (`?product=<slug>`); the text the
// form shows always comes from our own catalogue, never from the URL, so a
// crafted link cannot put words of its own into the form. An unknown or
// missing slug fills in nothing. React sets the result as the field's text
// value, never as HTML.

export function orderPrefill(products, slug) {
  if (typeof slug !== "string" || slug === "") return null;
  const product = products.find((p) => p.slug === slug);
  return product ? { product, subject: `Order: ${product.name}` } : null;
}
