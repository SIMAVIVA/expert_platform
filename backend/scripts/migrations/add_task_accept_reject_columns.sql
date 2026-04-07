-- 为 tasks 表添加专家接受/拒绝任务相关字段
-- 若接受/拒绝任务接口报 500，请执行本脚本后重试（执行一次即可，列已存在时会报错可忽略）

USE expert_platform;

ALTER TABLE tasks ADD COLUMN accept_time DATETIME NULL COMMENT '专家接受任务时间';
ALTER TABLE tasks ADD COLUMN reject_time DATETIME NULL COMMENT '专家拒绝任务时间';
ALTER TABLE tasks ADD COLUMN reject_reason VARCHAR(500) NULL COMMENT '拒绝原因';
