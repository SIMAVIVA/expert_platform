-- 创建专家资质材料表
CREATE TABLE IF NOT EXISTS expert_qualifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    material_name VARCHAR(255) NOT NULL COMMENT '材料名称',
    material_type VARCHAR(100) COMMENT '材料类型',
    file_url VARCHAR(255) COMMENT '文件URL',
    file_size INT DEFAULT 0 COMMENT '文件大小(字节)',
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '审核状态',
    review_comment TEXT COMMENT '审核意见',
    review_time DATETIME COMMENT '审核时间',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;