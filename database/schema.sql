CREATE TABLE IF NOT EXISTS inventory(category TEXT PRIMARY KEY, available INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY, category TEXT, product TEXT,
 supplier TEXT, price INTEGER, stock INTEGER, days INTEGER, warranty INTEGER);
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, owner TEXT, conversation TEXT,
 question TEXT, created TEXT, status TEXT, payload TEXT);
CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, details TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY REFERENCES orders(id), body TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, owner TEXT, note TEXT);
