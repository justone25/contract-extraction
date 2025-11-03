-- 添加 rule_code 和 category 字段到 rules 表

BEGIN;

-- 添加 rule_code 字段（如果不存在）
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='rules' AND column_name='rule_code') THEN
        ALTER TABLE rules ADD COLUMN rule_code VARCHAR(20);
        RAISE NOTICE 'Added rule_code column';
    END IF;
END $$;

-- 添加 category 字段（如果不存在）
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='rules' AND column_name='category') THEN
        ALTER TABLE rules ADD COLUMN category VARCHAR(50);
        RAISE NOTICE 'Added category column';
    END IF;
END $$;

COMMIT;

-- 验证表结构
\d rules
