-- Experiment Registry schema and seed data (LinuxForge lab).
CREATE DATABASE registry CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE registry;
CREATE TABLE experiments (
    id CHAR(7) PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    category VARCHAR(20) NOT NULL,
    env_class CHAR(1) NOT NULL
);
CREATE TABLE runs (
    run_id VARCHAR(48) PRIMARY KEY,
    experiment_id CHAR(7) NOT NULL,
    status VARCHAR(5) NOT NULL,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments (id)
);
INSERT INTO experiments (id, name, category, env_class) VALUES
    ('EXP-001', 'Linux distribution detection', 'system', 'A'),
    ('EXP-009', 'File permissions', 'filesystem', 'A'),
    ('EXP-013', 'File ACLs', 'filesystem', 'B'),
    ('EXP-028', 'TCP/IP connectivity', 'network', 'B'),
    ('EXP-029', 'DNS resolution', 'network', 'B'),
    ('EXP-033', 'SSH connectivity', 'network', 'B'),
    ('EXP-034', 'Apache HTTP', 'services', 'B'),
    ('EXP-035', 'LAMP over HTTPS', 'services', 'B');
