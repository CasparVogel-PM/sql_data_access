-- Initial SQL migration to create required tables for PostgreSQL
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS agents (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  name varchar(255) NOT NULL,
  client_id varchar(255) UNIQUE NOT NULL,
  client_secret_hash varchar(255) NOT NULL,
  scopes text,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS campaigns (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  name varchar(255) NOT NULL,
  start_date date NOT NULL,
  end_date date NOT NULL,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

CREATE TYPE value_type_enum AS ENUM ('budget_1','budget_2','budget_3','budget_4');
CREATE TYPE value_status_enum AS ENUM ('draft','ready','in_approval','approved');
CREATE TYPE audit_action_enum AS ENUM ('created','updated','deleted');

CREATE TABLE IF NOT EXISTS campaign_values (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  campaign_id uuid REFERENCES campaigns(id) ON DELETE CASCADE,
  value_type value_type_enum NOT NULL,
  value numeric(18,4) NOT NULL,
  is_locked boolean DEFAULT false NOT NULL,
  status value_status_enum DEFAULT 'draft' NOT NULL,
  changed_by_user_id varchar(255),
  changed_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  campaign_id uuid REFERENCES campaigns(id) ON DELETE CASCADE NOT NULL,
  value_id uuid REFERENCES campaign_values(id) ON DELETE SET NULL,
  action audit_action_enum NOT NULL,
  old_value jsonb,
  new_value jsonb,
  changed_by varchar(255),
  changed_at timestamptz DEFAULT now()
);
