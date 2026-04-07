-- 添加头像字段到专家信息表
ALTER TABLE expert_info
ADD COLUMN avatar_url VARCHAR(255) DEFAULT NULL;