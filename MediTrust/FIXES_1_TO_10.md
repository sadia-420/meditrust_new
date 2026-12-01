# Fixes 1-10

| Original problem | Implemented change |
| --- | --- |
| 1. No camera scanner | Real local QR decoder, camera start/stop/restart, camera selection, image upload and serial fallback. |
| 2. Logo only reloads | Partner landing page is the permanent home for guests and signed-in users. Logo always links there. |
| 3. Shared login screen | Separate manufacturer, pharmacy and administrator portals; selected role is validated by the server and dashboards remain role restricted. |
| 4. Localhost QR links | Reachable configurable QR origin; per-session QR-sheet address and environment setting; same-Wi-Fi and HTTPS instructions. The ZIP cannot provision a public host. |
| 5. Broken carton scan route | Scanner recognises actual medicine and carton routes and preserves signatures; safe local routing and wrong-code explanations. |
| 6. Expired medicine can be sold | Sale form and backend sale operation reject expired stock. Transfers and delivery receipt reject it too. |
| 7. No recall system | Manufacturer/admin recall form, mandatory reason, actor/time, public recall status, blocked sale/transfer/receipt. |
| 8. No signed integrity checks | Server-side HMAC-SHA256 signatures bind immutable batch and unit metadata. Changed QR signatures and stored metadata produce explicit failures. |
| 9. Copied valid code accepted normally | Reuse across public browser sessions is flagged; operational scans are exempt. This detects a reuse signal, not physical counterfeiting. Read the README's limits. |
| 10. Misleading fake/sold status | Distinct factual status messages; registration, sale and reuse no longer imply proof of physical authenticity or counterfeiting. |

The partner frontend's additional visible medicine, account-approval and sale-history screens were connected to real data as supporting integration. Other requested improvements can continue from this version.
