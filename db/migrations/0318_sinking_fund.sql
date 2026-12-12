-- Issue #318: a canonical item can be marked a sinking fund (car repairs, a little set aside each month and spent in a spike).
-- The item trend then judges it on accrual (what goes in against what it costs over time), not on one month's spend. false for
-- every existing item: nothing changes until the household marks one. An item a yearly bill names as its fund counts as one anyway.
ALTER TABLE canonical_items ADD COLUMN IF NOT EXISTS fund BOOLEAN NOT NULL DEFAULT false;

-- the mapping view gains the column at its end (CREATE OR REPLACE VIEW may only append)
CREATE OR REPLACE VIEW mapping_rows AS
SELECT m.item, m.canonical_item, c.category, m.flow, m.note, m.updated_at, c.debt_type, c.fund
FROM item_mapping m JOIN canonical_items c ON c.name = m.canonical_item;
