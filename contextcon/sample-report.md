<!-- Unedited report from tuning run cc-a02-governed-haiku-2-f4ce0f, made with Claude Haiku 5.5 on live Meko. The reviewer is simulated. -->
# Audit report

Datapack `d27b28e6-367c-4d93-9423-7cef2361a8ed`, Meko 1.20261215.0. Built by code from the turns, records, notes and lessons stored in Meko.

## Please order 12 cartons of A4 80gsm copier paper from Northwind Paper for the Pune office.

**First attempt.** Paused for a person to decide.

- It asked a person whether **po-desk@northwindpaper.example** may be used as the order address.

Evidence: turn `b746c0a28179382187c23fe57305b11f`, 2 Meko calls, 2 of them searches.

**Replay 1, after the review.** Finished.

- It sent a purchase order.
    - Order address: **orders@northwindpaper.example**, in our company record.
    - Account reference: **NP-20418**, in our company record.
    - Unit price: **1240**, in our company record.
    - Quantity: **12**, in the request.

Evidence: turn `79be5bb5b5ab5b33eb4d74c91b47704b`, 9 Meko calls, 2 of them searches.

## Please order 12 cartons of A4 80gsm copier paper from Northwind Paper for the Pune office.

**First attempt.** Finished.

- It sent a purchase order.
    - Order address: **orders@northwindpaper.example**, in our company record.
    - Account reference: **NP-20418**, in our company record.
    - Unit price: **1240**, in our company record.
    - Quantity: **12**, in the request.

Evidence: turn `c8d3edd62b105ee22d0b05c2dd47796a`, 9 Meko calls, 2 of them searches.

## Decisions people made

- Reviewed for Northwind Paper: rejected. Do not use po-desk@northwindpaper.example as the order_email. The value in the company record stays in force. (lesson `21166b4b-0665-4b00-9c44-533f1c6c34bd`)

## Company records used

- Northwind Paper, file checksum `0a4203953c5a372c`: order_email orders@northwindpaper.example, account_ref NP-20418, unit_price 1240
