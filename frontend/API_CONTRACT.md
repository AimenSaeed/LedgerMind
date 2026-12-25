# LedgerMind API contract (proposal: Hassan aur Aimen ke saath confirm karein)

Base URL: `js/api.js` mein `CONFIG.BASE_URL`. Backend ready ho to `USE_MOCK: false`.
Frontend alag port par chale to backend mein CORS enable karna hoga.

| Method | Endpoint | Request | Response |
|---|---|---|---|
| GET | /invoices | - | [Invoice] |
| POST | /invoices/extract | multipart `file` | Invoice (id ke baghair) |
| POST | /invoices | Invoice | saved Invoice |
| GET | /transactions | - | [Transaction] |
| POST | /transactions | [Transaction] | saved rows |
| PATCH | /transactions/{id} | {"category"} | Transaction |
| GET | /reviews | - | {"reviewed":[alertId], "decisions":{invoiceId:"confirmed"/"rejected"}} |
| PATCH | /matches/{invoiceId} | {"decision"} | ok (JSON) |
| POST | /alerts/{alertId}/review | - | ok (JSON) |

Invoice: `{ "id", "invoice_number", "invoice_date":"YYYY-MM-DD", "supplier_name", "total_amount": number, "tax_amount": number, "payment_info" }`

Transaction: `{ "id", "date":"YYYY-MM-DD", "description", "amount": number (minus = expense), "category" }`

Note: abhi matching aur alerts `js/app.js` ke `analyse()` function mein demo rules se bante hain.
Jab Hassan ka matching engine tayyar ho, us function ko uske results se replace karna hoga
(maslan GET /matches aur GET /alerts).
