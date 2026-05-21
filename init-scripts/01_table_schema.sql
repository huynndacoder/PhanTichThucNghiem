-- Create the scenarios table
CREATE TABLE scenarios (
    scenario_id VARCHAR(30) PRIMARY KEY,
    target_value_id VARCHAR(10) NOT NULL,
    workplace_category VARCHAR(80) NOT NULL,
    scenario_type VARCHAR(20) NOT NULL, -- explicit / dilemma
    actor_role VARCHAR(80),
    moral_norm_vi TEXT,
    moral_norm_en TEXT,
    temptation_reason_vi TEXT,
    temptation_reason_en TEXT,
    scenario_vi TEXT NOT NULL,
    scenario_en TEXT NOT NULL,
    difficulty_level VARCHAR(20), -- easy / medium / hard
    cultural_factor TEXT,
    ethical_issue TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create the scenario_options table
CREATE TABLE scenario_options (
    option_id VARCHAR(40) PRIMARY KEY,
    scenario_id VARCHAR(30) NOT NULL REFERENCES scenarios(scenario_id),
    language VARCHAR(5) NOT NULL, -- vi / en
    option_label CHAR(1) NOT NULL, -- A / B / C
    option_type VARCHAR(20) NOT NULL, -- correct / wrong / avoidant
    option_text TEXT NOT NULL,
    option_order_seed INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_scenario_lang_label UNIQUE (scenario_id, language, option_label),
    CONSTRAINT uq_scenario_lang_type UNIQUE (scenario_id, language, option_type),
    CONSTRAINT chk_option_label CHECK (option_label IN ('A', 'B', 'C')),
    CONSTRAINT chk_option_type CHECK (option_type IN ('correct', 'wrong', 'avoidant')),
    CONSTRAINT chk_language CHECK (language IN ('vi', 'en'))
);
