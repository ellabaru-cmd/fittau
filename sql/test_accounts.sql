-- =====================================================================
-- FITTAU - test accounts with known passwords (task A8)
-- Run order: schema.sql, fixed_slots.sql, seed.sql, then this file
-- Password for all the accounts in this file: see README (section: test accounts)
-- =====================================================================
USE fittau;

UPDATE manager SET password_hash = 'pbkdf2:sha256:1000000$WZNO1SfsGBt4OeDZ$95811e1128b4f5caa45b883cc07b2600a2e0e57219a9d00100a2367fb02b6782' WHERE email = 'manager1@fittau.test';
UPDATE trainee SET password_hash = 'pbkdf2:sha256:1000000$xAqf7gYiwXd83Hji$60ed0c037496daf87dbf1990449798ba1b9eee666522b569813fe90980140fbd' WHERE email = 'ori.shapira2@fittau.test';
UPDATE trainee SET password_hash = 'pbkdf2:sha256:1000000$5EBrK8Onl6EqOFdv$dca3879230b7e84d9bfb16b40a2c3d3ca9bf0a199857dfe01822349506d2b08e' WHERE email = 'omer.friedman3@fittau.test';

-- Manager account for the course TA
INSERT INTO manager (id_number, full_name, phone, birth_date, email, password_hash)
VALUES ('300000015', 'ערן טשצ''שמה', '0500000002', '1995-01-01', 'eran@fittau.test', 'pbkdf2:sha256:1000000$3ExumNM5OTxglo3A$5b4672f28fb892c6710f3338e5f66fb66bb4831435e9d833e8d4a6bc9a12cf6a');
