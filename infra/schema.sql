-- documents
CREATE TABLE IF NOT EXISTS docs (
  id uuid PRIMARY KEY,
  filename text NOT NULL,
  sha256 text NOT NULL,
  content_ref text NOT NULL,
  created_at timestamptz DEFAULT now()
);

-- snapshots
CREATE TABLE IF NOT EXISTS snapshots (
  id uuid PRIMARY KEY,
  jurisdiction text NOT NULL,
  reg_version text NOT NULL,
  as_of date NOT NULL,
  input_hashes jsonb NOT NULL,
  erb_hash text NOT NULL,
  results_hash text NOT NULL,
  outcomes jsonb NOT NULL,
  flags jsonb NOT NULL,
  reviewer jsonb,
  attestation jsonb,
  anchor jsonb,
  status text NOT NULL DEFAULT 'draft',
  created_at timestamptz DEFAULT now()
);

-- overrides (auditable)
CREATE TABLE IF NOT EXISTS overrides (
  id uuid PRIMARY KEY,
  snapshot_id uuid REFERENCES snapshots(id),
  obligation_id text NOT NULL,
  from_status text NOT NULL,
  to_status text NOT NULL,
  reason text NOT NULL,
  reviewer_name text NOT NULL,
  created_at timestamptz DEFAULT now()
);

