-- ============================================================================
-- CivicAI Seed Data (seed.sql)
-- Departments & Realistic Demo Officers
-- ============================================================================

-- 1. Seed Core Departments
INSERT INTO departments (name, description, default_sla) VALUES
    ('Water Supply', 'Municipal water distribution, pipeline maintenance, leakages, and water contamination issues', 24),
    ('Roads & Infrastructure', 'Pothole repairs, road resurfacing, footpaths, bridges, and civil construction', 72),
    ('Sanitation & Waste Management', 'Garbage collection, illegal dumping, street sweeping, and landfill management', 48),
    ('Electricity & Power', 'Power outages, hazardous transformer issues, voltage fluctuations, and feeder maintenance', 24),
    ('Public Health & Safety', 'Vector control, epidemic prevention, public sanitation inspections, and food safety', 24),
    ('Drainage & Sewage', 'Clogged drains, sewage overflows, stormwater drainage maintenance, and manhole repairs', 48),
    ('Street Lighting', 'Non-functional streetlights, timer defects, broken poles, and dark-spot mitigation', 48),
    ('Parks & Environment', 'Public park maintenance, tree trimming, fallen tree removal, and green cover conservation', 96)
ON CONFLICT (name) DO UPDATE 
SET description = EXCLUDED.description,
    default_sla = EXCLUDED.default_sla;

-- 2. Seed Realistic Demo Officers
INSERT INTO officers (name, department, email, status) VALUES
    ('Rajesh Kumar', 'Water Supply', 'rajesh.kumar@civicai.gov.in', 'ACTIVE'),
    ('Ananya Sharma', 'Roads & Infrastructure', 'ananya.sharma@civicai.gov.in', 'ACTIVE'),
    ('Vikram Malhotra', 'Sanitation & Waste Management', 'vikram.malhotra@civicai.gov.in', 'ACTIVE'),
    ('Priya Sundaram', 'Electricity & Power', 'priya.sundaram@civicai.gov.in', 'ACTIVE'),
    ('Mohammad Tariq', 'Drainage & Sewage', 'mohammad.tariq@civicai.gov.in', 'ACTIVE'),
    ('Sunita Deshmukh', 'Public Health & Safety', 'sunita.deshmukh@civicai.gov.in', 'ACTIVE')
ON CONFLICT (email) DO UPDATE
SET name = EXCLUDED.name,
    department = EXCLUDED.department,
    status = EXCLUDED.status;
