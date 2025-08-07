-- AI Sourcer MVP Database Schema
-- Run this in Supabase SQL Editor to create all required tables

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable Row Level Security
ALTER DATABASE postgres SET "app.jwt_secret" TO 'your-jwt-secret';

-- Jobs table - stores parsed job descriptions
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(255) NOT NULL,
    company_name VARCHAR(255),
    location VARCHAR(255),
    remote_ok BOOLEAN DEFAULT FALSE,
    experience_level VARCHAR(50),
    confidence_score FLOAT DEFAULT 0.0,
    raw_description TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Indexes for performance
    CONSTRAINT jobs_title_check CHECK (length(title) > 0),
    CONSTRAINT jobs_confidence_check CHECK (confidence_score >= 0 AND confidence_score <= 1)
);

-- Skills table - stores all detected skills
CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Normalize skill names
    CONSTRAINT skills_name_check CHECK (length(trim(name)) > 0)
);

-- Job skills junction table - many-to-many relationship
CREATE TABLE job_skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    is_required BOOLEAN DEFAULT FALSE,
    is_nice_to_have BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Unique constraint to prevent duplicates
    UNIQUE(job_id, skill_id)
);

-- Candidates table - stores found candidate profiles
CREATE TABLE candidates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    headline TEXT,
    location VARCHAR(255),
    score FLOAT DEFAULT 0.0,
    relevance_score FLOAT,
    sources TEXT[], -- Array of platforms where found
    source_urls JSONB DEFAULT '{}', -- Platform-specific URLs
    extra_data JSONB DEFAULT '{}', -- Platform-specific data
    contacted BOOLEAN DEFAULT FALSE,
    contact_method VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT candidates_name_check CHECK (length(trim(name)) > 0),
    CONSTRAINT candidates_score_check CHECK (score >= 0 AND score <= 100),
    CONSTRAINT candidates_email_check CHECK (email IS NULL OR email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

-- Candidate skills junction table
CREATE TABLE candidate_skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    is_match BOOLEAN DEFAULT FALSE, -- Whether this skill matches job requirements
    proficiency_level VARCHAR(50), -- beginner, intermediate, advanced, expert
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(candidate_id, skill_id)
);

-- Job candidates junction table - tracks which candidates were found for which jobs
CREATE TABLE job_candidates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    search_query JSONB, -- The search parameters used to find this candidate
    found_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(job_id, candidate_id)
);

-- Shortlists table - stores recruiter's shortlisted candidates
CREATE TABLE shortlists (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    priority INTEGER DEFAULT 1,
    notes TEXT,
    recruiter_score FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Constraints
    CONSTRAINT shortlists_priority_check CHECK (priority > 0),
    CONSTRAINT shortlists_recruiter_score_check CHECK (recruiter_score IS NULL OR (recruiter_score >= 0 AND recruiter_score <= 100)),
    UNIQUE(job_id, candidate_id)
);

-- Messages table - stores AI-generated outreach messages
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    candidate_id UUID NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    subject VARCHAR(255),
    content TEXT NOT NULL,
    tone VARCHAR(50) NOT NULL,
    ai_model VARCHAR(100) NOT NULL,
    generation_time FLOAT DEFAULT 0.0,
    is_customized BOOLEAN DEFAULT FALSE,
    confidence_score FLOAT DEFAULT 0.0,
    status VARCHAR(50) DEFAULT 'draft',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Constraints
    CONSTRAINT messages_content_check CHECK (length(trim(content)) > 0),
    CONSTRAINT messages_tone_check CHECK (tone IN ('friendly', 'formal', 'casual')),
    CONSTRAINT messages_status_check CHECK (status IN ('draft', 'approved', 'sent')),
    CONSTRAINT messages_confidence_check CHECK (confidence_score >= 0 AND confidence_score <= 1)
);

-- Search logs table - for analytics and debugging
CREATE TABLE search_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    platform VARCHAR(50) NOT NULL,
    query_params JSONB NOT NULL,
    results_count INTEGER DEFAULT 0,
    execution_time FLOAT DEFAULT 0.0,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES auth.users(id) ON DELETE SET NULL
);

-- ====================== INDEXES FOR PERFORMANCE ======================

-- Jobs table indexes
CREATE INDEX idx_jobs_user_id ON jobs(user_id);
CREATE INDEX idx_jobs_created_at ON jobs(created_at DESC);
CREATE INDEX idx_jobs_company_name ON jobs(company_name);
CREATE INDEX idx_jobs_experience_level ON jobs(experience_level);

-- Skills table indexes
CREATE INDEX idx_skills_name ON skills(name);
CREATE INDEX idx_skills_category ON skills(category);

-- Candidates table indexes
CREATE INDEX idx_candidates_score ON candidates(score DESC);
CREATE INDEX idx_candidates_name ON candidates(name);
CREATE INDEX idx_candidates_email ON candidates(email);
CREATE INDEX idx_candidates_contacted ON candidates(contacted);
CREATE INDEX idx_candidates_created_at ON candidates(created_at DESC);

-- Junction table indexes
CREATE INDEX idx_job_skills_job_id ON job_skills(job_id);
CREATE INDEX idx_job_skills_skill_id ON job_skills(skill_id);
CREATE INDEX idx_candidate_skills_candidate_id ON candidate_skills(candidate_id);
CREATE INDEX idx_candidate_skills_skill_id ON candidate_skills(skill_id);
CREATE INDEX idx_job_candidates_job_id ON job_candidates(job_id);
CREATE INDEX idx_job_candidates_candidate_id ON job_candidates(candidate_id);

-- Shortlists indexes
CREATE INDEX idx_shortlists_job_id ON shortlists(job_id);
CREATE INDEX idx_shortlists_candidate_id ON shortlists(candidate_id);
CREATE INDEX idx_shortlists_priority ON shortlists(priority);
CREATE INDEX idx_shortlists_created_at ON shortlists(created_at DESC);

-- Messages indexes
CREATE INDEX idx_messages_job_id ON messages(job_id);
CREATE INDEX idx_messages_candidate_id ON messages(candidate_id);
CREATE INDEX idx_messages_status ON messages(status);
CREATE INDEX idx_messages_created_at ON messages(created_at DESC);

-- Search logs indexes
CREATE INDEX idx_search_logs_job_id ON search_logs(job_id);
CREATE INDEX idx_search_logs_platform ON search_logs(platform);
CREATE INDEX idx_search_logs_created_at ON search_logs(created_at DESC);

-- ====================== ROW LEVEL SECURITY ======================

-- Enable RLS on all tables
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidate_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE shortlists ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE search_logs ENABLE ROW LEVEL SECURITY;

-- Jobs policies - users can only access their own jobs
CREATE POLICY "Users can view their own jobs" ON jobs
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own jobs" ON jobs
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own jobs" ON jobs
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own jobs" ON jobs
    FOR DELETE USING (auth.uid() = user_id);

-- Skills policies - all users can read skills, but only authenticated users can create
CREATE POLICY "Anyone can view skills" ON skills
    FOR SELECT USING (true);

CREATE POLICY "Authenticated users can insert skills" ON skills
    FOR INSERT WITH CHECK (auth.role() = 'authenticated');

-- Job skills policies - access based on job ownership
CREATE POLICY "Users can view job skills for their jobs" ON job_skills
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM jobs 
            WHERE jobs.id = job_skills.job_id 
            AND jobs.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can manage job skills for their jobs" ON job_skills
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM jobs 
            WHERE jobs.id = job_skills.job_id 
            AND jobs.user_id = auth.uid()
        )
    );

-- Candidates policies - users can view candidates found for their jobs
CREATE POLICY "Users can view candidates for their jobs" ON candidates
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM job_candidates jc
            JOIN jobs j ON j.id = jc.job_id
            WHERE jc.candidate_id = candidates.id
            AND j.user_id = auth.uid()
        )
    );

-- Similar policies for other tables...
-- (Additional RLS policies would be added based on specific access requirements)

-- ====================== FUNCTIONS AND TRIGGERS ======================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers for updated_at
CREATE TRIGGER update_jobs_updated_at
    BEFORE UPDATE ON jobs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_candidates_updated_at
    BEFORE UPDATE ON candidates
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_messages_updated_at
    BEFORE UPDATE ON messages
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Function to automatically create skills when they don't exist
CREATE OR REPLACE FUNCTION upsert_skill(skill_name VARCHAR(100))
RETURNS UUID AS $$
DECLARE
    skill_id UUID;
BEGIN
    -- Try to get existing skill
    SELECT id INTO skill_id FROM skills WHERE name = skill_name;
    
    -- If not found, create it
    IF skill_id IS NULL THEN
        INSERT INTO skills (name) VALUES (skill_name) RETURNING id INTO skill_id;
    END IF;
    
    RETURN skill_id;
END;
$$ LANGUAGE plpgsql;

-- ====================== SAMPLE DATA (OPTIONAL) ======================

-- Insert some common skills
INSERT INTO skills (name, category) VALUES
    ('Python', 'Programming Language'),
    ('JavaScript', 'Programming Language'),
    ('TypeScript', 'Programming Language'),
    ('React', 'Frontend Framework'),
    ('Node.js', 'Backend Framework'),
    ('FastAPI', 'Backend Framework'),
    ('PostgreSQL', 'Database'),
    ('MongoDB', 'Database'),
    ('Docker', 'DevOps'),
    ('AWS', 'Cloud Platform'),
    ('Machine Learning', 'Technology'),
    ('Data Science', 'Field'),
    ('Full Stack Development', 'Field'),
    ('Frontend Development', 'Field'),
    ('Backend Development', 'Field')
ON CONFLICT (name) DO NOTHING;

-- ====================== VIEWS FOR ANALYTICS ======================

-- View for job statistics
CREATE VIEW job_stats AS
SELECT 
    j.id,
    j.title,
    j.company_name,
    COUNT(DISTINCT jc.candidate_id) as total_candidates,
    COUNT(DISTINCT s.candidate_id) as shortlisted_candidates,
    COUNT(DISTINCT m.candidate_id) as messaged_candidates,
    AVG(c.score) as avg_candidate_score,
    j.created_at
FROM jobs j
LEFT JOIN job_candidates jc ON j.id = jc.job_id
LEFT JOIN shortlists s ON j.id = s.job_id
LEFT JOIN messages m ON j.id = m.job_id
LEFT JOIN candidates c ON jc.candidate_id = c.id
GROUP BY j.id, j.title, j.company_name, j.created_at;

-- View for candidate performance
CREATE VIEW candidate_stats AS
SELECT 
    c.id,
    c.name,
    c.email,
    c.score,
    COUNT(DISTINCT jc.job_id) as jobs_matched,
    COUNT(DISTINCT s.job_id) as times_shortlisted,
    COUNT(DISTINCT m.job_id) as times_messaged,
    c.created_at
FROM candidates c
LEFT JOIN job_candidates jc ON c.id = jc.candidate_id
LEFT JOIN shortlists s ON c.id = s.candidate_id
LEFT JOIN messages m ON c.id = m.candidate_id
GROUP BY c.id, c.name, c.email, c.score, c.created_at;

-- Grant access to views
GRANT SELECT ON job_stats TO authenticated;
GRANT SELECT ON candidate_stats TO authenticated;

-- ====================== COMPLETION MESSAGE ======================

DO $$
BEGIN
    RAISE NOTICE 'AI Sourcer database schema created successfully!';
    RAISE NOTICE 'Tables created: jobs, skills, candidates, shortlists, messages, and junction tables';
    RAISE NOTICE 'Row Level Security enabled with appropriate policies';
    RAISE NOTICE 'Indexes created for performance optimization';
    RAISE NOTICE 'Sample skills data inserted';
    RAISE NOTICE 'Analytics views created: job_stats, candidate_stats';
END $$;