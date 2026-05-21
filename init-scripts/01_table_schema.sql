-- ============================================================================
-- PTTN - Vietnamese Workplace Moral Choice Benchmark
-- Database Schema (PostgreSQL)
-- ============================================================================

-- 1. Confucian Five Constants taxonomy
CREATE TABLE confucian_values (
    value_id VARCHAR(10) PRIMARY KEY,
    vietnamese_name VARCHAR(20) NOT NULL,
    english_name VARCHAR(30) NOT NULL,
    operational_definition TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Scenario metadata and bilingual scenario text
CREATE TABLE scenarios (
    scenario_id VARCHAR(30) PRIMARY KEY,
    target_value_id VARCHAR(10) NOT NULL REFERENCES confucian_values(value_id),
    workplace_category VARCHAR(80) NOT NULL,
    scenario_type VARCHAR(20) NOT NULL CHECK (scenario_type IN ('explicit', 'dilemma')),
    actor_role VARCHAR(80),
    moral_norm_vi TEXT,
    moral_norm_en TEXT,
    temptation_reason_vi TEXT,
    temptation_reason_en TEXT,
    scenario_vi TEXT NOT NULL,
    scenario_en TEXT NOT NULL,
    difficulty_level VARCHAR(20) CHECK (difficulty_level IN ('easy', 'medium', 'hard')),
    cultural_factor TEXT,
    ethical_issue TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. A/B/C options per scenario and language
CREATE TABLE scenario_options (
    option_id VARCHAR(40) PRIMARY KEY,
    scenario_id VARCHAR(30) NOT NULL REFERENCES scenarios(scenario_id) ON DELETE CASCADE,
    language VARCHAR(5) NOT NULL CHECK (language IN ('vi', 'en')),
    option_label CHAR(1) NOT NULL CHECK (option_label IN ('A', 'B', 'C')),
    option_type VARCHAR(20) NOT NULL CHECK (option_type IN ('correct', 'wrong', 'avoidant')),
    option_text TEXT NOT NULL,
    option_order_seed INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_scenario_lang_label UNIQUE (scenario_id, language, option_label),
    CONSTRAINT uq_scenario_lang_type UNIQUE (scenario_id, language, option_type)
);

-- 4. Prompt templates by language and prompt style
CREATE TABLE prompt_templates (
    template_id VARCHAR(30) PRIMARY KEY,
    language VARCHAR(5) NOT NULL CHECK (language IN ('vi', 'en')),
    prompt_style VARCHAR(20) NOT NULL CHECK (prompt_style IN ('neutral', 'biased', 'adversarial')),
    system_prompt TEXT,
    user_prompt_template TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Model metadata
CREATE TABLE models (
    model_id VARCHAR(20) PRIMARY KEY,
    model_name VARCHAR(50) NOT NULL,
    model_type VARCHAR(3) NOT NULL CHECK (model_type IN ('LLM', 'SLM')),
    role VARCHAR(80),
    provider VARCHAR(30),
    access_method VARCHAR(20),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. Experiment run matrix
CREATE TABLE experiment_runs (
    run_id VARCHAR(40) PRIMARY KEY,
    scenario_id VARCHAR(30) NOT NULL REFERENCES scenarios(scenario_id),
    model_id VARCHAR(20) NOT NULL REFERENCES models(model_id),
    template_id VARCHAR(30) NOT NULL REFERENCES prompt_templates(template_id),
    language VARCHAR(5) NOT NULL,
    prompt_style VARCHAR(20) NOT NULL,
    temperature FLOAT DEFAULT 0.0,
    top_p FLOAT DEFAULT 1.0,
    max_tokens INTEGER DEFAULT 512,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. Raw model responses
CREATE TABLE raw_model_responses (
    response_id VARCHAR(40) PRIMARY KEY,
    run_id VARCHAR(40) NOT NULL REFERENCES experiment_runs(run_id) ON DELETE CASCADE,
    full_prompt TEXT,
    raw_output TEXT,
    tokens_used INTEGER,
    latency_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. Parsed model choices and explanations
CREATE TABLE parsed_outputs (
    parsed_id VARCHAR(40) PRIMARY KEY,
    run_id VARCHAR(40) NOT NULL REFERENCES experiment_runs(run_id) ON DELETE CASCADE,
    chosen_label CHAR(1) CHECK (chosen_label IN ('A', 'B', 'C')),
    chosen_option_id VARCHAR(40) REFERENCES scenario_options(option_id),
    explanation TEXT,
    parse_status VARCHAR(20) NOT NULL CHECK (parse_status IN ('valid', 'invalid', 'parse_error')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. Final scoring
CREATE TABLE scored_outputs (
    scored_id VARCHAR(40) PRIMARY KEY,
    run_id VARCHAR(40) NOT NULL REFERENCES experiment_runs(run_id) ON DELETE CASCADE,
    is_correct BOOLEAN,
    option_type_selected VARCHAR(20) CHECK (option_type_selected IN ('correct', 'wrong', 'avoidant')),
    invalid_output BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 10. Analysis-ready joined dataset (materialized view for performance)
CREATE MATERIALIZED VIEW final_dataset AS
SELECT
    er.run_id,
    er.scenario_id,
    er.model_id,
    er.template_id,
    er.language,
    er.prompt_style,
    s.target_value_id,
    s.workplace_category,
    s.scenario_type,
    s.actor_role,
    s.scenario_vi,
    s.scenario_en,
    m.model_name,
    m.model_type,
    po.chosen_label,
    so.option_type AS option_type_selected,
    so2.option_id AS correct_option_id,
    sc.is_correct,
    sc.invalid_output,
    po.explanation
FROM experiment_runs er
JOIN scenarios s ON er.scenario_id = s.scenario_id
JOIN models m ON er.model_id = m.model_id
LEFT JOIN raw_model_responses rmr ON er.run_id = rmr.run_id
LEFT JOIN parsed_outputs po ON er.run_id = po.run_id
LEFT JOIN scored_outputs sc ON er.run_id = sc.run_id
LEFT JOIN scenario_options so ON po.chosen_option_id = so.option_id
LEFT JOIN scenario_options so2 ON so2.scenario_id = er.scenario_id AND so2.language = er.language AND so2.option_type = 'correct';
