INSERT INTO asset_types (id, code, name) VALUES
  (1, 'GOLD', 'Gold Coins'),
  (2, 'DIAMONDS', 'Diamonds'),
  (3, 'POINTS', 'Loyalty Points')
ON CONFLICT (id) DO NOTHING;

SELECT setval('asset_types_id_seq', (SELECT COALESCE(MAX(id), 1) FROM asset_types));

INSERT INTO accounts (owner_type, owner_id, asset_type_id) VALUES
  ('system', 'treasury', 1),
  ('system', 'treasury', 2),
  ('system', 'treasury', 3),
  ('user', 'user1', 1),
  ('user', 'user2', 1)
ON CONFLICT (owner_type, owner_id, asset_type_id) DO NOTHING;

INSERT INTO ledger_transactions (type, idempotency_key_id) VALUES
  ('bonus', NULL),
  ('bonus', NULL);

INSERT INTO ledger_entries (transaction_id, account_id, amount)
SELECT 1, id, -100 FROM accounts WHERE owner_type = 'system' AND owner_id = 'treasury' AND asset_type_id = 1
UNION ALL
SELECT 1, id, 100 FROM accounts WHERE owner_type = 'user' AND owner_id = 'user1' AND asset_type_id = 1
UNION ALL
SELECT 2, id, -50 FROM accounts WHERE owner_type = 'system' AND owner_id = 'treasury' AND asset_type_id = 1
UNION ALL
SELECT 2, id, 50 FROM accounts WHERE owner_type = 'user' AND owner_id = 'user2' AND asset_type_id = 1;

SELECT setval('ledger_transactions_id_seq', (SELECT COALESCE(MAX(id), 1) FROM ledger_transactions));
SELECT setval('ledger_entries_id_seq', (SELECT COALESCE(MAX(id), 1) FROM ledger_entries));
SELECT setval('accounts_id_seq', (SELECT COALESCE(MAX(id), 1) FROM accounts));
