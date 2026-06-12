-- Uruchom w phpMyAdmin (XAMPP) lub: mysql -u root < scripts/init_mysql.sql
-- Tabele (users, assets, events, comparisons) tworzy SQLAlchemy przy starcie aplikacji.
CREATE DATABASE IF NOT EXISTS crypto
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
