# Evidence: Stripe test mode on the deployed site (2026-11-29)

Card donations switched on in the deployed system, in Stripe **test mode**
only. No live key was used: the donations service refuses an `sk_live_` key
(`services/donations/app.py`).

## What was set up

- In the Stripe dashboard (test mode), an event destination: events from my
  account, Snapshot payload, only `checkout.session.completed`, destination
  type Webhook endpoint, pointing at the donations service's
  `/api/donations/stripe/webhook`.
- Two GitHub Actions secrets, `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`,
  set on 2026-11-29 at 00:25 UTC (`gh secret list` shows the dates, never the
  values).
- The last deploy had run before the secrets existed, so it was re-run:
  [CD run 46204740752](https://github.com/salmansour17/alrahmeh-animals/actions/runs/46204740752),
  attempt 2, green. Terraform passes the two keys to the donations Container
  App as Container Apps secrets, and only when both are set
  (`infra/container_apps.tf`).

## What it shows

| Check | Before | After |
|---|---|---|
| `POST /api/donations/checkout` with an empty body | 503 by design while either key is missing (`services/donations/app.py`; not captured on the live site) | 400 `missing field(s): amount_jod, purpose`, checked on 2026-11-29: the service now checks input |
| Total raised on the homepage | 90.000 JOD (`../2026-11-27-migration-003/after-donation-impact.json`) | 99.997 JOD (`homepage-counters-after-payment.png`) |

One test payment, made through the deployed site with Stripe's test card,
returned to the thank-you page (`thank-you-page.png`, page
`/donate/thanks`, 2026-11-29 about 00:39 UTC). Stripe's webhook then reached
the donations service, which recorded one ledger row: the total rose by
9.997 JOD (a USD charge converted at the fixed 709 fils per dollar peg,
ADR-5).

Both screenshots are cropped to the page: the browser's tabs and the taskbar
are left out.

## Stripe's side: the webhook delivery

- `stripe-webhook-delivery-200.png`: Stripe's "Deliveries to webhook
  endpoints" for a `checkout.session.completed` event: **200 OK** from the
  donations service's address on Azure, at 2026-11-29 00:41:52 UTC.
- `stripe-event-second-payment.png`: that event (`evt_1UgwBeBVlGEfblxZSB6rOX1m`,
  origin 00:41:52 UTC, `amount_subtotal` 7052, so USD 70.52).

That event is a **second** test payment, two minutes after the one above (the
thank-you page and the 99.997 JOD homepage are from about 00:39 UTC). Its
screenshots show the webhook reaching the deployed service and being
accepted; what it added to the ledger was not captured here, and the live
ledger was not queried for it.

A reversal in the ledger is a ledger entry only: it does not refund anything
at Stripe.
