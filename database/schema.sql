-- ================================================================
--  Virtual Smart Wallet — MySQL Database Schema
--  
--  HOW TO USE:
--    Option 1 (recommended): Run  python init_db.py
--    Option 2 (manual):      mysql -u root -p < database/schema.sql
-- ================================================================

CREATE DATABASE IF NOT EXISTS virtual_smart_wallet
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE virtual_smart_wallet;

-- ----------------------------------------------------------------
-- Table: users
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(80)  NOT NULL UNIQUE,
    email           VARCHAR(120) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    theme           VARCHAR(10)  NOT NULL DEFAULT 'light',
    notify_budget   TINYINT(1)   NOT NULL DEFAULT 1,
    notify_email    TINYINT(1)   NOT NULL DEFAULT 0,
    otp             VARCHAR(6)   DEFAULT NULL,
    otp_expiry      DATETIME     DEFAULT NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Table: accounts
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS accounts (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    user_id      INT          NOT NULL,
    name         VARCHAR(100) NOT NULL,
    account_type VARCHAR(50)  NOT NULL,   -- cash | bank | upi | credit | savings | wallet
    balance      DOUBLE       NOT NULL DEFAULT 0.0,
    currency     VARCHAR(10)  NOT NULL DEFAULT 'INR',
    color        VARCHAR(7)   NOT NULL DEFAULT '#4CAF50',
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Table: categories
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT          NOT NULL,
    name       VARCHAR(100) NOT NULL,
    cat_type   VARCHAR(20)  NOT NULL DEFAULT 'expense',  -- expense | income
    icon       VARCHAR(50)  NOT NULL DEFAULT '💰',
    color      VARCHAR(7)   NOT NULL DEFAULT '#FF5722',
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Table: incomes
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS incomes (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT          NOT NULL,
    account_id INT          DEFAULT NULL,
    amount     DOUBLE       NOT NULL,
    source     VARCHAR(200) NOT NULL,
    date       DATE         NOT NULL,
    notes      TEXT         DEFAULT NULL,
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)    REFERENCES users(id)    ON DELETE CASCADE,
    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Table: expenses
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS expenses (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          NOT NULL,
    account_id  INT          DEFAULT NULL,
    category_id INT          DEFAULT NULL,
    amount      DOUBLE       NOT NULL,
    description VARCHAR(200) NOT NULL,
    date        DATE         NOT NULL,
    notes       TEXT         DEFAULT NULL,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)     REFERENCES users(id)      ON DELETE CASCADE,
    FOREIGN KEY (account_id)  REFERENCES accounts(id)   ON DELETE SET NULL,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Table: budgets
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS budgets (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT    NOT NULL,
    category_id     INT    DEFAULT NULL,
    amount          DOUBLE NOT NULL,
    month           INT    NOT NULL,
    year            INT    NOT NULL,
    alert_threshold DOUBLE NOT NULL DEFAULT 80.0,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)     REFERENCES users(id)      ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Table: notifications
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT         NOT NULL,
    message    TEXT        NOT NULL,
    is_read    TINYINT(1)  NOT NULL DEFAULT 0,
    notif_type VARCHAR(30) NOT NULL DEFAULT 'info',   -- info | warning | danger
    created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------
-- Indexes for query performance
-- ----------------------------------------------------------------
CREATE INDEX idx_incomes_user_date   ON incomes       (user_id, date);
CREATE INDEX idx_expenses_user_date  ON expenses      (user_id, date);
CREATE INDEX idx_expenses_category   ON expenses      (category_id);
CREATE INDEX idx_budgets_user_month  ON budgets       (user_id, month, year);
CREATE INDEX idx_notifs_user         ON notifications (user_id, is_read);
CREATE INDEX idx_accounts_user       ON accounts      (user_id);
CREATE INDEX idx_categories_user     ON categories    (user_id);
