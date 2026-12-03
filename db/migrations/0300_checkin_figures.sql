-- Issue #300 (auditor-7): a finished check-in keeps the month's headline totals it was finished on, so a later upload or rebuild
-- that changes them is shown as a restatement ("restated since the check-in", before and after) rather than passing silently.
--   figures: {"income", "spend", "debt", "net"} from the monthly dataset at the moment Done was pressed (nominal dollars);
--            NULL on check-ins finished before this column existed, which then show no restatement note rather than a false alarm
ALTER TABLE checkins ADD COLUMN IF NOT EXISTS figures JSONB;
