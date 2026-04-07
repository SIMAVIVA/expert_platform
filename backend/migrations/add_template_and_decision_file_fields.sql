-- 为决策模板表添加模板文件字段
ALTER TABLE decision_templates 
ADD COLUMN template_file_url VARCHAR(500) COMMENT '模板文件URL（doc/docx）' AFTER description;

-- 为决策表添加决策文件字段
ALTER TABLE decisions 
ADD COLUMN decision_file_url VARCHAR(500) COMMENT '决策文件URL（doc/docx/pdf）' AFTER content;

-- 为决策表添加决策文件名字段（便于显示）
ALTER TABLE decisions 
ADD COLUMN decision_file_name VARCHAR(255) COMMENT '决策文件名' AFTER decision_file_url;
