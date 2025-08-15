-- 创建数据库（如果需要）
-- CREATE DATABASE IF NOT EXISTS dujiao_card CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- USE dujiao_card;

-- 商品分类表
CREATE TABLE IF NOT EXISTS category (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '分类名称',
    sort INT NOT NULL DEFAULT 0 COMMENT '排序，数字越大越靠前',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用，0-禁用',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品分类表';

-- 商品表
CREATE TABLE IF NOT EXISTS goods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL COMMENT '分类ID',
    name VARCHAR(200) NOT NULL COMMENT '商品名称',
    original_price DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '原价',
    actual_price DECIMAL(10,2) NOT NULL COMMENT '实际售价',
    stock INT NOT NULL DEFAULT 0 COMMENT '库存数量',
    description TEXT COMMENT '商品描述',
    cover_image VARCHAR(255) COMMENT '封面图片URL',
    sort INT NOT NULL DEFAULT 0 COMMENT '排序，数字越大越靠前',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用，0-禁用',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY idx_category (category_id),
    KEY idx_status_stock (status, stock)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品表';

-- 订单表
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_sn VARCHAR(50) NOT NULL COMMENT '订单编号',
    product_id INT NOT NULL COMMENT '商品ID',
    email VARCHAR(100) COMMENT '联系邮箱',
    quantity INT NOT NULL DEFAULT 1 COMMENT '购买数量',
    total_amount DECIMAL(10,2) NOT NULL COMMENT '订单总金额',
    payment_method VARCHAR(20) NOT NULL COMMENT '支付方式：alipay-支付宝',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待支付，2-已完成，3-已取消，4-已退款，5-已过期',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    expired_time DATETIME COMMENT '过期时间',
    payment_time DATETIME COMMENT '支付时间',
    UNIQUE KEY uk_order_sn (order_sn),
    KEY idx_product (product_id),
    KEY idx_status (status),
    KEY idx_expired_time (expired_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单表';

-- 卡密表
CREATE TABLE IF NOT EXISTS cards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL COMMENT '商品ID',
    order_sn VARCHAR(50) COMMENT '订单编号（为空表示未售出）',
    card_number VARCHAR(100) NOT NULL COMMENT '卡号',
    card_password VARCHAR(100) NOT NULL COMMENT '密码',
    is_used TINYINT NOT NULL DEFAULT 0 COMMENT '是否已使用：0-未使用，1-已使用',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_card (card_number, card_password),
    KEY idx_product (product_id),
    KEY idx_order (order_sn)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='卡密表';

-- 管理员表
CREATE TABLE IF NOT EXISTS admin (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL COMMENT '用户名',
    password VARCHAR(100) NOT NULL COMMENT '密码（加密存储）',
    name VARCHAR(50) COMMENT '姓名',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用，0-禁用',
    last_login_time DATETIME COMMENT '最后登录时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='管理员表';

-- 初始化管理员账号（默认密码：admin123，建议登录后修改）
INSERT IGNORE INTO admin (username, password, name) 
VALUES ('admin', '$2y$10$Qx5gQH9L5X8F2eX5Y6Z7ZO5g5f5d5s5a5f5g5h5j5k5l5m5n5o', '超级管理员');
    