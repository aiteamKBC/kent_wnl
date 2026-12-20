# Customer order tracking

The navbar package icon opens `/ar/orders` or `/en/orders`. Below 380px, the entry is in the mobile navigation menu. The shopping bag remains the cart.

The page uses the existing `kent-my-orders` browser store (last 10 orders). Checkout already remembers confirmed orders before payment redirects, and opening a valid order status link remembers it on another browser. This is guest tracking, not an account-wide order history. Orders are fetched through the existing signed status endpoint; active orders refresh every 30 seconds while the page is visible.

Staff update fulfillment in the existing Orders admin: New → Processing → Shipped (with courier) → Out for delivery → Delivered. These are staff-reported statuses, not a live courier integration. Cancelled orders retain their cancellation presentation. The new `IN_TRANSIT` state is not cancellable by customers, consistent with shipped orders.

Delivered order details offer a rating and optional comment through the existing reviews endpoint. Feedback is linked using the order reference and token and is not automatically published. The status endpoint reports whether an order already has a review so the form stays acknowledged on later visits.

Deployment: apply `python manage.py migrate` for orders migration `0005_order_in_transit`, deploy the backend, and build/deploy the frontend. No production migration or deployment was performed in this change.

Crystal products currently use an enquiry-only detail page; they do not pass through checkout and do not create purchase orders. This change tracks purchases created by the existing checkout and does not turn enquiries into purchases.

Validation: frontend production build and targeted ESLint; 17 Django status/cancellation/review tests on an isolated in-memory database; migration consistency check; browser checks with mocked order APIs for empty/saved orders, five stages, Arabic/English, both themes, mobile navigation, and delivered-order review submission.
