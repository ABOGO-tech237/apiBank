-- Script d'initialisation de la base APIBank
-- Crée tous les ENUMs et tables pour PostgreSQL 16

-- ENUMs pour User
CREATE TYPE user_role AS ENUM ('client', 'admin', 'agent');
CREATE TYPE user_status AS ENUM ('active', 'suspended', 'pending', 'closed');

-- ENUMs pour BankAccount
CREATE TYPE account_type AS ENUM ('epargne', 'courant', 'entreprise');
CREATE TYPE account_status AS ENUM ('active', 'frozen', 'closed');

-- ENUMs pour Transaction
CREATE TYPE transaction_type AS ENUM ('depot', 'retrait', 'virement', 'frais');
CREATE TYPE transaction_status_enum AS ENUM ('pending', 'completed', 'failed', 'cancelled');

-- Table users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role user_role NOT NULL DEFAULT 'client',
    status user_status NOT NULL DEFAULT 'pending',
    is_email_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_phone_verified BOOLEAN NOT NULL DEFAULT FALSE,
    national_id VARCHAR(64) NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone);

-- Table bank_accounts
CREATE TABLE bank_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_number VARCHAR(14) NOT NULL UNIQUE,
    account_type account_type NOT NULL,
    balance_centimes BIGINT NOT NULL DEFAULT 0,
    currency VARCHAR(8) NOT NULL DEFAULT 'XAF',
    status account_status NOT NULL DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_bank_accounts_user_id ON bank_accounts(user_id);
CREATE INDEX idx_bank_accounts_account_number ON bank_accounts(account_number);

-- Table transactions
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reference VARCHAR(40) NOT NULL UNIQUE,
    from_account_id UUID NULL REFERENCES bank_accounts(id) ON DELETE SET NULL,
    to_account_id UUID NULL REFERENCES bank_accounts(id) ON DELETE SET NULL,
    amount_centimes BIGINT NOT NULL,
    transaction_type transaction_type NOT NULL,
    status transaction_status_enum NOT NULL DEFAULT 'pending',
    description VARCHAR(512) NULL,
    fee_centimes BIGINT NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    executed_at TIMESTAMP WITH TIME ZONE NULL
);

CREATE INDEX idx_transactions_from_account_id ON transactions(from_account_id);
CREATE INDEX idx_transactions_to_account_id ON transactions(to_account_id);
CREATE INDEX idx_transactions_reference ON transactions(reference);
CREATE INDEX idx_transactions_created_at ON transactions(created_at);

-- Table alembic_version (pour tracker les migrations)
CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL PRIMARY KEY
);

INSERT INTO alembic_version (version_num) VALUES ('001_initial_schema');
