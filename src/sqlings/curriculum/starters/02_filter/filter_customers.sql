-- FIX: Return id and name for customers in Poland (country = 'PL').
-- Row order does not matter.
-- Schema: customers(id INTEGER PRIMARY KEY, name VARCHAR NOT NULL, country VARCHAR)
-- TODO: This query runs, but selects the wrong customers. Fix its condition.
SELECT id, name
FROM customers
WHERE country != 'PL';
