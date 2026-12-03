-- Issue #300 (eng-backend-1): a narrower token scope for agents. `mcp` reads /mcp and, at /api/datasets and /api/dataset/{name},
-- only the datasets MCP serves, as MCP serves them (no account names); `mcp+review` can also save month-close reviews through MCP.
-- `read` and `read+review` are unchanged. Existing rows keep their scope; only the allowed values grow.
ALTER TABLE api_tokens DROP CONSTRAINT IF EXISTS api_tokens_scope_check;
ALTER TABLE api_tokens ADD CONSTRAINT api_tokens_scope_check CHECK (scope IN ('read', 'read+review', 'mcp', 'mcp+review'));
