-- 001 — Declared VAT column and timestamp fix
-- Applied to data/pulp-fiction-v2.db (synthetic data).

-- 1. Declared VAT as reported to the tax authority.
--    Simulated incident: during summer 2024-25 (Dec 2024 - Mar 2025) the card
--    payment flow (credit and debit) recorded VAT twice. Cash was never affected.
ALTER TABLE boletas ADD COLUMN iva_declarado INTEGER;

UPDATE boletas
SET iva_declarado = CASE
    WHEN tipo_pago IN ('Credito', 'Debito')
         AND fecha BETWEEN '2024-12-01' AND '2025-03-31'
    THEN iva * 2
    ELSE iva
END;

-- 2. Invalid timestamps: 165 rows had minute "60" (e.g. 16:60).
UPDATE boletas
SET hora = substr(hora, 1, 3) || '59'
WHERE substr(hora, 4, 2) = '60';
