
CREATE DATABASE IF NOT EXISTS agric_connect;
USE agric_connect;

-- 1. USERS
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    phone VARCHAR(15) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('farmer','buyer','admin') NOT NULL,
    preferred_language VARCHAR(50) DEFAULT 'English',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. FARMER PROFILES
CREATE TABLE farmer_profiles (
    farmer_id INT PRIMARY KEY,
    location VARCHAR(255),
    farming_details TEXT,
    FOREIGN KEY (farmer_id) REFERENCES users(user_id)
);

-- 3. BUYER PROFILES
CREATE TABLE buyer_profiles (
    buyer_id INT PRIMARY KEY,
    business_name VARCHAR(150),
    location VARCHAR(255),
    FOREIGN KEY (buyer_id) REFERENCES users(user_id)
);

-- 4. AGRICULTURAL PRODUCTS
CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    crop_name VARCHAR(100) NOT NULL,
    description TEXT,
    quantity DECIMAL(12,2) NOT NULL,
    unit VARCHAR(30) NOT NULL,
    quality VARCHAR(100),
    harvest_date DATE,
    expected_price DECIMAL(12,2),
    minimum_price DECIMAL(12,2),
    image_path VARCHAR(255),
    status ENUM('active','sold','closed') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(user_id)
);

-- 5. BIDS
CREATE TABLE bids (
    bid_id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    buyer_id INT NOT NULL,
    bid_amount DECIMAL(12,2) NOT NULL,
    quantity DECIMAL(12,2) NOT NULL,
    status ENUM('pending','accepted','rejected','withdrawn')
        DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    FOREIGN KEY (buyer_id) REFERENCES users(user_id)
);

-- 6. TRANSACTIONS
CREATE TABLE transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    bid_id INT NOT NULL,
    farmer_id INT NOT NULL,
    buyer_id INT NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    status ENUM('pending','completed','cancelled') DEFAULT 'pending',
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    FOREIGN KEY (bid_id) REFERENCES bids(bid_id),
    FOREIGN KEY (farmer_id) REFERENCES users(user_id),
    FOREIGN KEY (buyer_id) REFERENCES users(user_id)
);

-- 7. BUYER WALLETS
CREATE TABLE wallets (
    wallet_id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_id INT UNIQUE NOT NULL,
    balance DECIMAL(12,2) DEFAULT 0.00,
    FOREIGN KEY (buyer_id) REFERENCES users(user_id)
);

-- 8. WALLET TRANSACTIONS
CREATE TABLE wallet_transactions (
    wallet_transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_id INT NOT NULL,
    transaction_type ENUM('credit','debit','refund') NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    description VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (buyer_id) REFERENCES users(user_id)
);

-- 9. FARMER REWARDS
CREATE TABLE rewards (
    reward_id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT UNIQUE NOT NULL,
    points INT DEFAULT 0,
    FOREIGN KEY (farmer_id) REFERENCES users(user_id)
);

-- 10. REWARD REDEMPTIONS
CREATE TABLE reward_redemptions (
    redemption_id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    points_used INT NOT NULL,
    reward_description VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(user_id)
);

-- 11. EQUIPMENT
CREATE TABLE equipment (
    equipment_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    price DECIMAL(12,2) NOT NULL,
    discount_percent DECIMAL(5,2) DEFAULT 0,
    stock INT DEFAULT 0,
    image_path VARCHAR(255)
);

-- 12. EQUIPMENT ORDERS
CREATE TABLE equipment_orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_id INT NOT NULL,
    equipment_id INT NOT NULL,
    quantity INT NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (buyer_id) REFERENCES users(user_id),
    FOREIGN KEY (equipment_id) REFERENCES equipment(equipment_id)
);

-- 13. MARKET PRICES
CREATE TABLE market_prices (
    price_id INT AUTO_INCREMENT PRIMARY KEY,
    crop_name VARCHAR(100) NOT NULL,
    market_name VARCHAR(150),
    location VARCHAR(150),
    min_price DECIMAL(12,2),
    max_price DECIMAL(12,2),
    modal_price DECIMAL(12,2),
    price_date DATE NOT NULL
);

-- 14. NOTIFICATIONS
CREATE TABLE notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
