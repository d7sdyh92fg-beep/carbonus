# Architecture rules

- Driver-license downloads use the shared admin download control with fresh signed URLs from private storage and unchanged file bytes; never expose the bucket publicly or download a rendered thumbnail.
- Invoice remarks use the existing invoices.notes column and are rendered from stored invoice data during PDF regeneration, so manual remarks persist without changing reservation notes or totals.
- Reservation steps share ReservationDraftGuard so a URL cannot display or submit another car's saved draft.
- Booking regression checks use Vitest for rules and Python Playwright for the public flow; intercept all writes and payment/email requests so tests never create live bookings.
- Calendar continuation requires loaded car pricing and successful date checks; never substitute invented rental prices while loading.
